"""Expenses: rent, bills, wages and the rest, so profit is real profit."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import biz, storage, ui
from .common import ctx, load, rs


def page() -> None:
    c = ctx()
    t = c.t
    ui.hero(c.shop, t("Write down every expense, so you know your real profit"))
    expenses = load("expenses")
    month = [x for x in expenses if str(x.get("date"))[:7] == c.today.isoformat()[:7]]
    shop_costs = [x for x in month if x.get("category") != "Home (owner)"]
    ui.kpis([
        (t("This month"), rs(sum(x["amount"] or 0 for x in shop_costs)), t("shop expenses")),
        (t("Today"), rs(sum(x["amount"] or 0 for x in expenses if str(x.get("date"))[:10] == c.today.isoformat())), ""),
        (t("Taken home"), rs(sum(x["amount"] or 0 for x in month if x.get("category") == "Home (owner)")),
         t("this month, not a shop expense")),
    ])
    left, right = st.columns([2, 3], gap="large")
    with left, st.container(border=True, key="card_exp_add"):
        ui.heading(t("Add an expense"))
        with st.form("exp_add", clear_on_submit=True, border=False):
            cat = st.selectbox(t("Category"), biz.EXPENSE_CATEGORIES, format_func=t)
            amount = st.number_input(t("Amount (Rs)"), min_value=0.0, step=100.0, format="%.0f")
            day = st.date_input(t("Date"), value=c.today)
            method = st.selectbox(t("Paid by"), [m for m in biz.PAY_METHODS if m != "udhaar"],
                                  format_func=lambda m: t(biz.PAY_LABELS[m]))
            note = st.text_input(t("Note (optional)"))
            if st.form_submit_button(t("Add expense"), type="primary") and amount > 0:
                storage.insert("expenses", {"category": cat, "amount": amount, "date": day, "method": method,
                                            "note": note or None}, c.shop_id)
                st.toast(t("Expense added"), icon="💸")
                st.rerun()
        st.caption(t("Money you take home for the family goes under \"Home (owner)\". It is shown apart, "
                     "not counted as a shop expense."))
    with right, st.container(border=True, key="card_exp_month"):
        ui.heading(t("This month by category"))
        if shop_costs:
            df = (pd.DataFrame(shop_costs).groupby("category", as_index=False)["amount"].sum())
            df["category"] = df.category.map(t)
            st.altair_chart(ui.rank_bars(df, "category", "amount", c.dark, {"cat": t("Category"),
                                                                             "value": t("Amount")}),
                            width="stretch")
        else:
            ui.empty("💸", t("No expenses this month"), t("Add rent, bills and wages on the left."))
    with st.container(border=True, key="card_exp_list"):
        ui.heading(t("All expenses"))
        if not expenses:
            st.caption(t("Nothing yet."))
            return
        recent = sorted(expenses, key=lambda x: (str(x.get("date")), x["id"]), reverse=True)
        st.dataframe(pd.DataFrame([{t("Date"): x.get("date"), t("Category"): t(x.get("category") or "Other"),
                                    t("Amount"): x.get("amount"), t("Paid by"): t(biz.PAY_LABELS.get(x.get("method"),
                                                                                              "💵 Cash")),
                                    t("Note"): x.get("note") or ""} for x in recent]),
                     hide_index=True, width="stretch",
                     column_config={t("Amount"): st.column_config.NumberColumn(format="Rs %d")})
        with st.expander(t("Delete an expense")):
            pick = st.selectbox(t("Expense"), [x["id"] for x in recent], index=None, key="exp_del",
                                format_func=lambda i: next(f"{x['date']} · {t(x['category'])} · {rs(x['amount'])}"
                                                           for x in recent if x["id"] == i))
            if st.button(t("Delete"), key="exp_del_go", disabled=pick is None):
                storage.delete("expenses", pick, c.shop_id)
                st.rerun()
