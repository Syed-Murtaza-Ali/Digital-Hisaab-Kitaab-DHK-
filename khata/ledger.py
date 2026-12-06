"""Ledger analytics: balances, FIFO ageing buckets and an explainable risk score."""
from __future__ import annotations

import re
from datetime import date, datetime

import pandas as pd

AGE_BUCKETS = [(0, 30, "0-30 days"), (31, 60, "31-60 days"),
               (61, 90, "61-90 days"), (91, 10**6, "90+ days")]


def normalize_name(name: str) -> str:
    """Key used to merge the same customer written slightly differently."""
    # Prefer the Roman transliteration in brackets: "اسلم (Aslam)" -> "aslam"
    m = re.search(r"\(([^)]+)\)", name or "")
    base = m.group(1) if m else (name or "")
    base = re.sub(r"\b(bhai|sahab|sahib|saab|baji|ji|uncle|chacha)\b", "", base, flags=re.I)
    return re.sub(r"[^a-z0-9؀-ۿ]+", " ", base.lower()).strip()


def _to_date(value, fallback: date) -> date:
    if value in (None, "", "NaT") or (isinstance(value, float) and pd.isna(value)):
        return fallback
    if isinstance(value, date):
        return value if not isinstance(value, datetime) else value.date()
    try:
        return datetime.fromisoformat(str(value)[:10]).date()
    except ValueError:
        return fallback


def entries_frame(entries: list[dict], today: date) -> pd.DataFrame:
    df = pd.DataFrame(entries)
    if df.empty:
        return pd.DataFrame(columns=["customer_name", "key", "entry_type", "amount", "date", "phone"])
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0).abs()
    df["date"] = [_to_date(v, today) for v in df.get("date", [None] * len(df))]
    df["key"] = df["customer_name"].map(normalize_name)
    if "phone" not in df:
        df["phone"] = None
    return df.sort_values(["key", "date"]).reset_index(drop=True)


def _fifo_open_credits(rows: pd.DataFrame) -> list[tuple[date, float]]:
    """Apply payments to the oldest credits first; return still-unpaid credit slices."""
    open_credits: list[list] = []
    advance = 0.0
    for _, r in rows.iterrows():
        if r["entry_type"] == "credit":
            amt = r["amount"]
            if advance > 0:  # customer had paid in advance
                used = min(advance, amt)
                advance -= used
                amt -= used
            if amt > 0:
                open_credits.append([r["date"], amt])
        else:
            pay = r["amount"]
            while pay > 0 and open_credits:
                take = min(pay, open_credits[0][1])
                open_credits[0][1] -= take
                pay -= take
                if open_credits[0][1] <= 1e-9:
                    open_credits.pop(0)
            advance += pay
    return [(d, a) for d, a in open_credits]


def risk_score(outstanding: float, oldest_days: int, days_since_payment: int | None,
               repay_ratio: float, typical_balance: float) -> tuple[int, list[str]]:
    """0-100 score; higher = more likely to go bad. Returns (score, reasons).

    Deliberately simple and explainable so a shopkeeper can trust it:
      40 pts  age of oldest unpaid udhaar (full at 90+ days)
      25 pts  days without a payment while money is owed (full at 60+)
      20 pts  share of udhaar never repaid (phased in over the first 30 days)
      15 pts  size of balance relative to the shop's median balance (full at 3x)
    """
    if outstanding <= 0:
        return 0, ["No balance due"]
    reasons = []
    age_pts = 40 * min(oldest_days / 90, 1)
    if oldest_days > 60:
        reasons.append(f"Oldest unpaid udhaar is {oldest_days} days old")

    # Only the payment gap *while money is owed* matters: someone who cleared
    # their old balance and took fresh udhaar 10 days ago is not 70 days late.
    never_paid = days_since_payment is None or pd.isna(days_since_payment)
    gap = oldest_days if never_paid else min(int(days_since_payment), oldest_days)
    pay_pts = 25 * min(gap / 60, 1)
    if gap > 30:
        reasons.append("Has never made a payment" if never_paid
                       else f"No payment for {gap} days")

    # "Has repaid little" only means something once the udhaar has had time to be repaid:
    # a 2-day-old bill with nothing paid is normal, so this signal grows over the first 30 days.
    ratio_pts = 20 * (1 - min(max(repay_ratio, 0), 1)) * min(oldest_days / 30, 1)
    if repay_ratio < 0.3 and oldest_days > 30:
        reasons.append(f"Has repaid only {repay_ratio:.0%} of total udhaar")

    rel = outstanding / typical_balance if typical_balance > 0 else 1
    size_pts = 15 * min(rel / 3, 1)
    if rel >= 2:
        reasons.append(f"Balance is {rel:.1f}x a typical customer's")

    score = int(round(age_pts + pay_pts + ratio_pts + size_pts))
    return score, reasons or ["Paying regularly"]


def risk_band(score: int) -> str:
    return "High" if score >= 60 else "Medium" if score >= 35 else "Low"


def customer_summary(entries: list[dict], today: date | None = None) -> pd.DataFrame:
    """One row per customer with balance, ageing buckets and risk."""
    today = today or date.today()
    df = entries_frame(entries, today)
    cols = ["customer", "phone", "total_credit", "total_paid", "outstanding",
            *[b[2] for b in AGE_BUCKETS], "oldest_unpaid_days", "last_payment",
            "days_since_payment", "risk_score", "risk", "why"]
    if df.empty:
        return pd.DataFrame(columns=cols)

    rows = []
    for key, g in df.groupby("key", sort=False):
        credit = g.loc[g.entry_type == "credit", "amount"].sum()
        paid = g.loc[g.entry_type == "payment", "amount"].sum()
        open_slices = _fifo_open_credits(g)
        buckets = {b[2]: 0.0 for b in AGE_BUCKETS}
        for d, amt in open_slices:
            age = (today - d).days
            for lo, hi, label in AGE_BUCKETS:
                if lo <= age <= hi or (age < 0 and lo == 0):
                    buckets[label] += amt
                    break
        pays = g.loc[g.entry_type == "payment", "date"]
        last_pay = max(pays) if len(pays) else None
        phones = g["phone"].dropna()
        rows.append({
            # most frequent spelling is the display name
            "customer": g["customer_name"].mode().iat[0],
            "phone": phones.iat[-1] if len(phones) else None,
            "total_credit": credit,
            "total_paid": paid,
            "outstanding": max(credit - paid, 0.0),
            **buckets,
            "oldest_unpaid_days": (today - open_slices[0][0]).days if open_slices else 0,
            "last_payment": last_pay,
            "days_since_payment": (today - last_pay).days if last_pay else None,
            "repay_ratio": paid / credit if credit else 1.0,
        })

    out = pd.DataFrame(rows)
    owing = out.loc[out.outstanding > 0, "outstanding"]
    typical = float(owing.median()) if len(owing) else 0.0
    scored = [risk_score(r.outstanding, r.oldest_unpaid_days, r.days_since_payment,
                         r.repay_ratio, typical) for r in out.itertuples()]
    out["risk_score"] = [s for s, _ in scored]
    out["risk"] = out["risk_score"].map(risk_band)
    out["why"] = ["; ".join(r) for _, r in scored]
    out = out.drop(columns="repay_ratio")
    return out[cols].sort_values(["risk_score", "outstanding"], ascending=False).reset_index(drop=True)


def ageing_totals(summary: pd.DataFrame) -> dict[str, float]:
    return {b[2]: float(summary[b[2]].sum()) if not summary.empty else 0.0 for b in AGE_BUCKETS}
