"""Shopkeeper's daily WhatsApp summary, and the distributor's view across shops."""
from __future__ import annotations

import random
from datetime import date, timedelta

import pandas as pd

from .ledger import AGE_BUCKETS, customer_summary

OVERDUE = [b[2] for b in AGE_BUCKETS[2:]]  # 61-90 and 90+ days


def _rs(v: float) -> str:
    return f"Rs {v:,.0f}"


# ---------------------------------------------------------------- daily summary
def day_figures(entries: list[dict], summary: pd.DataFrame, day: date) -> dict:
    df = pd.DataFrame(entries)
    if df.empty:
        today_rows = df
    else:
        today_rows = df[df["date"].astype(str).str[:10] == day.isoformat()]
    amt = lambda kind: float(pd.to_numeric(  # noqa: E731
        today_rows.loc[today_rows.entry_type == kind, "amount"], errors="coerce").sum()) if len(today_rows) else 0.0
    owing = summary[summary.outstanding > 0] if not summary.empty else summary
    top = owing.sort_values(["risk_score", "outstanding"], ascending=False).head(3) if len(owing) else owing
    return {
        "credit_today": amt("credit"),
        "credit_today_n": int((today_rows.entry_type == "credit").sum()) if len(today_rows) else 0,
        "paid_today": amt("payment"),
        "paid_today_n": int((today_rows.entry_type == "payment").sum()) if len(today_rows) else 0,
        "outstanding": float(owing.outstanding.sum()) if len(owing) else 0.0,
        "owing_n": len(owing),
        "overdue": float(owing[OVERDUE].sum().sum()) if len(owing) else 0.0,
        "overdue_n": int((owing[OVERDUE].sum(axis=1) > 0).sum()) if len(owing) else 0,
        "top": [(r.customer, float(r.outstanding), int(r.oldest_unpaid_days)) for r in top.itertuples()],
    }


def daily_summary(entries: list[dict], summary: pd.DataFrame, day: date, shop: str, lang: str = "ur",
                  extra: dict | None = None) -> str:
    """A short message the shopkeeper sends to their own WhatsApp at closing time.

    extra (optional, from the shop pages): sales, sales_n, cash_in, expenses, orders_due, orders_ready,
    low_stock. Only the figures given are shown."""
    f = day_figures(entries, summary, day)
    x = extra or {}
    when = day.strftime("%d %b %Y")
    if lang == "ur":
        lines = [f"📒 *{shop}*: آج کا حساب ({when})",
                 f"🧾 آج ادھار دیا: {_rs(f['credit_today'])} ({f['credit_today_n']} اندراج)",
                 f"💵 آج وصول ہوا: {_rs(f['paid_today'])} ({f['paid_today_n']} اندراج)",
                 f"📊 کل بقایا: {_rs(f['outstanding'])}، {f['owing_n']} گاہکوں سے",
                 f"⏰ 60 دن سے پرانا: {_rs(f['overdue'])} ({f['overdue_n']} گاہک)"]
        lines[1:1] = _extra_lines(x, "ur")
        if f["top"]:
            lines.append("📞 آج ان کو یاد دہانی کریں:")
            lines += [f"  {i}. {n}: {_rs(a)} ({d} دن)" for i, (n, a, d) in enumerate(f["top"], 1)]
        lines.append("— ڈیجیٹل حساب کتاب")
    else:
        lines = [f"📒 *{shop}*: today's summary ({when})",
                 f"🧾 Udhaar given today: {_rs(f['credit_today'])} ({f['credit_today_n']} entries)",
                 f"💵 Received today: {_rs(f['paid_today'])} ({f['paid_today_n']} entries)",
                 f"📊 Total outstanding: {_rs(f['outstanding'])} from {f['owing_n']} customers",
                 f"⏰ Older than 60 days: {_rs(f['overdue'])} ({f['overdue_n']} customers)"]
        lines[1:1] = _extra_lines(x, "en")
        if f["top"]:
            lines.append("📞 Remind these today:")
            lines += [f"  {i}. {n}: {_rs(a)} ({d} days)" for i, (n, a, d) in enumerate(f["top"], 1)]
        lines.append("— Digital Hisaab Kitaab")
    return "\n".join(lines)


def _extra_lines(x: dict, lang: str) -> list[str]:
    ur = lang == "ur"
    out = []
    if "sales" in x:
        out.append(f"🛒 آج کی فروخت: {_rs(x['sales'])} ({x.get('sales_n', 0)} بل)" if ur
                   else f"🛒 Sales today: {_rs(x['sales'])} ({x.get('sales_n', 0)} bills)")
    if "cash_in" in x:
        out.append(f"💰 گلے میں آیا: {_rs(x['cash_in'])}" if ur else f"💰 Money in: {_rs(x['cash_in'])}")
    if x.get("expenses"):
        out.append(f"💸 آج کے خرچے: {_rs(x['expenses'])}" if ur else f"💸 Expenses today: {_rs(x['expenses'])}")
    if x.get("orders_due") or x.get("orders_ready"):
        out.append(f"🧵 آرڈر: {x.get('orders_due', 0)} کل تک دینے ہیں، {x.get('orders_ready', 0)} تیار پڑے ہیں" if ur
                   else f"🧵 Orders: {x.get('orders_due', 0)} due by tomorrow, {x.get('orders_ready', 0)} ready to collect")
    if x.get("low_stock"):
        out.append(f"📦 ختم ہونے والا سامان: {x['low_stock']} چیزیں" if ur
                   else f"📦 Running low: {x['low_stock']} items")
    return out


