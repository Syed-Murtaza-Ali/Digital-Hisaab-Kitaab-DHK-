"""What every page needs: who is signed in, language, theme, date, AI settings, and shared helpers.

app.py fills the context once per run (`set_ctx`); each page reads it with `ctx()`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Callable

import pandas as pd
import streamlit as st

from .. import metrics, pages, storage
from ..ledger import AGE_BUCKETS, customer_summary

SAMPLES = Path(__file__).resolve().parent.parent.parent / "sample_data"
EDIT_COLS = ["customer_name", "phone", "date", "entry_type", "amount", "items", "confidence"]
BUCKETS = [b[2] for b in AGE_BUCKETS]
MODE_LABELS = {"quick": "⚡ Quick", "normal": "⚖️ Normal", "careful": "🧠 Careful"}


@dataclass
class Ctx:
    t: Callable
    lang: str
    dark: bool
    role: str
    shop_id: str
    shop: str
    today: date
    model: str | None = None
    use_ai: bool = True
    hosted: bool = False
    local: bool = True
    kind: str = "kiryana"
    modules: list[str] = field(default_factory=list)
    configured: bool = True     # the owner has chosen a shop type


_CTX: Ctx | None = None


def set_ctx(c: Ctx) -> None:
    global _CTX
    _CTX = c


def ctx() -> Ctx:
    assert _CTX is not None, "set_ctx() must run before a page"
    return _CTX


# ---------------------------------------------------------------- small helpers
def first_line(exc: Exception) -> str:
    return str(exc).splitlines()[0][:200] if str(exc) else type(exc).__name__


def type_label(k: str) -> str:
    t = ctx().t
    return t("🧾 Udhaar") if k == "credit" else t("💵 Payment")


def risk_word(r: str) -> str:
    t = ctx().t
    return {"High": t("🔴 High"), "Medium": t("🟡 Medium"), "Low": t("🟢 Low")}.get(r, r)


def rs(v) -> str:
    try:
        return f"Rs {float(v):,.0f}"
    except (TypeError, ValueError):
        return "Rs 0"


@st.cache_data(max_entries=8, show_spinner=False)
def pdf_page(data: bytes, index: int) -> bytes:
    return pages.pdf_page_image(data, index)


@st.cache_data(max_entries=8, show_spinner=False)
def pdf_count(data: bytes) -> int:
    return pages.pdf_page_count(data)


@st.cache_data(ttl=300, show_spinner=False)
def db_status() -> tuple[bool, str]:
    try:
        return True, storage.check_connection()
    except Exception as exc:  # noqa: BLE001 - shown to the user
        return False, f"{type(exc).__name__}: {str(exc).splitlines()[0][:160]}"


def ledger_data() -> tuple[list[dict], pd.DataFrame, pd.DataFrame]:
    """(entries, per-customer summary, customers who owe) for the signed-in shop."""
    c = ctx()
    try:
        entries = storage.all_entries(c.shop_id)
    except Exception as exc:  # noqa: BLE001
        st.error(c.t("Couldn't load the credit book from the database: {err}", err=first_line(exc)), icon="🔴")
        entries = []
    summary = customer_summary(entries, today=c.today)
    owing = summary[summary.outstanding > 0] if not summary.empty else summary
    return entries, summary, owing


def load(table: str, **where) -> list[dict]:
    """Rows of a shop table, or [] with an error on screen if the database fails."""
    c = ctx()
    try:
        return storage.rows(table, c.shop_id, **where)
    except Exception as exc:  # noqa: BLE001
        st.error(c.t("Couldn't load data from the database: {err}", err=first_line(exc)), icon="🔴")
        return []


def editor_columns() -> dict:
    t = ctx().t
    return {
        "customer_name": st.column_config.TextColumn(t("Customer"), required=True),
        "phone": st.column_config.TextColumn(t("Phone")),
        "date": st.column_config.TextColumn(t("Date"), help="YYYY-MM-DD"),
        "entry_type": st.column_config.SelectboxColumn(
            t("Type"), options=["credit", "payment"], required=True,
            help=t("credit = udhaar given · payment = money received")),
        "amount": st.column_config.NumberColumn(t("Amount"), min_value=0, step=10, format="Rs %d"),
        "items": st.column_config.TextColumn(t("Items")),
        "confidence": st.column_config.ProgressColumn(t("Sure?"), min_value=0.0, max_value=1.0, format="%.2f"),
    }


def check_and_save(draft_key: str, ai_key: str, meta_key: str, editor_key: str, source: str) -> None:
    """The shared 'check and correct' table: edit lines, see totals, save (and log accuracy)."""
    c = ctx()
    t = c.t
    df = pd.DataFrame(st.session_state[draft_key])
    for col in EDIT_COLS:
        if col not in df:
            df[col] = None
    df = df[EDIT_COLS]
    low = int((pd.to_numeric(df["confidence"], errors="coerce").fillna(1) < 0.7).sum())
    if low:
        st.warning(t("{n} line(s) were hard to read. Please check them.", n=low), icon="🔎")
    edited = st.data_editor(df, num_rows="dynamic", width="stretch", key=editor_key, hide_index=True,
                            column_config=editor_columns())
    total_credit = pd.to_numeric(edited.loc[edited.entry_type == "credit", "amount"], errors="coerce").sum()
    total_paid = pd.to_numeric(edited.loc[edited.entry_type == "payment", "amount"], errors="coerce").sum()
    st.caption(t("**{n} lines** · udhaar **Rs {c}** · payments **Rs {p}**",
                 n=len(edited), c=f"{total_credit:,.0f}", p=f"{total_paid:,.0f}"))
    ai_read = st.session_state.get(ai_key)
    log_it = False
    if ai_read is not None:
        log_it = st.checkbox(t("🧪 Count this in the accuracy test"), value=True, key=f"log_{editor_key}",
                             help=t("Compares what the AI read with the table you save. Only useful if you "
                                    "have checked every line. See the Accuracy tab."))
    b1, b2 = st.columns([3, 1])
    if b1.button(t("✅ Save to credit book"), type="primary", width="stretch", key=f"save_{editor_key}"):
        rows = edited.dropna(subset=["customer_name", "amount"]).to_dict("records")
        for r in rows:
            r["source"] = source
        n = storage.add_entries(rows, c.shop_id)
        if log_it:
            try:
                storage.log_read({**st.session_state.get(meta_key, {}), **metrics.compare(ai_read, rows),
                                  "ai_entries": ai_read, "saved_entries": rows}, c.shop_id)
            except Exception as exc:  # noqa: BLE001 - never lose a save because of the test log
                st.toast(t("Saved, but the accuracy log failed: {err}", err=first_line(exc)), icon="⚠️")
        for k in (draft_key, ai_key):
            st.session_state.pop(k, None)
        st.toast(t("Saved {n} entries to the credit book", n=n), icon="✅")
        st.rerun()
    if b2.button(t("Discard"), width="stretch", key=f"discard_{editor_key}"):
        for k in (draft_key, ai_key):
            st.session_state.pop(k, None)
        st.rerun()


def wa_button(label: str, phone: str | None, message: str, key: str) -> None:
    """WhatsApp link button; disabled (with a hint) when the number isn't a valid PK mobile."""
    from ..reminders import to_pk_msisdn, whatsapp_link
    t = ctx().t
    ok = bool(to_pk_msisdn(phone or ""))
    st.link_button(label, whatsapp_link(phone or "", message) if ok else "https://wa.me/", disabled=not ok,
                   width="stretch", type="primary")
    if not ok:
        st.caption(t("Add a valid mobile number (03xx xxxxxxx) to send on WhatsApp."))


