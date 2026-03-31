"""
LLM-as-a-Judge evaluation for QA pairs.

Teaching summary
----------------
**How LLM-based evaluation works**
You give a separate model (the "judge") the **same evidence** a human would use—usually
the **source context**, the **question**, and the **proposed answer**—and ask it to rate
defined criteria (here: accuracy, relevance, coherence). The judge never trained on your
task specifically; it applies general knowledge and the provided context. This is fast
to deploy but **biased** toward the judge model's preferences and can **hallucinate**
rationales, so scores should be treated as a **useful signal**, not ground truth.

**Prompt structure for scoring**
- **Role + task**: One short paragraph (what to evaluate, output format only).
- **Evidence block**: Clearly labeled **CONTEXT**, **QUESTION**, **ANSWER** (trim long
  context to control cost).
- **Rubric**: One-line definitions per score so dimensions are not confused.
- **Output contract**: **JSON only** (no markdown prose), fixed keys, fixed scale—reduces
  parsing pain and token cost.

**Cost / performance**
- Low **temperature** (e.g. 0) for stable scores.
- **Truncate** context to a max character budget.
- One **API call per pair** (sequential); batching would require async or parallel workers
  outside this module.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from ..sql_generator.llm_client import complete_user_message

# --- Text keys (aligned with GroqGenerator output) ---

_CONTEXT_KEYS = ("input", "context", "source_text")
_Q_KEYS = ("question", "instruction")
_A_KEYS = ("answer", "response")


def _get_triplet(item: Dict[str, Any]) -> Tuple[str, str, str]:
    ctx = ""
    for k in _CONTEXT_KEYS:
        v = item.get(k)
        if v is not None and str(v).strip():
            ctx = str(v).strip()
            break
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
    return ctx, q, a


def _truncate(s: str, max_chars: int) -> str:
    if max_chars <= 0 or len(s) <= max_chars:
        return s
    return s[: max_chars - 3] + "..."


def build_judge_prompt(
    context: str,
    question: str,
    answer: str,
    *,
    scale_max: int = 5,
) -> str:
    """Build a single user message for the judge model."""
    return f"""You are a strict QA quality evaluator. Read the SOURCE CONTEXT, then score the QUESTION and ANSWER.

Use integer scores from 1 to {scale_max} for each key below.

Definitions:
- accuracy: The answer is factually supported by the SOURCE CONTEXT (not invented). Lower if contradicted or unsupported.
- relevance: The answer addresses what the QUESTION asks, using appropriate detail from the context.
- coherence: The answer is clear, well-structured, and grammatically sensible (not gibberish).

SOURCE CONTEXT:
\"\"\"
{context}
\"\"\"

QUESTION:
\"\"\"
{question}
\"\"\"

ANSWER:
\"\"\"
{answer}
\"\"\"

