"""
Semantic deduplication for QA datasets (post-hoc batch).

Teaching summary (why this works)
---------------------------------
1) **Embeddings and meaning**
   A sentence embedding model maps each question text to a fixed-length vector (~384 dims
   for `all-MiniLM-L6-v2`). Texts with similar *meaning* tend to land in nearby directions
   in that space, even if wording differs ("What is the capital of France?" vs
   "Which city is France's capital?").

2) **Cosine similarity**
   We compare directions, not raw vector length. Cosine similarity = cos(angle between
   vectors). For **L2-normalized** vectors, cosine similarity equals the **dot product**,
   so we can compute all similarities vs a set of kept vectors with one matrix multiply.

3) **Choosing a threshold**
   - **Higher (e.g. 0.92–0.95)**: only very near-duplicates removed; dataset stays large.
   - **Medium (~0.85–0.90)**: common default; catches paraphrases.
   - **Lower (~0.75–0.85)**: aggressive; may remove legitimately distinct questions.
   Calibrate on a **small labeled sample** (duplicate vs not) for your domain.

4) **Efficiency**
   - **Encoding**: one batched forward pass over all questions → O(n) in model passes
     (dominant cost is usually this, not similarity math).
   - **Greedy** (default): each question compared only to **kept** vectors →
     O(n × k) with k = number kept (worst case O(n²) if almost no duplicates).
     Order-dependent; does not fully merge **transitive** chains (A~B, B~C with A≁C).
   - **Components**: full pairwise similarity matrix → O(n²) time and memory; builds a
     graph of "duplicate" edges and keeps **one representative per connected component**
     (handles transitivity). Use only when n <= `max_matrix_size`.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

try:
    from sentence_transformers import SentenceTransformer
except ImportError:  # pragma: no cover
    SentenceTransformer = None  # type: ignore

from sklearn.metrics.pairwise import cosine_similarity


def _normalize_rows(mat: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms = np.maximum(norms, 1e-12)
    return (mat / norms).astype(np.float32, copy=False)


def _encode_normalized(model: Any, texts: List[str]) -> np.ndarray:
    """Batch-encode and L2-normalize rows for cosine sim = dot product."""
    kwargs = {"show_progress_bar": False, "convert_to_numpy": True}
    try:
        emb = model.encode(texts, normalize_embeddings=True, **kwargs)
    except TypeError:
        emb = model.encode(texts, **kwargs)
        emb = _normalize_rows(np.asarray(emb, dtype=np.float32))
    else:
        emb = np.asarray(emb, dtype=np.float32)
    return _normalize_rows(emb)


def _question_text(item: Dict[str, Any], keys: Sequence[str]) -> str:
    for k in keys:
        v = item.get(k)
        if v is not None and str(v).strip():
            return str(v).strip()
    return ""


class SemanticQuestionDeduplicator:
    """
    Remove QA rows whose questions are semantically similar to an earlier kept question.

    Parameters
    ----------
    model_name:
        Sentence-Transformers model (same family as coverage / duplicate_detector).
    threshold:
        Cosine similarity in [0, 1]. Pair >= threshold => duplicate (for components)
        or reject-if-similar-to-kept (for greedy).
    question_keys:
        Dict keys to try for question text (e.g. ``question`` then ``instruction``).
    """

    def __init__(
        self,
        model_name: str = "all-MiniLM-L6-v2",
        threshold: float = 0.88,
        question_keys: Tuple[str, ...] = ("question", "instruction"),
    ):
        if SentenceTransformer is None:
            raise ImportError(
                "semantic_deduplicator requires `sentence-transformers` "
                "(pip install sentence-transformers)."
            )
        self.model_name = model_name
        self.model = SentenceTransformer(model_name)
        self.threshold = float(threshold)
        self.question_keys = tuple(question_keys)

    def encode_questions(self, texts: Sequence[str]) -> np.ndarray:
        """
        Encode a list of question strings to L2-normalized embeddings (n, dim).

        With unit rows, cosine similarity between row i and j is ``E[i] @ E[j]``.
        """
        if not texts:
            return np.zeros((0, 0), dtype=np.float32)
        return _encode_normalized(self.model, list(texts))

    def pairwise_cosine_similarity(self, embeddings: np.ndarray) -> np.ndarray:
        """Full n×n cosine similarity matrix (symmetric). Embeddings should be row-normalized."""
        if embeddings.size == 0:
            return np.zeros((0, 0), dtype=np.float32)
        return cosine_similarity(embeddings)

    def deduplicate_greedy(
        self,
        qa_pairs: List[Dict[str, Any]],
        embeddings: Optional[np.ndarray] = None,
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        First occurrence wins. Each next row is dropped if max cosine sim to any **kept**
        embedding >= threshold.

        Time: O(n × k) with k = |kept|; space: O(k × dim) for kept matrix.
        """
        texts = [_question_text(p, self.question_keys) for p in qa_pairs]
        if embeddings is None:
            # Use single space for empty questions so they encode consistently
            to_encode = [t if t else " " for t in texts]
            embeddings = self.encode_questions(to_encode)

        n = len(qa_pairs)
        kept: List[Dict[str, Any]] = []
        kept_emb: List[np.ndarray] = []
        removed_indices: List[int] = []

        for i in range(n):
            e = embeddings[i]
            if not kept_emb:
                kept.append(qa_pairs[i])
                kept_emb.append(e)
                continue
            mat = np.stack(kept_emb, axis=0)  # (k, d)
            sims = mat @ e  # (k,)
            if float(np.max(sims)) >= self.threshold:
                removed_indices.append(i)
                continue
            kept.append(qa_pairs[i])
            kept_emb.append(e)

        stats = {
            "strategy": "greedy",
            "input_count": n,
            "kept_count": len(kept),
            "removed_count": len(removed_indices),
            "removed_indices": removed_indices,
            "threshold": self.threshold,
            "model_name": self.model_name,
        }
        return kept, stats

    def deduplicate_components(
        self,
        qa_pairs: List[Dict[str, Any]],
        embeddings: Optional[np.ndarray] = None,
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Build graph: edge (i,j) if cosine_similarity >= threshold.
        Keep **one row per connected component** (smallest index in component).

        Time/space: O(n²) for the similarity matrix — use only for moderate n.
        """
        texts = [_question_text(p, self.question_keys) for p in qa_pairs]
        if embeddings is None:
            to_encode = [t if t else " " for t in texts]
            embeddings = self.encode_questions(to_encode)

        n = len(qa_pairs)
        if n == 0:
            return [], {
                "strategy": "components",
                "input_count": 0,
                "kept_count": 0,
                "removed_count": 0,
                "removed_indices": [],
                "threshold": self.threshold,
                "model_name": self.model_name,
            }

        sim = self.pairwise_cosine_similarity(embeddings)
        np.fill_diagonal(sim, 0.0)

        parent = list(range(n))

        def find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a: int, b: int) -> None:
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[rb] = ra

        # Upper triangle only
        for i in range(n):
            row = sim[i]
            for j in range(i + 1, n):
                if row[j] >= self.threshold:
                    union(i, j)

        comp_members: Dict[int, List[int]] = defaultdict(list)
        for i in range(n):
            comp_members[find(i)].append(i)

        keep_idx = sorted(min(members) for members in comp_members.values())
        keep_set = set(keep_idx)
        removed_indices = [i for i in range(n) if i not in keep_set]

        kept = [qa_pairs[i] for i in keep_idx]
        stats = {
            "strategy": "components",
            "input_count": n,
            "kept_count": len(kept),
            "removed_count": len(removed_indices),
            "removed_indices": removed_indices,
            "components": len(comp_members),
            "threshold": self.threshold,
            "model_name": self.model_name,
        }
        return kept, stats

    def deduplicate(
        self,
        qa_pairs: List[Dict[str, Any]],
        strategy: str = "greedy",
        max_matrix_size: int = 3000,
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Run semantic deduplication.

        strategy
            ``greedy`` — fast, O(n×k), order-dependent.
            ``components`` — transitive clusters, O(n²); auto-falls back to greedy if n too large.
        """
        n = len(qa_pairs)
        if strategy == "components" and n <= max_matrix_size:
            return self.deduplicate_components(qa_pairs)
        if strategy == "components" and n > max_matrix_size:
            # Avoid huge n×n matrix
            return self.deduplicate_greedy(qa_pairs)
        if strategy == "greedy":
            return self.deduplicate_greedy(qa_pairs)
        raise ValueError(f"Unknown strategy: {strategy!r} (use 'greedy' or 'components')")


__all__ = ["SemanticQuestionDeduplicator"]
