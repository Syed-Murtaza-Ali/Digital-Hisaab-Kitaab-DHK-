"""Summarise shopkeeper usability tests (docs/USABILITY_TEST.md) for the Testing Report.

Usage:  python -m tests.summarize_usability docs/usability_results.csv
Prints Markdown tables you can paste into the report.
"""
from __future__ import annotations

import sys

import pandas as pd

TASKS = {
    "t1": "Scan a page",
    "t2": "Correct a line and save",
    "t3": "Find total udhaar and riskiest customer",
    "t4": "Send a WhatsApp reminder",
    "t5": "Record a payment",
    "t6": "Record udhaar by voice",
    "t7": "Switch the app to Urdu",
    "t8": "Make a bill with udhaar / take an order",
    "t9": "Reorder low stock / tell customer order is ready",
}


def sus_score(row) -> float | None:
    """Standard SUS: odd items (score-1), even items (5-score), sum x 2.5 -> 0..100."""
    try:
        vals = [float(row[f"sus{i}"]) for i in range(1, 11)]
    except (KeyError, TypeError, ValueError):
        return None
    if any(pd.isna(v) or not 1 <= v <= 5 for v in vals):
        return None
    return 2.5 * sum((v - 1) if i % 2 == 0 else (5 - v) for i, v in enumerate(vals))


def sus_label(score: float) -> str:
    if score >= 80.3:
        return "excellent"
    if score >= 68:
        return "good (above average)"
    if score >= 51:
        return "OK (below average)"
    return "poor"


def summarize(df: pd.DataFrame) -> str:
    df = df[~df.get("best_feature", pd.Series("", index=df.index)).astype(str).str.contains("EXAMPLE ROW")]
    out = [f"**Participants:** {len(df)}"]
    if df.empty:
        return out[0] + "\n\nNo data rows yet."

    df = df.assign(sus=df.apply(sus_score, axis=1))
    s = df.sus.dropna()
    if len(s):
        out.append(f"**SUS score:** mean **{s.mean():.1f}** / 100 ({sus_label(s.mean())}), "
                   f"range {s.min():.0f}–{s.max():.0f}, n = {len(s)}. Average across products is 68.")

    out.append("\n| Task | Success rate | Median time (s) | Fully unaided |\n|---|---|---|---|")
    for k, name in TASKS.items():
        succ = pd.to_numeric(df.get(f"{k}_success"), errors="coerce").dropna()
        secs = pd.to_numeric(df.get(f"{k}_seconds"), errors="coerce").dropna()
        if succ.empty:
            continue
        flag = " ⚠️" if succ.mean() < 0.8 else ""
        out.append(f"| {name} | {succ.mean():.0%}{flag} | {secs.median():.0f} | "
                   f"{int((succ == 1).sum())} of {len(succ)} |")

    extra = []
    for col, label in [("phone_comfort", "Phone comfort (1–5)"), ("trust_ai", "Trust in AI reading (1–5)"),
                       ("would_use", "Would use it (1–5)")]:
        v = pd.to_numeric(df.get(col), errors="coerce").dropna()
        if len(v):
            extra.append(f"| {label} | {v.mean():.1f} | {v.median():.1f} |")
    if extra:
        out.append("\n| Question | Mean | Median |\n|---|---|---|")
        out.extend(extra)

    pay = pd.to_numeric(df.get("pay_rs_month"), errors="coerce").dropna()
    if len(pay):
        out.append(f"\n**Willingness to pay:** median Rs {pay.median():.0f}/month, "
                   f"{(pay > 0).mean():.0%} would pay something (range Rs {pay.min():.0f}–{pay.max():.0f}).")

    if "missing" in df:
        wishes = [str(m) for m in df["missing"].dropna() if str(m).strip()]
        if wishes:
            out.append("\n**What shopkeepers said is missing:**")
            out.extend(f"- {w}" for w in wishes)

    if "sus" in df and len(s):
        cols = [c for c in ["participant", "shop_type", "age_band", "phone_comfort", "sus"] if c in df]
        out.append("\n" + df[cols].to_markdown(index=False, floatfmt=".1f")
                   if _has_tabulate() else "\n" + df[cols].to_string(index=False))
    return "\n".join(out)


def _has_tabulate() -> bool:
    try:
        import tabulate  # noqa: F401
        return True
    except ImportError:
        return False


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "docs/usability_results.csv"
    print(summarize(pd.read_csv(path)))