Respond with ONLY valid JSON on one line (no markdown, no explanation), exactly this shape:
{{"accuracy": <int>, "relevance": <int>, "coherence": <int>}}
Each value must be between 1 and {scale_max}."""


def extract_json_object(text: str) -> Optional[Dict[str, Any]]:
    """
    Parse a JSON object from model output safely.
    Handles optional whitespace, fenced blocks, and trailing junk.
    """
    if not text:
        return None
    s = text.strip()
    # Remove ```json ... ``` fences
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*", "", s, flags=re.I)
        s = re.sub(r"\s*```\s*$", "", s)

    try:
        obj = json.loads(s)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass

    # Find first {...} with JSONDecoder (handles extra trailing text)
    start = s.find("{")
    if start == -1:
        return None
    decoder = json.JSONDecoder()
    try:
        obj, _ = decoder.raw_decode(s[start:])
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass

    # Last resort: regex capture numbers for known keys
    acc = re.search(r'"accuracy"\s*:\s*(\d+)', s, re.I)
    rel = re.search(r'"relevance"\s*:\s*(\d+)', s, re.I)
    coh = re.search(r'"coherence"\s*:\s*(\d+)', s, re.I)
    if acc and rel and coh:
        return {
            "accuracy": int(acc.group(1)),
            "relevance": int(rel.group(1)),
            "coherence": int(coh.group(1)),
        }
    return None


def _coerce_scores(
    raw: Dict[str, Any],
    *,
    scale_min: int,
    scale_max: int,
) -> Optional[Dict[str, Any]]:
    """Map raw dict to normalized scores in [0, 1] plus raw integers."""
    out: Dict[str, Any] = {}
    keys = ("accuracy", "relevance", "coherence")
    for k in keys:
        if k not in raw:
            return None
        v = raw[k]
        try:
            iv = int(float(v))
        except (TypeError, ValueError):
            return None
        iv = max(scale_min, min(scale_max, iv))
        out[k] = (iv - scale_min) / max(1, (scale_max - scale_min))
        out[f"{k}_raw"] = float(iv)
    return out


@dataclass
class LLMJudgeConfig:
    """Judge API and rubric settings."""

    provider: str = "groq"
    api_key: str = ""
    model: str = "llama-3.1-8b-instant"
    temperature: float = 0.0
    max_tokens: int = 256
    scale_min: int = 1
    scale_max: int = 5
    max_context_chars: int = 6000
    # Filtering (normalized 0–1); None = no minimum for that dimension
    min_accuracy: Optional[float] = None
    min_relevance: Optional[float] = None
    min_coherence: Optional[float] = None


@dataclass
class LLMJudge:
    """
    Call an LLM to score QA pairs; attach results under ``llm_judge`` on each dict.

    Uses :func:`complete_user_message` from ``sql_generator.llm_client`` (same providers
    as the rest of the project: groq, openai, gemini).
    """

    config: LLMJudgeConfig = field(default_factory=LLMJudgeConfig)

    def evaluate_triplet(
        self,
        context: str,
        question: str,
        answer: str,
        *,
        complete_fn: Optional[
            Callable[..., Optional[str]]
        ] = None,
    ) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        """
        Send one QA item to the judge.

        Parameters
        ----------
        complete_fn:
            Optional override for testing (callable with same kwargs as ``complete_user_message``).

        Returns
        -------
        scores
            Dict with ``accuracy``, ``relevance``, ``coherence`` in ``[0, 1]``, plus
            ``*_raw`` integers, or ``None`` if parsing failed.
        raw_response
            Raw model text (for debugging), or error hint.
        """
        cfg = self.config
        if not cfg.api_key:
            return None, "missing_api_key"

        ctx = _truncate(context, cfg.max_context_chars)
        prompt = build_judge_prompt(
            ctx,
            question,
            answer,
            scale_max=cfg.scale_max,
        )
        fn = complete_fn or complete_user_message
        text = fn(
            provider=cfg.provider,
            api_key=cfg.api_key,
            model=cfg.model,
            user_content=prompt,
            temperature=cfg.temperature,
            max_tokens=cfg.max_tokens,
        )
        if not text:
            return None, "empty_response"

        obj = extract_json_object(text)
        if not obj:
            return None, text[:500]

        normed = _coerce_scores(
            obj,
            scale_min=cfg.scale_min,
            scale_max=cfg.scale_max,
        )
        if not normed:
            return None, text[:500]

        payload = {
            "accuracy": round(normed["accuracy"], 4),
            "relevance": round(normed["relevance"], 4),
            "coherence": round(normed["coherence"], 4),
            "accuracy_raw": int(normed["accuracy_raw"]),
            "relevance_raw": int(normed["relevance_raw"]),
            "coherence_raw": int(normed["coherence_raw"]),
            "scale": [cfg.scale_min, cfg.scale_max],
            "model": cfg.model,
            "provider": cfg.provider,
        }
        return payload, text

    def passes_thresholds(self, scores: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Check normalized scores against config minima."""
        failed: List[str] = []
        cfg = self.config
        checks = [
            ("accuracy", cfg.min_accuracy),
            ("relevance", cfg.min_relevance),
            ("coherence", cfg.min_coherence),
        ]
        for key, minimum in checks:
            if minimum is None:
                continue
            v = scores.get(key)
            if v is None or float(v) < float(minimum):
                failed.append(f"min_{key}")
        return len(failed) == 0, failed

    def annotate_pair(
        self,
        item: Dict[str, Any],
        *,
        complete_fn: Optional[Callable[..., Optional[str]]] = None,
    ) -> Dict[str, Any]:
        """Return a shallow copy of ``item`` with ``llm_judge`` set."""
        row = dict(item)
        ctx, q, a = _get_triplet(row)
        scores, raw = self.evaluate_triplet(ctx, q, a, complete_fn=complete_fn)
        judge_meta: Dict[str, Any] = {
            "parse_ok": scores is not None,
        }
        if scores:
            judge_meta.update(scores)
            ok, failed = self.passes_thresholds(scores)
            judge_meta["threshold_passed"] = ok
            judge_meta["threshold_failed_rules"] = failed
        else:
            judge_meta["threshold_passed"] = False
            judge_meta["threshold_failed_rules"] = ["parse_error"]
            judge_meta["raw_snippet"] = (raw or "")[:800]

        row["llm_judge"] = judge_meta
        return row

    def annotate_pairs(
        self,
        qa_pairs: Sequence[Dict[str, Any]],
        *,
        complete_fn: Optional[Callable[..., Optional[str]]] = None,
    ) -> List[Dict[str, Any]]:
        """Evaluate each pair sequentially (one API call per pair)."""
        return [self.annotate_pair(p, complete_fn=complete_fn) for p in qa_pairs]

    def filter_pairs(
        self,
        qa_pairs: Sequence[Dict[str, Any]],
        *,
        complete_fn: Optional[Callable[..., Optional[str]]] = None,
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Annotate then keep rows with successful parse and ``threshold_passed``.
        """
        annotated = [self.annotate_pair(p, complete_fn=complete_fn) for p in qa_pairs]
        kept: List[Dict[str, Any]] = []
        stats: Dict[str, Any] = {
            "input": len(annotated),
            "kept": 0,
            "dropped_parse": 0,
            "dropped_threshold": 0,
        }

        for row in annotated:
            j = row.get("llm_judge") or {}
            if not j.get("parse_ok"):
                stats["dropped_parse"] += 1
                continue
            if j.get("threshold_passed"):
                kept.append(row)
                stats["kept"] += 1
            else:
                stats["dropped_threshold"] += 1

        return kept, stats


__all__ = [
    "LLMJudge",
    "LLMJudgeConfig",
    "build_judge_prompt",
    "extract_json_object",
    "evaluate_qa_with_llm_judge",
]


def evaluate_qa_with_llm_judge(
    context: str,
    question: str,
    answer: str,
    *,
    provider: str = "groq",
    api_key: str = "",
    model: str = "llama-3.1-8b-instant",
    **kwargs: Any,
) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """
    Functional wrapper: one-shot evaluation using a fresh :class:`LLMJudge` with ``LLMJudgeConfig``.

    Extra keyword arguments are forwarded to :class:`LLMJudgeConfig` (e.g. ``max_context_chars``).
    """
    cfg = LLMJudgeConfig(provider=provider, api_key=api_key, model=model, **kwargs)
    judge = LLMJudge(cfg)
    return judge.evaluate_triplet(context, question, answer)


if __name__ == "__main__":
    def _fake(**kw: Any) -> str:
        return '{"accuracy": 4, "relevance": 5, "coherence": 3}'

    _c = LLMJudgeConfig(api_key="test", min_accuracy=0.5)
    _j = LLMJudge(_c)
    _s, _ = _j.evaluate_triplet("ctx", "q", "a", complete_fn=_fake)
    assert _s is not None and _s["accuracy_raw"] == 4
    assert extract_json_object('```json\n{"accuracy": 1, "relevance": 2, "coherence": 3}\n```') is not None
    print("llm_judge self-check ok")
