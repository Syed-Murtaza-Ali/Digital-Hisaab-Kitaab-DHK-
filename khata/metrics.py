"""Reading accuracy: compare what the AI read with the checked (true) lines.

Used in two places:
- the app, on every Save: AI draft vs. the table the user corrected and saved;
- tests/evaluate_extraction.py: AI output vs. hand-typed ground-truth files.
"""
from __future__ import annotations

import math

from .ledger import normalize_name

FIELDS = ("name", "amount", "type", "date")


def _amount(e) -> float | None:
    try:
        v = float(str(e.get("amount")).replace(",", ""))
        return None if math.isnan(v) else v
    except (TypeError, ValueError):
        return None


def _date(e) -> str:
    v = e.get("date")
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return ""
    return str(v)[:10]


def field_ok(field: str, pred: dict, truth: dict) -> bool:
    if field == "name":
        return normalize_name(str(pred.get("customer_name") or "")) == \
            normalize_name(str(truth.get("customer_name") or ""))
    if field == "amount":
        a, b = _amount(pred), _amount(truth)
        return a is not None and b is not None and abs(a - b) < 0.5
    if field == "type":
        return str(pred.get("entry_type") or "") == str(truth.get("entry_type") or "")
    if field == "date":
        return _date(pred) == _date(truth)
    raise ValueError(field)


def match(pred: list[dict], truth: list[dict]) -> list[tuple[dict, dict | None]]:
    """Pair each true line with at most one AI line.

    Name counts more than amount, so a line whose amount was misread is still
    found (and counted as an amount error, not as a missed line). The best
    pairs are taken first so one good match can't be stolen by a weaker one.
    """
    scored = []
    for ti, t in enumerate(truth):
        for pi, p in enumerate(pred):
            same_name = field_ok("name", p, t)
            same_amt = field_ok("amount", p, t)
            if not (same_name or same_amt):
                continue
            score = 2 * same_name + same_amt + 0.5 * field_ok("type", p, t) + 0.25 * field_ok("date", p, t)
            scored.append((score, -abs(ti - pi), ti, pi))  # tie-break: same position on the page
    scored.sort(reverse=True)
    t_used, p_used, pairs = set(), set(), {}
    for _, _, ti, pi in scored:
        if ti in t_used or pi in p_used:
            continue
        t_used.add(ti)
        p_used.add(pi)
        pairs[ti] = pi
    return [(t, pred[pairs[i]] if i in pairs else None) for i, t in enumerate(truth)]


def compare(pred: list[dict], truth: list[dict]) -> dict:
    """Counts for one page. Rates are computed later by summing counts over pages."""
    pairs = match(pred, truth)
    found = [(t, p) for t, p in pairs if p is not None]
    out = {
        "truth_lines": len(truth),
        "ai_lines": len(pred),
        "lines_found": len(found),
        "lines_missed": len(truth) - len(found),       # the user had to add them
        "lines_extra": len(pred) - len(found),          # the user deleted them
    }
    for f in FIELDS:
        out[f"{f}_ok"] = sum(field_ok(f, p, t) for t, p in found)
    out["lines_perfect"] = sum(all(field_ok(f, p, t) for f in FIELDS) for t, p in found)
    return out


def rates(counts) -> dict:
    """Headline percentages from summed counts (a dict or a pandas Series of sums).

    Field accuracy is out of all true lines, so a missed line counts as wrong
    for every field: this is the honest "how much did I have to type" number.
    """
    n = counts["truth_lines"]
    ai = counts["ai_lines"]
    out = {
        "line_recall": counts["lines_found"] / n if n else None,
        "line_precision": counts["lines_found"] / ai if ai else None,
        "perfect_lines": counts["lines_perfect"] / n if n else None,
    }
    for f in FIELDS:
        out[f"{f}_accuracy"] = counts[f"{f}_ok"] / n if n else None
    return out
