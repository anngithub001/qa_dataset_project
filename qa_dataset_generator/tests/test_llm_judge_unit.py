"""Unit tests for llm_judge (no API calls)."""

from qa_dataset_generator.utils.llm_judge import LLMJudge, LLMJudgeConfig, extract_json_object


def test_extract_json_plain():
    o = extract_json_object('{"accuracy": 4, "relevance": 5, "coherence": 3}')
    assert o["accuracy"] == 4 and o["coherence"] == 3


def test_extract_json_fenced():
    text = 'Here:\n```json\n{"accuracy": 2, "relevance": 2, "coherence": 2}\n```'
    o = extract_json_object(text)
    assert o["coherence"] == 2


def test_evaluate_mock():
    def fake_complete(**kw):
        return '{"accuracy": 5, "relevance": 4, "coherence": 5}'

    cfg = LLMJudgeConfig(api_key="x", min_accuracy=0.5, min_relevance=0.5, min_coherence=0.5)
    j = LLMJudge(cfg)
    scores, _ = j.evaluate_triplet("ctx", "q?", "a", complete_fn=fake_complete)
    assert scores["accuracy"] == 1.0 and scores["accuracy_raw"] == 5


def test_threshold_fail():
    def fake_low(**kw):
        return '{"accuracy": 1, "relevance": 1, "coherence": 1}'

    cfg = LLMJudgeConfig(api_key="x", min_accuracy=0.99, min_relevance=0.99, min_coherence=0.99)
    j = LLMJudge(cfg)
    row = j.annotate_pair(
        {"input": "c", "instruction": "q", "response": "a"},
        complete_fn=fake_low,
    )
    assert row["llm_judge"]["threshold_passed"] is False
