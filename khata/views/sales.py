"""Sales: make a bill from the product list, take cash / JazzCash / Easypaisa or put it on udhaar."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import biz, shop as logic, ui
from .voice_tx import voice_card
from .common import ctx, customer_names, first_line, load, phone_for, remember_customer, rs, wa_button

CART = "cart"


def _add(product: dict | None, name: str, qty: float, price: float, cost: float = 0.0) -> None:
    cart = st.session_state.setdefault(CART, [])
    pid = product["id"] if product else None
    for item in cart:  # same product again: raise the quantity
        if pid and item.get("product_id") == pid:
            item["qty"] += qty
            return
    cart.append({"product_id": pid, "name": name, "qty": qty, "price": price, "cost": cost})


def page() -> None:
    c = ctx()
    t = c.t
    ui.hero(c.shop, t("Make a bill · take payment · udhaar goes to the khata by itself"))
    products = [p for p in load("products") if p.get("active", 1) != 0]
    by_id = {p["id"]: p for p in products}

    last = st.session_state.get("last_sale")
    if last:
        bill_done(last)
        return

    voice_card("vt_sale")

    left, right = st.columns([5, 6], gap="large")
    with left, st.container(border=True, key="card_sale_add"):
        ui.heading(t("Add items"))
        if products:
            pid = st.selectbox(
                t("Product"), [p["id"] for p in products], index=None, key="sale_pick",
                placeholder=t("Type to search…"),
                format_func=lambda i: f"{by_id[i]['name']} · {rs(by_id[i].get('sale_price'))}"
                + (f" · {t('stock')} {by_id[i].get('stock') or 0:g}" if by_id[i].get("track_stock") else ""))
            q1, q2 = st.columns([1, 1])
            qty = q1.number_input(t("Quantity"), min_value=0.25, value=1.0, step=1.0, format="%g", key="sale_qty")
            q2.write("")
            q2.write("")
            if q2.button(t("➕ Add"), type="primary", width="stretch", key="sale_add", disabled=pid is None):
                p = by_id[pid]
                _add(p, p["name"], qty, float(p.get("sale_price") or 0), float(p.get("cost_price") or 0))
                st.session_state.pop("sale_pick", None)
                st.rerun()
        else:
            st.info(t("No products yet. Add them on the Inventory page, or add items by hand below."), icon="📦")
        with st.expander(t("Item not in the list")):
            n1, n2 = st.columns([2, 1])
            name = n1.text_input(t("Item"), key="sale_free_name")
            price = n2.number_input(t("Price (Rs)"), min_value=0.0, step=10.0, key="sale_free_price", format="%.0f")
            fq = st.number_input(t("Quantity"), min_value=0.25, value=1.0, step=1.0, format="%g", key="sale_free_qty")
            if st.button(t("➕ Add item"), key="sale_free_add", disabled=not name.strip() or not price):
                _add(None, name.strip(), fq, price)
                st.rerun()

    with right, st.container(border=True, key="card_sale_cart"):
        ui.heading(t("Bill"))
        cart = st.session_state.get(CART, [])
        if not cart:
            ui.empty("🧾", t("The bill is empty"), t("Add items on the left."))
        else:
            df = pd.DataFrame(cart)[["name", "qty", "price"]]
            edited = st.data_editor(
                df, num_rows="dynamic", hide_index=True, width="stretch", key="sale_editor",
                column_config={"name": st.column_config.TextColumn(t("Item"), required=True),
                               "qty": st.column_config.NumberColumn(t("Qty"), min_value=0, step=1),
                               "price": st.column_config.NumberColumn(t("Price"), min_value=0, format="Rs %d")})
            items = []
            for i, row in edited.iterrows():
                base = cart[i] if i < len(cart) else {}
                if row.get("name") and pd.notna(row.get("qty")) and row["qty"] > 0:
                    items.append({**base, "name": row["name"], "qty": float(row["qty"]),
                                  "price": float(row["price"] or 0)})
            short = [i for i in items if i.get("product_id") and by_id.get(i["product_id"], {}).get("track_stock")
                     and i["qty"] > float(by_id[i["product_id"]].get("stock") or 0)]
            for i in short:
                st.warning(t("Only {n} {item} in stock. The bill can still be saved.",
                             n=f"{by_id[i['product_id']].get('stock') or 0:g}", item=i["name"]), icon="📦")
            d1, d2 = st.columns(2)
            discount = d1.number_input(t("Discount (Rs)"), min_value=0.0, step=10.0, key="sale_discount", format="%.0f")
            tot = logic.sale_totals(items, discount)
            d2.metric(t("Total"), rs(tot["total"]))
            method = st.segmented_control(t("Payment"), biz.PAY_METHODS, default="cash", required=True,
                                          key="sale_method", format_func=lambda m: t(biz.PAY_LABELS[m]))
            known = customer_names()
            customer = st.selectbox(t("Customer (needed for udhaar)"), known, index=None, accept_new_options=True,
                                    key="sale_customer", placeholder=t("Walk-in customer"))
            phone = st.text_input(t("Phone (optional)"), value=phone_for(customer) or "", key=f"sale_phone_{customer}")
            paid = tot["total"]
            if method != "udhaar":
                paid = st.number_input(t("Amount paid now (Rs)"), min_value=0.0, max_value=float(tot["total"]),
                                       value=float(tot["total"]), step=10.0, key=f"sale_paid_{tot['total']}", format="%.0f")
            else:
                paid = 0.0
            owed = round(tot["total"] - paid, 2)
            if owed > 0:
                st.info(t("{amount} goes into {name}'s udhaar.", amount=rs(owed), name=customer or "…"), icon="📒")
            s1, s2 = st.columns([3, 1])
            if s1.button(t("✅ Save bill"), type="primary", width="stretch", key="sale_save",
                         disabled=not items or (owed > 0 and not customer)):
                try:
                    sale = logic.record_sale(c.shop_id, items, day=c.today, customer=customer, phone=phone or None,
                                             discount=discount, paid=paid, method=method)
                    remember_customer(customer, phone or None)
                except Exception as exc:  # noqa: BLE001
                    st.error(t("Couldn't save the bill: {err}", err=first_line(exc)), icon="🔴")
                else:
                    st.session_state.pop(CART, None)
                    st.session_state.last_sale = sale
                    st.rerun()
            if s2.button(t("Clear"), width="stretch", key="sale_clear"):
                st.session_state.pop(CART, None)
                st.rerun()
            if owed > 0 and not customer:
                st.caption(t("Choose or type the customer's name to put part of the bill on udhaar."))

    recent_bills()


def bill_done(sale: dict) -> None:
    c = ctx()
    t = c.t
    with st.container(border=True, key="card_sale_done"):
        ui.heading(t("Bill #{n} saved", n=sale["id"]), t("Total {total} · paid {paid}", total=rs(sale["total"]),
                                                          paid=rs(sale["paid"])))
        if sale.get("on_credit"):
            st.success(t("{amount} added to {name}'s udhaar.", amount=rs(sale["on_credit"]), name=sale["customer"]),
                       icon="📒")
        left, right = st.columns([3, 2], gap="large")
        lang = left.segmented_control(t("Receipt language"), ["ur", "en"], default=c.lang, required=True,
                                      key="sale_rcpt_lang", format_func=lambda k: "اردو" if k == "ur" else "English")
        text = logic.sale_receipt(sale, c.shop, lang)
        with left:
            ui.whatsapp_preview(sale.get("customer") or t("Customer"), text, t("WhatsApp preview"))
        with right:
            phone = st.text_input(t("Customer's WhatsApp number"), value=sale.get("phone") or "", key="sale_rcpt_phone")
            wa_button(t("📲 Send receipt on WhatsApp"), phone, text, "sale_rcpt")
            st.write("")
            if st.button(t("🧾 New bill"), type="secondary", width="stretch", key="sale_next"):
                st.session_state.pop("last_sale", None)
                st.rerun()


def recent_bills() -> None:
    c = ctx()
    t = c.t
    sales = load("sales")
    with st.container(border=True, key="card_sale_list"):
        todays = [s for s in sales if str(s.get("date"))[:10] == c.today.isoformat()]
        ui.heading(t("Today's bills"), t("{n} bills · {total}", n=len(todays),
                                         total=rs(sum(s.get("total") or 0 for s in todays))))
        recent = sorted(sales, key=lambda s: (str(s.get("date")), s["id"]), reverse=True)[:50]
        if not recent:
            st.caption(t("No bills yet."))
            return
        df = pd.DataFrame([{t("Bill"): f"#{s['id']}", t("Date"): str(s.get("date"))[:10],
                            t("Customer"): s.get("customer") or t("Walk-in"),
                            t("Items"): logic.items_text(s.get("items") or []),
                            t("Total"): s.get("total"), t("Paid"): s.get("paid"),
                            t("Payment"): t(biz.PAY_LABELS.get(s.get("method"), s.get("method") or ""))}
                           for s in recent])
        st.dataframe(df, hide_index=True, width="stretch", column_config={
            t("Total"): st.column_config.NumberColumn(format="Rs %d"),
            t("Paid"): st.column_config.NumberColumn(format="Rs %d")})
        with st.expander(t("Cancel a bill")):
            sid = st.selectbox(t("Bill"), [s["id"] for s in recent], index=None, key="sale_cancel_pick",
                               format_func=lambda i: next(f"#{s['id']} · {str(s['date'])[:10]} · {rs(s['total'])}"
                                                          for s in recent if s["id"] == i))
            st.caption(t("Items go back into stock. Any udhaar from the bill is cancelled in the credit book."))
            if st.button(t("Cancel this bill"), key="sale_cancel", disabled=sid is None):
                logic.cancel_sale(c.shop_id, next(s for s in recent if s["id"] == sid), day=c.today)
                st.toast(t("Bill cancelled"), icon="↩️")
                st.rerun()
