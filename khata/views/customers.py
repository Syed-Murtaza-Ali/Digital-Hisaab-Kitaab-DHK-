"""Customers: everyone who buys, with udhaar, spending, orders, phone and measurements in one place."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import biz, shop as logic, storage, ui
from ..ledger import normalize_name
from .common import ctx, ledger_data, link, load, risk_word, rs, wa_button


def page() -> None:
    c = ctx()
    t = c.t
    ui.hero(c.shop, t("Every customer: what they owe, what they buy, how to reach them"))
    entries, _, _ = ledger_data()
    customers = load("customers")
    sales = load("sales")
    orders = load("orders")
    directory = logic.customer_directory(customers=customers, entries=entries, sales=sales, orders=orders,
                                         today=c.today)
    month_ago = c.today.toordinal() - 30
    active = int(sum(1 for d in directory["last"] if d is not None and pd.notna(d) and d.toordinal() >= month_ago))
    ui.kpis([
        (t("Customers"), f"{len(directory)}", t("{n} came in the last 30 days", n=active)),
        (t("Owe you"), rs(directory.outstanding.sum()), t("{n} customers", n=int((directory.outstanding > 0).sum()))),
        (t("Best customer"), directory.sort_values("spent", ascending=False).customer.iat[0] if len(directory)
         and directory.spent.max() > 0 else "—", t("by total spent")),
        (t("With phone number"), f"{int(directory.phone.notna().sum())}", t("can get WhatsApp messages")),
    ])

    left, right = st.columns([6, 5], gap="large")
    with left, st.container(border=True, key="card_cust_list"):
        ui.heading(t("Customer list"), t("Biggest udhaar first, then biggest spenders."))
        q = st.text_input(t("Search"), key="cust_search", placeholder=t("Name or phone"))
        shown = directory
        if q:
            shown = directory[directory.customer.str.contains(q, case=False, na=False)
                              | directory.phone.astype(str).str.contains(q, na=False)]
        table = pd.DataFrame({
            t("Customer"): shown.customer, t("Phone"): shown.phone.fillna(""),
            t("Udhaar"): shown.outstanding, t("Risk"): shown.risk.map(lambda r: risk_word(r) if isinstance(r, str)
                                                                      else ""),
            t("Spent"): shown.spent, t("Last visit"): shown["last"].map(lambda d: str(d) if d is not None
                                                                         and pd.notna(d) else ""),
        })
        event = st.dataframe(table, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row",
                             key="cust_table", column_config={
                                 t("Udhaar"): st.column_config.NumberColumn(format="Rs %d"),
                                 t("Spent"): st.column_config.NumberColumn(format="Rs %d")})
        st.caption(t("Tap a row to open the customer."))
        picked = None
        if event and event.selection.rows:
            picked = shown.iloc[event.selection.rows[0]]
        with st.expander(t("➕ Add a customer")):
            add_customer()
        st.download_button(t("⬇️ Download (CSV)"), shown.to_csv(index=False).encode("utf-8-sig"),
                           "hisaab_kitaab_customers.csv", "text/csv")

    with right:
        if picked is None:
            with st.container(border=True, key="card_cust_none"):
                ui.empty("👥", t("Choose a customer"), t("Their udhaar, bills, orders and measurements show here."))
        else:
            profile(picked, entries, sales, orders, customers)


def add_customer() -> None:
    c = ctx()
    t = c.t
    with st.form("cust_add", clear_on_submit=True, border=False):
        name = st.text_input(t("Name"))
        phone = st.text_input(t("Phone"))
        address = st.text_input(t("Address (optional)"))
        notes = st.text_input(t("Notes (optional)"))
        if st.form_submit_button(t("Add customer"), type="primary") and name.strip():
            if any(normalize_name(r["name"]) == normalize_name(name) for r in storage.rows("customers", c.shop_id)):
                st.warning(t("{name} is already in the list.", name=name), icon="👥")
            else:
                storage.insert("customers", {"name": name.strip(), "phone": phone or None, "address": address or None,
                                             "notes": notes or None}, c.shop_id)
                st.toast(t("Customer added"), icon="👥")
                st.rerun()


def profile(p: pd.Series, entries: list[dict], sales: list[dict], orders: list[dict], customers: list[dict]) -> None:
    c = ctx()
    t = c.t
    key = normalize_name(p.customer)
    rec = next((r for r in customers if normalize_name(r["name"]) == key), None)
    with st.container(border=True, key="card_cust_profile"):
        ui.heading(f"👤 {p.customer}", p.phone or t("No phone number"))
        ui.kpis([(t("Udhaar"), rs(p.outstanding), risk_word(p.risk) if isinstance(p.risk, str) else ""),
                 (t("Spent"), rs(p.spent), t("{n} bills · {m} orders", n=int(p.bills), m=int(p.orders)))])
        mine_e = [e for e in entries if normalize_name(e["customer_name"]) == key]
        mine_s = [s for s in sales if normalize_name(s.get("customer") or "") == key]
        mine_o = [o for o in orders if normalize_name(o.get("customer") or "") == key]
        tabs = st.tabs([t("📒 Udhaar"), t("🧾 Bills"), t("🧵 Orders"), t("✏️ Details")])
        with tabs[0]:
            if mine_e:
                st.dataframe(pd.DataFrame([{t("Date"): e.get("date"), t("Type"): t("🧾 Udhaar") if e["entry_type"] ==
                                            "credit" else t("💵 Payment"), t("Amount"): e["amount"],
                                            t("Items"): e.get("items") or ""} for e in reversed(mine_e)]),
                             hide_index=True, width="stretch",
                             column_config={t("Amount"): st.column_config.NumberColumn(format="Rs %d")})
                if p.outstanding > 0:
                    link("reminders", t("Send a polite reminder"), "💬")
            else:
                st.caption(t("No udhaar entries."))
        with tabs[1]:
            if mine_s:
                st.dataframe(pd.DataFrame([{t("Bill"): f"#{s['id']}", t("Date"): s.get("date"),
                                            t("Items"): logic.items_text(s.get("items") or []), t("Total"): s.get("total")}
                                           for s in reversed(mine_s)]), hide_index=True, width="stretch",
                             column_config={t("Total"): st.column_config.NumberColumn(format="Rs %d")})
            else:
                st.caption(t("No bills."))
        with tabs[2]:
            if mine_o:
                st.dataframe(pd.DataFrame([{t("Order"): f"#{o['order_no']}", t("Received"): o.get("received"),
                                            t("Status"): t(biz.STATUS_LABELS.get(o.get("status"), "")),
                                            t("Total"): o.get("total")} for o in reversed(mine_o)]),
                             hide_index=True, width="stretch",
                             column_config={t("Total"): st.column_config.NumberColumn(format="Rs %d")})
            else:
                st.caption(t("No orders."))
            if rec and rec.get("measurements"):
                st.caption("📏 " + logic.measurements_text(rec["measurements"], c.lang))
        with tabs[3]:
            details(p, rec)


def details(p: pd.Series, rec: dict | None) -> None:
    c = ctx()
    t = c.t
    k = normalize_name(p.customer)
    phone = st.text_input(t("Phone"), value=(rec or {}).get("phone") or p.phone or "", key=f"cust_phone_{k}")
    notes = st.text_input(t("Notes"), value=(rec or {}).get("notes") or "", key=f"cust_notes_{k}")
    m = None
    if c.kind == "tailor":
        from .orders import measurement_inputs
        m = measurement_inputs(p.customer, key="cust")
    if st.button(t("💾 Save"), type="primary", key=f"cust_save_{k}"):
        data = {"phone": phone or None, "notes": notes or None}
        if m is not None:
            data["measurements"] = m or None
        if rec:
            storage.update("customers", rec["id"], data, c.shop_id)
        else:
            storage.insert("customers", {"name": p.customer, **data}, c.shop_id)
        st.toast(t("Saved"), icon="✅")
        st.rerun()
    msg = st.text_area(t("WhatsApp message"), t("Assalam o Alaikum {name}! ", name=p.customer), key=f"cust_msg_{k}")
    wa_button(t("📲 Open WhatsApp"), phone, msg, f"cust_wa_{k}")
    with st.expander(t("Rename or merge")):
        st.caption(t("Use this when the same person is written two ways (e.g. 'Aslam' and 'Aslam bhai'). Type the "
                     "other name to merge them; all udhaar, bills and orders move to it."))
        new = st.text_input(t("New name"), key=f"cust_rename_{k}")
        if st.button(t("Rename everywhere"), key=f"cust_rename_go_{k}", disabled=not new.strip()):
            n = storage.rename_customer(p.customer, new.strip(), c.shop_id)
            st.toast(t("Updated {n} records", n=n), icon="✏️")
            st.rerun()
