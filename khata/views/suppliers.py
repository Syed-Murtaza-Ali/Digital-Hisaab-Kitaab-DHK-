"""Suppliers: who you buy from, what you owe them, and payments made."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import shop as logic, storage, ui
from .common import ctx, load, rs, wa_button


def page() -> None:
    c = ctx()
    t = c.t
    ui.hero(c.shop, t("What you owe your suppliers, and every purchase and payment"))
    suppliers = load("suppliers")
    txns = load("supplier_txns")
    bal = logic.supplier_balances(suppliers, txns)
    month = [x for x in txns if str(x.get("date"))[:7] == c.today.isoformat()[:7]]
    ui.kpis([
        (t("Suppliers"), f"{len(bal)}", ""),
        (t("You owe"), rs(bal.balance.clip(lower=0).sum()), t("{n} suppliers", n=int((bal.balance > 0).sum()))),
        (t("Bought this month"), rs(sum(x["amount"] or 0 for x in month if x.get("kind") == "purchase")), ""),
        (t("Paid this month"), rs(sum(x["amount"] or 0 for x in month if x.get("kind") == "payment")), ""),
    ])
    left, right = st.columns([3, 2], gap="large")
    with left, st.container(border=True, key="card_sup_list"):
        ui.heading(t("Balances"), t("Purchases minus payments. Highest first."))
        if bal.empty:
            ui.empty("🚚", t("No suppliers yet"), t("Add one on the right."))
        else:
            st.dataframe(pd.DataFrame({t("Supplier"): bal.supplier, t("Phone"): bal.phone.fillna(""),
                                       t("Bought"): bal.bought, t("Paid"): bal.paid, t("You owe"): bal.balance,
                                       t("Last"): bal["last"].astype(str).replace("None", "")}),
                         hide_index=True, width="stretch", column_config={
                             c2: st.column_config.NumberColumn(format="Rs %d") for c2 in
                             (t("Bought"), t("Paid"), t("You owe"))})
        if txns:
            with st.expander(t("History")):
                st.dataframe(pd.DataFrame([{t("Date"): x.get("date"), t("Supplier"): x.get("supplier"),
                                            t("Type"): t("📥 Purchase") if x.get("kind") == "purchase" else
                                            t("💵 Payment"), t("Amount"): x.get("amount"),
                                            t("Items"): x.get("items") or x.get("note") or ""}
                                           for x in reversed(txns)]), hide_index=True, width="stretch",
                             column_config={t("Amount"): st.column_config.NumberColumn(format="Rs %d")})
    with right:
        with st.container(border=True, key="card_sup_txn"):
            ui.heading(t("Record a purchase or payment"))
            names = [s["name"] for s in suppliers]
            if not names:
                st.caption(t("Add a supplier first."))
            else:
                with st.form("sup_txn", clear_on_submit=True, border=False):
                    sup = st.selectbox(t("Supplier"), names)
                    kind = st.segmented_control(t("Type"), ["purchase", "payment"], default="payment", required=True,
                                                format_func=lambda k: t("📥 Purchase") if k == "purchase"
                                                else t("💵 Payment"))
                    amount = st.number_input(t("Amount (Rs)"), min_value=0.0, step=100.0, format="%.0f")
                    day = st.date_input(t("Date"), value=c.today)
                    note = st.text_input(t("Items / note"))
                    if st.form_submit_button(t("Save"), type="primary") and amount > 0:
                        storage.insert("supplier_txns", {"supplier": sup, "kind": kind, "amount": amount, "date": day,
                                                         "items": note or None}, c.shop_id)
                        st.toast(t("Saved"), icon="✅")
                        st.rerun()
                st.caption(t("Tip: stock bought on the Inventory page is added here by itself."))
                pick = st.selectbox(t("Message a supplier"), names, index=None, key="sup_msg_pick")
                if pick:
                    s = next(x for x in suppliers if x["name"] == pick)
                    owe = float(bal.loc[bal.supplier == pick, "balance"].sum())
                    msg = st.text_area(t("Message"), (f"السلام علیکم {pick}، " if c.lang == "ur" else
                                                      f"Assalam o Alaikum {pick}, ")
                                       + (t("my balance with you is {amount}.", amount=rs(owe)) if owe > 0 else ""),
                                       key=f"sup_msg_{pick}")
                    wa_button(t("📲 Open WhatsApp"), s.get("phone"), msg, "sup_wa")
        with st.container(border=True, key="card_sup_add"):
            ui.heading(t("Add a supplier"))
            with st.form("sup_add", clear_on_submit=True, border=False):
                name = st.text_input(t("Name"))
                phone = st.text_input(t("Phone"))
                company = st.text_input(t("Company / what they supply"))
                if st.form_submit_button(t("Add supplier")) and name.strip():
                    storage.insert("suppliers", {"name": name.strip(), "phone": phone or None,
                                                 "company": company or None}, c.shop_id)
                    st.rerun()