# Pages registered by app.py (for links between pages): key -> st.Page
PAGES: dict = {}


def link(key: str, label: str, icon: str | None = None) -> None:
    """A link to another page, shown only if that page is switched on."""
    if key in PAGES:
        st.page_link(PAGES[key], label=label, icon=icon)


def period_bounds(choice: str, today: date) -> tuple[date, date]:
    from datetime import timedelta
    if choice == "today":
        return today, today
    if choice == "week":
        return today - timedelta(days=today.weekday()), today
    if choice == "month":
        return today.replace(day=1), today
    if choice == "last_month":
        end = today.replace(day=1) - timedelta(days=1)
        return end.replace(day=1), end
    if choice == "30d":
        return today - timedelta(days=29), today
    return today.replace(month=1, day=1), today  # year


PERIODS = {"today": "Today", "week": "This week", "month": "This month", "last_month": "Last month",
           "30d": "Last 30 days", "year": "This year"}


def customer_names() -> list[str]:
    """Known customer names (customer list + credit book), for pick-or-type boxes."""
    c = ctx()
    names: dict[str, str] = {}
    try:
        from ..ledger import normalize_name
        for r in storage.rows("customers", c.shop_id):
            names.setdefault(normalize_name(r["name"]), r["name"])
        for e in storage.all_entries(c.shop_id):
            names.setdefault(normalize_name(e["customer_name"]), e["customer_name"])
    except Exception:  # noqa: BLE001 - suggestions only
        pass
    return sorted(v for k, v in names.items() if k)


def phone_for(name: str | None) -> str | None:
    """Last known phone number for a customer name."""
    if not name:
        return None
    from ..ledger import normalize_name
    c = ctx()
    key = normalize_name(name)
    try:
        for r in storage.rows("customers", c.shop_id):
            if normalize_name(r["name"]) == key and r.get("phone"):
                return r["phone"]
        for e in reversed(storage.all_entries(c.shop_id)):
            if normalize_name(e["customer_name"]) == key and e.get("phone"):
                return e["phone"]
    except Exception:  # noqa: BLE001
        pass
    return None


def remember_customer(name: str | None, phone: str | None = None) -> None:
    """Add a new customer to the customer list (or fill in a missing phone)."""
    if not name or not name.strip():
        return
    from ..ledger import normalize_name
    c = ctx()
    key = normalize_name(name)
    for r in storage.rows("customers", c.shop_id):
        if normalize_name(r["name"]) == key:
            if phone and not r.get("phone"):
                storage.update("customers", r["id"], {"phone": phone}, c.shop_id)
            return
    storage.insert("customers", {"name": name.strip(), "phone": phone or None}, c.shop_id)
