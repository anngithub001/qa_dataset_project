"""
Quality and complexity metrics for QA pairs (post-processing).

Teaching summary
----------------
**Instruction-Following Difficulty (IFD)** — in simple terms, it measures how *hard* it is
for a model to *correctly follow* an instruction (not just generate fluent text). Research
often estimates IFD from **loss gaps** (e.g. loss on the instruction vs. a baseline), which
requires model forward passes and sometimes training. **Without heavy training**, a common
approach is a **heuristic proxy**: longer instructions with more **constraints**, **steps**,
or **multi-part** asks tend to be harder to follow than one-word prompts. This module exposes
``ifd_proxy`` in ``[0, 1]`` from cheap surface cues (length, cue words, structure).

**Perplexity** — for a language model, perplexity is (roughly) how *surprised* the model is
by the next token, averaged over the sequence: lower means the text looks more *predictable*
to that LM. **Very high** perplexity often flags **gibberish**, encoding errors, or random
tokens; **very low** can indicate **repetition** or trivial boilerplate. It is **model- and
domain-dependent**, so thresholds should be tuned on a sample of your data.

This module adds **metadata** fields to each pair and can **drop** pairs that fail filters.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

# --- Key resolution (matches generator output: instruction/response vs question/answer) ---

_Q_KEYS = ("question", "instruction")
_A_KEYS = ("answer", "response")


def _get_qa_text(item: Dict[str, Any]) -> Tuple[str, str]:
    q = ""
    for k in _Q_KEYS:
        v = item.get(k)
        if v is not None and str(v).strip():
            q = str(v).strip()
            break
    a = ""
    for k in _A_KEYS:
        v = item.get(k)
        if v is not None and str(v).strip():
            a = str(v).strip()
            break
    return q, a


# --- IFD-style proxy (no training) ---

_CONSTRAINT_CUES = re.compile(
    r"\b(must|should|shall|need to|required|do not|don't|never|always|"
    r"list|enumerate|step|compare|contrast|explain|justify|prove|derive|"
    r"according to|respectively|respectively)\b",
    re.I,
)
_MULTI_PART = re.compile(r"[;:?]\s|\n|^\s*[-*•]\s|^\s*\d+[\.)]\s", re.M)


def compute_ifd_proxy(question: str) -> float:
    """
    Heuristic difficulty / complexity of the *instruction* in ``[0, 1]``.

    Combines normalized length, constraint-like cues, and multi-part structure.
    This is **not** the paper IFD (which uses model losses); it is a **practical proxy**
    for stratifying or filtering by apparent instruction complexity.
    """
    if not question or not question.strip():
        return 0.0
    words = question.split()
    n_w = len(words)
    # Length: saturate around ~80 words
    length_term = min(1.0, n_w / 80.0)
    cue_hits = len(_CONSTRAINT_CUES.findall(question))
    cue_term = min(1.0, cue_hits / 5.0)
    multi = len(_MULTI_PART.findall(question))
    structure_term = min(1.0, multi / 4.0)
    # Weighted blend
    raw = 0.45 * length_term + 0.35 * cue_term + 0.20 * structure_term
    return float(min(1.0, max(0.0, raw)))


# --- Perplexity (lightweight causal LM) ---


def _perplexity_one(
    text: str,
    tokenizer: Any,
    model: Any,
    max_length: int = 256,
    device: Optional[str] = None,
) -> float:
    """Mean NLL-based perplexity for a single string (HF causal LM with loss)."""
    if not text or not text.strip():
        return float("nan")
    import torch

    enc = tokenizer(
        text,
        return_tensors="pt",
        truncation=True,
        max_length=max_length,
    )
    if device is None:
        device = "cuda" if torch.cuda.is_available() else "cpu"
    enc = {k: v.to(device) for k, v in enc.items()}
    model = model.to(device)
    model.eval()
    with torch.no_grad():
        out = model(**enc, labels=enc["input_ids"])
        loss = float(out.loss.item())
    return float(math.exp(loss))


@dataclass
class QAMetricsFilterConfig:
    """Thresholds for filtering. Set bounds to ``None`` to disable that check."""

    # Length (word counts)
    min_question_words: int = 3
    max_question_words: Optional[int] = 120
    min_answer_words: int = 2
    max_answer_words: Optional[int] = 800

    # Ratio answer_chars / question_chars (avoid absurd imbalance)
    min_answer_question_char_ratio: float = 0.15
    max_answer_question_char_ratio: float = 80.0

    # Perplexity on combined "Question. Answer" (requires LM)
    enable_perplexity: bool = True
    lm_model_name: str = "distilgpt2"
    perplexity_max: Optional[float] = 250.0
    perplexity_min: Optional[float] = None
    max_length_tokens: int = 256

    # IFD proxy: optional bounds (e.g. drop trivial or pathologically long)
    min_ifd_proxy: Optional[float] = None
    max_ifd_proxy: Optional[float] = None


@dataclass
class QAMetricsFilter:
    """
    Attach metrics to QA dicts and filter low-quality rows.

    Typical use after generation or deduplication::

        filt = QAMetricsFilter(QAMetricsFilterConfig())
        enriched = filt.annotate(pairs)
        kept, report = filt.filter_pairs(enriched)
    """

    config: QAMetricsFilterConfig = field(default_factory=QAMetricsFilterConfig)
    _tokenizer: Any = field(default=None, repr=False, init=False)
    _lm: Any = field(default=None, repr=False, init=False)

    def _ensure_lm(self) -> None:
        if not self.config.enable_perplexity:
            return
        if self._lm is not None:
            return
        from transformers import AutoModelForCausalLM, AutoTokenizer

        name = self.config.lm_model_name
        self._tokenizer = AutoTokenizer.from_pretrained(name)
        self._lm = AutoModelForCausalLM.from_pretrained(name)
        if self._tokenizer.pad_token is None:
            self._tokenizer.pad_token = self._tokenizer.eos_token

    def compute_perplexity(self, text: str) -> float:
        if not self.config.enable_perplexity:
            return float("nan")
        self._ensure_lm()
        return _perplexity_one(
            text,
            self._tokenizer,
            self._lm,
            max_length=self.config.max_length_tokens,
        )

    def annotate(self, qa_pairs: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Return a **copy** of each dict with ``quality_metrics`` populated."""
        out: List[Dict[str, Any]] = []
        for item in qa_pairs:
            row = dict(item)
            q, a = _get_qa_text(row)
            ifd = compute_ifd_proxy(q)
            cq, ca = len(q), len(a)
            ratio = (ca / cq) if cq > 0 else float("inf")

            metrics: Dict[str, Any] = {
                "ifd_proxy": round(ifd, 4),
                "question_word_count": len(q.split()),
                "answer_word_count": len(a.split()),
                "char_ratio_answer_question": round(ratio, 4) if math.isfinite(ratio) else None,
            }

            if self.config.enable_perplexity:
                combined = f"{q}\n{a}".strip() if q and a else (q or a)
                try:
                    ppl = self.compute_perplexity(combined)
                    metrics["perplexity_combined"] = round(ppl, 3)
                except Exception:
                    metrics["perplexity_combined"] = None
            else:
                metrics["perplexity_combined"] = None

            row["quality_metrics"] = metrics
            out.append(row)
        return out

    def passes_filters(self, metrics: Dict[str, Any], q: str, a: str) -> Tuple[bool, List[str]]:
        """Return (ok, list of failed rule names)."""
        failed: List[str] = []
        cfg = self.config
        qw = len(q.split())
        aw = len(a.split())
        cq, ca = len(q), len(a)

        if qw < cfg.min_question_words:
            failed.append("min_question_words")
        if cfg.max_question_words is not None and qw > cfg.max_question_words:
            failed.append("max_question_words")
        if aw < cfg.min_answer_words:
            failed.append("min_answer_words")
        if cfg.max_answer_words is not None and aw > cfg.max_answer_words:
            failed.append("max_answer_words")

        if cq > 0 and ca > 0:
            r = ca / cq
            if r < cfg.min_answer_question_char_ratio:
                failed.append("min_char_ratio")
            if r > cfg.max_answer_question_char_ratio:
                failed.append("max_char_ratio")

        ifd = metrics.get("ifd_proxy")
        if ifd is not None and cfg.min_ifd_proxy is not None and ifd < cfg.min_ifd_proxy:
            failed.append("min_ifd_proxy")
        if ifd is not None and cfg.max_ifd_proxy is not None and ifd > cfg.max_ifd_proxy:
            failed.append("max_ifd_proxy")

        ppl = metrics.get("perplexity_combined")
        if ppl is not None and cfg.enable_perplexity:
            if cfg.perplexity_max is not None and ppl > cfg.perplexity_max:
                failed.append("perplexity_max")
            if cfg.perplexity_min is not None and ppl < cfg.perplexity_min:
                failed.append("perplexity_min")

        return (len(failed) == 0, failed)

    def filter_pairs(
        self,
        qa_pairs: Sequence[Dict[str, Any]],
        annotate_first: bool = True,
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Optionally annotate, then remove pairs that fail configured filters.

        Sets ``quality_metrics["filter_passed"]`` (bool) and
        ``quality_metrics["filter_failed_rules"]`` (list) on each row.
        """
        rows = self.annotate(list(qa_pairs)) if annotate_first else [dict(x) for x in qa_pairs]
        kept: List[Dict[str, Any]] = []
        rejection_counts: Dict[str, int] = {}

        for row in rows:
            q, a = _get_qa_text(row)
            m = dict(row.get("quality_metrics") or {})
            ok, failed = self.passes_filters(m, q, a)
            m["filter_passed"] = ok
            m["filter_failed_rules"] = failed if not ok else []
            row["quality_metrics"] = m
            if ok:
                kept.append(row)
            else:
                for r in failed:
                    rejection_counts[r] = rejection_counts.get(r, 0) + 1

        report = {
            "input_count": len(rows),
            "kept_count": len(kept),
            "removed_count": len(rows) - len(kept),
            "rejection_by_rule": rejection_counts,
        }
        return kept, report


__all__ = [
    "QAMetricsFilter",
    "QAMetricsFilterConfig",
    "compute_ifd_proxy",
]
