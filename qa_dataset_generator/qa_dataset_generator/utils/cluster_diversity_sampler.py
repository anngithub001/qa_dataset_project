"""
Topic-aware diversity sampling via k-means on QA embeddings.

Teaching summary
----------------
1) **K-means (intuition)**
   You pick *k* "center" points (centroids) in embedding space and repeat:
   - assign each QA vector to its **nearest** centroid (by Euclidean distance in the
     space where k-means runs — using **L2-normalized** vectors makes this relate more
     closely to **direction**, i.e. cosine-like geometry);
   - move each centroid to the **mean** of its assigned points.
   After several iterations, clusters group **similar** questions together, while
   different clusters tend to capture **different** regions of meaning (rough "topics").

2) **Why clustering helps diversity**
   Raw QA lists often over-represent a few themes (many questions near one centroid).
   If you sample **uniformly at random** from the whole set, those themes still dominate.
   By **splitting into clusters** and **taking a bounded number from each**, you force
   the final dataset to include examples from **several** semantic regions, improving
   **coverage** across topics rather than only reducing duplicates.

This module is **stateless** aside from configuration: pass precomputed embeddings from
your pipeline (e.g. question embeddings after deduplication).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

try:
    from sklearn.cluster import KMeans
except ImportError:  # pragma: no cover
    KMeans = None  # type: ignore


def _normalize_rows(mat: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms = np.maximum(norms, 1e-12)
    return (mat / norms).astype(np.float32, copy=False)


def _effective_cluster_count(n_samples: int, n_clusters: int) -> int:
    if n_samples <= 0:
        return 0
    return max(1, min(int(n_clusters), n_samples))


def _round_robin_under_caps(caps: List[int], total: int) -> List[int]:
    """
    Distribute `total` picks across buckets, at most caps[i] from bucket i,
    using round-robin so counts stay as balanced as caps allow.
    """
    n = len(caps)
    if n == 0 or total <= 0:
        return [0] * n
    max_sum = sum(caps)
    total = min(total, max_sum)
    quotas = [0] * n
    rem = total
    while rem > 0:
        progressed = False
        for i in range(n):
            if rem <= 0:
                break
            if quotas[i] < caps[i]:
                quotas[i] += 1
                rem -= 1
                progressed = True
        if not progressed:
            break
    return quotas


class ClusterDiversityConfig:
    """Configuration for :class:`ClusterDiversitySampler`."""

    def __init__(
        self,
        n_clusters: int = 8,
        max_per_cluster: Optional[int] = None,
        total_limit: Optional[int] = None,
        random_state: int = 42,
        normalize_embeddings: bool = True,
        n_init: int = 10,
    ):
        """
        Parameters
        ----------
        n_clusters:
            Target number of k-means clusters (automatically reduced if fewer points).
        max_per_cluster:
            Upper bound on how many QA pairs to keep **per cluster** after clustering.
            ``None`` means no per-cluster cap (other than cluster size).
        total_limit:
            Upper bound on **total** output size. When set, picks are spread across
            clusters in a balanced way (round-robin under per-cluster caps).
            ``None`` means no global cap.
        random_state:
            RNG seed for k-means and subsampling.
        normalize_embeddings:
            If True, L2-normalize rows before clustering (recommended for sentence
            embeddings when you want topic separation by direction).
        n_init:
            sklearn ``KMeans`` ``n_init`` (number of centroid seeds).
        """
        if n_clusters < 1:
            raise ValueError("n_clusters must be >= 1")
        self.n_clusters = n_clusters
        self.max_per_cluster = max_per_cluster
        self.total_limit = total_limit
        self.random_state = random_state
        self.normalize_embeddings = normalize_embeddings
        self.n_init = n_init


class ClusterDiversitySampler:
    """
    Cluster QA embeddings with k-means, then subsample per cluster for balanced coverage.

    Typical pipeline order: **deduplicate** → (optional) **diversity sample** using the
    same embeddings you already computed for questions (or concatenated Q+A — your choice).

    Sampling rules
    --------------
    - Per-cluster cap: ``min(cluster_size, max_per_cluster)`` when ``max_per_cluster`` is set.
    - Global cap: after caps are computed, if ``sum(caps) > total_limit``, the sampler
      allocates ``total_limit`` using round-robin under those caps (as equal as possible).
    - If both ``max_per_cluster`` and ``total_limit`` are ``None``, **all** items are kept
      (cluster labels are still returned in stats for inspection).
    """

    def __init__(self, config: Optional[ClusterDiversityConfig] = None):
        if KMeans is None:
            raise ImportError(
                "cluster_diversity_sampler requires scikit-learn (pip install scikit-learn)."
            )
        self.config = config or ClusterDiversityConfig()

    def cluster_labels(self, embeddings: np.ndarray) -> Tuple[np.ndarray, int]:
        """
        Run k-means and return an integer label per row (shape ``(n,)``).

        Returns
        -------
        labels
            Cluster id per embedding (0 .. k-1).
        k_effective
            Number of clusters actually used (may be less than ``n_clusters``).
        """
        X = np.asarray(embeddings, dtype=np.float32)
        n = X.shape[0]
        if n == 0:
            return np.zeros(0, dtype=np.int32), 0
        if self.config.normalize_embeddings:
            X = _normalize_rows(X)
        k = _effective_cluster_count(n, self.config.n_clusters)
        kmeans = KMeans(
            n_clusters=k,
            random_state=self.config.random_state,
            n_init=self.config.n_init,
        )
        labels = kmeans.fit_predict(X)
        return labels.astype(np.int32, copy=False), k

    def sample(
        self,
        qa_pairs: Sequence[Dict[str, Any]],
        embeddings: np.ndarray,
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Cluster ``embeddings``, then sample QA rows per cluster according to config.

        Parameters
        ----------
        qa_pairs:
            List of dicts (same length as ``embeddings``).
        embeddings:
            Array of shape ``(n, dim)`` — one row per QA pair (typically question embedding).

        Returns
        -------
        sampled_pairs
            Sublist of ``qa_pairs`` (order not guaranteed to match input order).
        stats
            Metadata including cluster sizes, quotas, and selected indices.
        """
        embeddings = np.asarray(embeddings, dtype=np.float32)
        n = len(qa_pairs)
        if embeddings.shape[0] != n:
            raise ValueError(
                f"qa_pairs length ({n}) must match embeddings rows ({embeddings.shape[0]})"
            )
        if n == 0:
            return [], {
                "n_clusters_requested": self.config.n_clusters,
                "n_clusters_effective": 0,
                "cluster_sizes": {},
                "quotas": {},
                "selected_indices": [],
                "config": self._config_dict(),
            }

        labels, k_eff = self.cluster_labels(embeddings)

        # cluster_id -> row indices (stable order by cluster id)
        by_cluster: Dict[int, List[int]] = {}
        for i in range(n):
            lab = int(labels[i])
            by_cluster.setdefault(lab, []).append(i)
        cluster_ids = sorted(by_cluster.keys())

        caps: List[int] = []
        cluster_id_list: List[int] = []
        for cid in cluster_ids:
            members = by_cluster[cid]
            size = len(members)
            if self.config.max_per_cluster is not None:
                c = min(size, self.config.max_per_cluster)
            else:
                c = size
            caps.append(c)
            cluster_id_list.append(cid)

        target_total = sum(caps)
        if self.config.total_limit is not None:
            target_total = min(target_total, self.config.total_limit)

        quotas = _round_robin_under_caps(caps, target_total)

        rng = np.random.RandomState(self.config.random_state)
        selected: List[int] = []
        quota_detail: Dict[str, Any] = {}

        for q, cid in zip(quotas, cluster_id_list):
            members = by_cluster[cid]
            if q <= 0:
                quota_detail[str(cid)] = {"size": len(members), "picked": 0}
                continue
            pick = rng.choice(len(members), size=q, replace=False)
            idxs = [members[j] for j in pick]
            selected.extend(idxs)
            quota_detail[str(cid)] = {"size": len(members), "picked": q}

        stats: Dict[str, Any] = {
            "n_clusters_requested": self.config.n_clusters,
            "n_clusters_effective": k_eff,
            "cluster_sizes": {str(cid): len(by_cluster[cid]) for cid in cluster_ids},
            "quotas": quota_detail,
            "selected_indices": sorted(selected),
            "config": self._config_dict(),
        }
        sampled = [qa_pairs[i] for i in selected]
        return sampled, stats

    def _config_dict(self) -> Dict[str, Any]:
        c = self.config
        return {
            "n_clusters": c.n_clusters,
            "max_per_cluster": c.max_per_cluster,
            "total_limit": c.total_limit,
            "random_state": c.random_state,
            "normalize_embeddings": c.normalize_embeddings,
            "n_init": c.n_init,
        }


__all__ = ["ClusterDiversitySampler", "ClusterDiversityConfig"]
