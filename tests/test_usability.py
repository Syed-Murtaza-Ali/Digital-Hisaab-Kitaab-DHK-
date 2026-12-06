import pandas as pd

from tests.summarize_usability import summarize, sus_score


def row(vals):
    return {f"sus{i + 1}": v for i, v in enumerate(vals)}


def test_sus_formula():
    assert sus_score(row([5, 1] * 5)) == 100
    assert sus_score(row([1, 5] * 5)) == 0
    assert sus_score(row([3] * 10)) == 50
    assert sus_score(row([3] * 9 + [9])) is None  # out of range


def test_summary_skips_example_row():
    df = pd.read_csv("docs/usability_results_template.csv")
    assert "No data rows yet" in summarize(df)
    df.loc[0, "best_feature"] = "whatsapp"
    text = summarize(df)
    assert "SUS score" in text and "Rs 300" in text
