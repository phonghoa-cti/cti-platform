from __future__ import annotations

from phonghoa_extractor.evaluate import Score, find_hallucinations, macro_average, score_iocs_by_type

GOLD = [
    {"type": "domain", "value": "xau.example", "role": "attacker"},
    {"type": "domain", "value": "victim.example", "role": "victim"},
    {"type": "md5", "value": "b" * 32, "role": "attacker"},
]


def test_score_by_type_splits_types_and_ignores_victim_gold() -> None:
    scores = score_iocs_by_type(["XAU[.]EXAMPLE", "victim.example", "a" * 32], GOLD)
    assert scores["domain"] == Score(tp=1, fp=1, fn=0)
    assert scores["md5"] == Score(tp=0, fp=1, fn=1)


def test_score_by_type_puts_unparseable_predictions_in_invalid() -> None:
    scores = score_iocs_by_type(["không phải IOC"], GOLD)
    assert scores["invalid"] == Score(tp=0, fp=1, fn=0)
    assert scores["domain"] == Score(tp=0, fp=0, fn=1)


def test_macro_average_skips_empty_classes_and_handles_none() -> None:
    macro = macro_average({"a": Score(1, 0, 0), "b": Score(0, 1, 1), "c": Score(0, 0, 0)})
    assert macro == {"precision": 0.5, "recall": 0.5, "f1": 0.5, "classes": 2}
    assert macro_average({"c": Score(0, 0, 0)}) is None


def test_hallucination_accepts_defanged_source_and_counts_invented() -> None:
    text = "Máy chủ XAU[.]EXAMPLE và hxxps://drop[.]example/p được nhắc tới."
    unique, invented = find_hallucinations(
        ["xau.example", "XAU.EXAMPLE", "https://drop.example/p", "ghost.example", "rác"], text
    )
    assert unique == 4
    assert invented == ["ghost.example", "rác"]


def test_hallucination_on_empty_prediction() -> None:
    assert find_hallucinations([], "văn bản") == (0, [])