# ---------------------------------------------------------------- distributor view
def network_table(entries: list[dict], today: date, names: dict[str, str] | None = None) -> pd.DataFrame:
    """One row per shop with aggregate credit health. No customer names leave the shop."""
    names = names or {}
    cols = ["shop_id", "shop", "customers_owing", "outstanding", "overdue", "overdue_share",
            "high_risk", "last_entry", "entries_30d", *[b[2] for b in AGE_BUCKETS], "health"]
    df = pd.DataFrame(entries)
    if df.empty:
        return pd.DataFrame(columns=cols)
    rows = []
    for sid, g in df.groupby("shop_id"):
        summ = customer_summary(g.to_dict("records"), today=today)
        owing = summ[summ.outstanding > 0] if not summ.empty else summ
        dates = pd.to_datetime(g["date"], errors="coerce")
        outstanding = float(owing.outstanding.sum()) if len(owing) else 0.0
        overdue = float(owing[OVERDUE].sum().sum()) if len(owing) else 0.0
        share = overdue / outstanding if outstanding else 0.0
        rows.append({
            "shop_id": sid, "shop": names.get(sid, sid.replace("_", " ").title()),
            "customers_owing": len(owing), "outstanding": outstanding, "overdue": overdue,
            "overdue_share": share, "high_risk": int((owing.risk == "High").sum()) if len(owing) else 0,
            "last_entry": dates.max().date() if dates.notna().any() else None,
            "entries_30d": int((dates >= pd.Timestamp(today - timedelta(days=30))).sum()),
            **{b[2]: float(owing[b[2]].sum()) if len(owing) else 0.0 for b in AGE_BUCKETS},
            "health": "High" if share >= 0.35 else "Medium" if share >= 0.15 else "Low",
        })
    out = pd.DataFrame(rows, columns=cols)
    dup = out.shop.duplicated(keep=False)  # two shops with the same name stay apart
    out.loc[dup, "shop"] = out.loc[dup, "shop"] + " (" + out.loc[dup, "shop_id"] + ")"
    return out.sort_values("overdue_share", ascending=False)


# ---------------------------------------------------------------- demo network
DEMO_SHOPS = {
    "demo_ghausia": "Ghausia Store", "demo_bismillah": "Bismillah Kiryana",
    "demo_al_rehman": "Al-Rehman General Store", "demo_city": "City Mart",
    "demo_faisal": "Faisal Traders",
}
_FIRST = ["Aslam", "Bilal", "Nasreen", "Rashid", "Zubair", "Kamran", "Sadia", "Imran", "Farhan",
          "Shazia", "Tariq", "Hina", "Usman", "Rubina", "Naveed", "Asma", "Waqas", "Saima"]
_SUFFIX = ["bhai", "sahab", "", "", "baji"]
_ITEMS = ["aata 10kg", "ghee", "cheeni 5kg", "doodh", "chawal", "daal", "chai patti", "sabun", "anday"]


def demo_network(today: date, seed: int = 7) -> dict[str, list[dict]]:
    """Synthetic but realistic ledgers for a few shops, each with its own payment culture."""
    rnd = random.Random(seed)
    out = {}
    for k, sid in enumerate(DEMO_SHOPS):
        discipline = [0.9, 0.6, 0.85, 0.45, 0.9][k]  # share of udhaar customers pay back
        rows = []
        for c in rnd.sample(_FIRST, rnd.randint(7, 12)):
            name = f"{c} {rnd.choice(_SUFFIX)}".strip()
            for _ in range(rnd.randint(2, 6)):
                d = today - timedelta(days=rnd.randint(0, 130))
                amt = rnd.choice([300, 450, 600, 850, 1200, 1500, 2200, 3000])
                rows.append({"customer_name": name, "entry_type": "credit", "amount": amt,
                             "date": d.isoformat(), "items": rnd.choice(_ITEMS), "source": "demo",
                             "confidence": 1.0})
                if rnd.random() < discipline:
                    pd_ = d + timedelta(days=rnd.randint(5, 40))
                    if pd_ <= today:
                        rows.append({"customer_name": name, "entry_type": "payment",
                                     "amount": amt if rnd.random() < .8 else amt // 2,
                                     "date": pd_.isoformat(), "source": "demo", "confidence": 1.0})
        out[sid] = rows
    return out
