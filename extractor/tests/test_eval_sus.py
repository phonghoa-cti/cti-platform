from __future__ import annotations

from pathlib import Path

import pytest

from extractor.eval import sus


def test_sus_score_reference_points() -> None:
    assert sus.sus_score([3] * 10) == 50.0
    assert sus.sus_score([5, 1] * 5) == 100.0
    assert sus.sus_score([1, 5] * 5) == 0.0
    assert sus.sus_score([4, 2, 4, 2, 4, 2, 4, 2, 4, 2]) == 75.0


@pytest.mark.parametrize("answers", [[3] * 9, [0] + [3] * 9, [6] + [3] * 9])
def test_sus_score_rejects_bad_answers(answers: list[int]) -> None:
    with pytest.raises(sus.SusError):
        sus.sus_score(answers)


def test_load_and_summarize_csv_with_bom(tmp_path: Path) -> None:
    path = tmp_path / "responses.csv"
    path.write_text(
        "respondent,q1,q2,q3,q4,q5,q6,q7,q8,q9,q10\nr01,5,1,5,1,5,1,5,1,5,1\nr02,3,3,3,3,3,3,3,3,3,3\n,,,,,,,,,,\n",
        encoding="utf-8-sig",
    )
    summary = sus.summarize(sus.load_responses(path))
    assert summary["n"] == 2 and summary["mean"] == 75.0 and summary["min"] == 50.0
    assert [s["respondent"] for s in summary["scores"]] == ["r01", "r02"]


def test_cli_reports_bad_row(tmp_path: Path, capsys) -> None:
    path = tmp_path / "responses.csv"
    path.write_text("respondent,q1,q2,q3,q4,q5,q6,q7,q8,q9,q10\nr01,5,x,5,1,5,1,5,1,5,1\n", encoding="utf-8")
    assert sus.main(["--responses", str(path)]) == 2
    assert "dòng 2" in capsys.readouterr().err


def test_template_and_form_are_present() -> None:
    folder = Path(__file__).parents[2] / "extractor" / "eval" / "sus"
    header = (folder / "responses-template.csv").read_text(encoding="utf-8").strip()
    assert header == "respondent," + ",".join(sus.QUESTIONS)
    form = (folder / "sus-form-vi.md").read_text(encoding="utf-8")
    assert all(f"| {q} |" in form for q in sus.QUESTIONS)
