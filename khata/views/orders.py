"""Orders for tailors, dry cleaners and other made-to-order work: take, track, deliver, get paid."""
from __future__ import annotations

from datetime import timedelta

import pandas as pd
import streamlit as st

from .. import biz, shop as logic, storage, ui
from ..ledger import normalize_name
from .voice_tx import voice_card
from .common import ctx, customer_names, first_line, load, phone_for, remember_customer, rs, wa_button

TURNAROUND = {"tailor": 7, "dry_cleaner": 3}


def page() -> None:
    c = ctx()
    t = c.t
    ui.hero(c.shop, t("Take orders · know what's due · tell customers when it's ready"))
    orders = load("orders")
    alerts = logic.order_alerts(orders, c.today)
    open_orders = [o for o in orders if o.get("status") in biz.OPEN_STATUSES]
    ui.kpis([
        (t("Open orders"), f"{len(open_orders)}", t("{n} in progress", n=sum(o['status'] == 'in_progress'
                                                                           for o in open_orders))),
        (t("Due by tomorrow"), f"{len(alerts['due'])}", t("{n} late", n=len(alerts["late"]))),
        (t("Ready to collect"), f"{len(alerts['ready'])}", t("tell the customer")),
        (t("Still to collect"), rs(sum(max(logic.order_balance(o), 0) for o in open_orders)),
         t("on open orders, after advances")),
    ])
    if st.session_state.get("new_order"):
        order_done(st.session_state.new_order)
    voice_card("vt_order")
    tab_board, tab_new = st.tabs([t("📋 Orders"), t("➕ New order")])
    with tab_new:
        new_order(orders)
    with tab_board:
        board(orders, alerts)


def new_order(orders: list[dict]) -> None:
    c = ctx()
    t = c.t
    services = [p for p in load("products") if p.get("active", 1) != 0]
    by_id = {p["id"]: p for p in services}
    with st.container(border=True, key="card_ord_new"):
        ui.heading(t("New order"), t("Order #{n}", n=logic.next_order_no(orders)))
        a, b = st.columns(2)
        customer = a.selectbox(t("Customer"), customer_names(), index=None, accept_new_options=True,
                               key="ord_customer", placeholder=t("Pick or type a name"))
        phone = b.text_input(t("Phone"), value=phone_for(customer) or "", key=f"ord_phone_{customer}")
        if services:
            pick = st.multiselect(t("Items / services"), list(by_id), key="ord_items",
                                  format_func=lambda i: f"{by_id[i]['name']} · {rs(by_id[i].get('sale_price'))}")
        else:
            pick = []
            st.info(t("Add your services and rates on the Inventory page to pick them here."), icon="🧵")
        rows = [{"product_id": i, "name": by_id[i]["name"], "qty": 1, "price": float(by_id[i].get("sale_price") or 0)}
                for i in pick]
        if st.toggle(t("Add an item by hand"), key="ord_free"):
            rows.append({"product_id": None, "name": "", "qty": 1, "price": 0.0})
        items = []
        if rows:
            ed = st.data_editor(pd.DataFrame(rows)[["name", "qty", "price"]], hide_index=True, width="stretch",
                                key=f"ord_ed_{'-'.join(map(str, pick))}_{len(rows)}",
                                column_config={"name": st.column_config.TextColumn(t("Item")),
                                               "qty": st.column_config.NumberColumn(t("Qty"), min_value=0, step=1),
                                               "price": st.column_config.NumberColumn(t("Rate"), min_value=0,
                                                                                      format="Rs %d")})
            items = [{**rows[i], "name": r["name"], "qty": float(r["qty"] or 0), "price": float(r["price"] or 0),
                      "cost": 0} for i, r in ed.iterrows() if r["name"]]
        total = logic.sale_totals(items)["total"]
        d1, d2, d3 = st.columns(3)
        received = d1.date_input(t("Received"), value=c.today, key="ord_received")
        due = d2.date_input(t("Ready by"), value=c.today + timedelta(days=TURNAROUND.get(c.kind, 5)), key="ord_due")
        advance = d3.number_input(t("Advance (Rs)"), min_value=0.0, max_value=float(max(total, 0)), step=100.0,
                                  key=f"ord_adv_{total}", format="%.0f")
        notes = st.text_input(t("Notes"), key="ord_notes", placeholder=t("Design, colour, fabric, stains…"))
        measurements = None
        if c.kind == "tailor":
            measurements = measurement_inputs(customer)
        st.markdown(t("**Total {total}** · advance {adv} · balance **{bal}**", total=rs(total), adv=rs(advance),
                      bal=rs(total - advance)))
        if st.button(t("✅ Save order"), type="primary", key="ord_save", disabled=not customer or not items):
            try:
                o = logic.create_order(c.shop_id, customer=customer, phone=phone or None,
                                       kind="stitching" if c.kind == "tailor" else "dry_cleaning" if
                                       c.kind == "dry_cleaner" else "order", items=items, received=received,
                                       due=due, advance=advance, notes=notes or None, measurements=measurements,
                                       existing=orders)
                remember_customer(customer, phone or None)
                if measurements:
                    save_measurements(customer, measurements)
            except Exception as exc:  # noqa: BLE001
                st.error(t("Couldn't save the order: {err}", err=first_line(exc)), icon="🔴")
            else:
                for k in ("ord_items", "ord_notes", "ord_customer", "ord_free"):
                    st.session_state.pop(k, None)
                st.session_state.new_order = o
                st.rerun()


def measurement_inputs(customer: str | None, key: str = "ord") -> dict:
    """Measurement boxes, filled from the customer's saved measurements."""
    c = ctx()
    t = c.t
    saved = {}
    if customer:
        for r in load("customers"):
            if normalize_name(r["name"]) == normalize_name(customer) and r.get("measurements"):
                saved = r["measurements"]
    out = {}
    with st.expander(t("📏 Measurements (inches)") + (f" · {t('saved')}" if saved else ""), expanded=not saved):
        for group, fields in biz.MEASUREMENTS.items():
            st.caption(t(group.title()))
            cols = st.columns(4)
            for i, (k, en, ur) in enumerate(fields):
                label = ur if c.lang == "ur" else en
                v = cols[i % 4].number_input(label, min_value=0.0, max_value=99.0, step=0.25, format="%g",
                                             value=float(saved.get(k) or 0), key=f"{key}_m_{k}_{customer}")
                if v:
                    out[k] = v
    return out


def save_measurements(customer: str, m: dict) -> None:
    c = ctx()
    for r in storage.rows("customers", c.shop_id):
        if normalize_name(r["name"]) == normalize_name(customer):
            storage.update("customers", r["id"], {"measurements": m}, c.shop_id)
            return


def order_done(o: dict) -> None:
    c = ctx()
    t = c.t
    with st.container(border=True, key="card_ord_done"):
        ui.heading(t("Order #{n} saved", n=o["order_no"]), t("Send the customer a receipt with the order number."))
        left, right = st.columns([3, 2], gap="large")
        lang = left.segmented_control(t("Receipt language"), ["ur", "en"], default=c.lang, required=True,
                                      key="ord_rcpt_lang", format_func=lambda k: "اردو" if k == "ur" else "English")
        text = logic.order_receipt(o, c.shop, lang)
        with left:
            ui.whatsapp_preview(o["customer"], text, t("WhatsApp preview"))
        with right:
            wa_button(t("📲 Send receipt on WhatsApp"), o.get("phone"), text, "ord_rcpt")
            if st.button(t("Done"), width="stretch", key="ord_done"):
                st.session_state.pop("new_order", None)
                st.rerun()


def board(orders: list[dict], alerts: dict) -> None:
    c = ctx()
    t = c.t
    with st.container(border=True, key="card_ord_board"):
        f1, f2 = st.columns([3, 2])
        view = f1.segmented_control(t("Show"), ["open", "ready", "delivered", "all"], default="open", required=True,
                                    key="ord_view", format_func=lambda k: {
                                        "open": t("Open"), "ready": t("✅ Ready"), "delivered": t("📦 Delivered"),
                                        "all": t("All")}[k])
        q = f2.text_input(t("Search"), key="ord_search", placeholder=t("Name or order number"))
        late_ids = {o["id"] for o in alerts["late"]}
        shown = [o for o in orders if view == "all" or (view == "open" and o.get("status") in biz.OPEN_STATUSES)
                 or o.get("status") == view]
        if q:
            shown = [o for o in shown if q.lower() in str(o.get("customer", "")).lower() or q in str(o.get("order_no"))]
        shown.sort(key=lambda o: (str(o.get("due") or "9999"), o["order_no"]),
                   reverse=view in ("delivered", "all"))
        if not shown:
            ui.empty("🧵", t("No orders here"), t("New orders appear here until they are delivered."))
            return
        for o in shown[:40]:
            order_card(o, late=o["id"] in late_ids)
        if len(shown) > 40:
            st.caption(t("Showing 40 of {n}. Use search to find others.", n=len(shown)))


def order_card(o: dict, late: bool) -> None:
    c = ctx()
    t = c.t
    status = o.get("status")
    bal = logic.order_balance(o)
    flag = "🔴 " if late else ""
    title = (f"{flag}#{o['order_no']} · {o['customer']} · {t(biz.STATUS_LABELS.get(status, status))} · "
             f"{t('due {d}', d=str(o.get('due'))[:10])}")
    with st.expander(title):
        a, b = st.columns([3, 2], gap="large")
        with a:
            st.markdown("  \n".join(f"• {ui.esc(i['name'])} ×{float(i['qty']):g} = {rs(float(i['qty']) * float(i['price']))}"
                                    for i in o.get("items") or []))
            st.markdown(t("Total {total} · advance {adv} · balance **{bal}**", total=rs(o.get("total")),
                          adv=rs(o.get("advance")), bal=rs(max(bal, 0))))
            if o.get("notes"):
                st.caption("📝 " + o["notes"])
            if o.get("measurements"):
                st.caption("📏 " + logic.measurements_text(o["measurements"], c.lang))
        with b:
            k = f"o{o['id']}"
            if status == "received" and st.button(t("🛠️ Start work"), key=f"{k}_start", width="stretch"):
                storage.update("orders", o["id"], {"status": "in_progress"}, c.shop_id)
                st.rerun()
            if status in ("received", "in_progress") and st.button(t("✅ Mark ready"), key=f"{k}_ready",
                                                                   width="stretch", type="primary"):
                storage.update("orders", o["id"], {"status": "ready"}, c.shop_id)
                st.rerun()
            if status in ("ready", "in_progress", "received"):
                msg = logic.order_ready_message(o, c.shop, c.lang)
                if status == "ready":
                    wa_button(t("📲 Tell customer it's ready"), o.get("phone"), msg, f"{k}_wa")
                paid = st.number_input(t("Paid at delivery (Rs)"), min_value=0.0, value=float(max(bal, 0)),
                                       step=50.0, key=f"{k}_paid", format="%.0f")
                if paid < bal:
                    st.caption(t("{amount} will go into the udhaar khata.", amount=rs(bal - paid)))
                if st.button(t("📦 Delivered"), key=f"{k}_deliver", width="stretch"):
                    left = logic.deliver_order(c.shop_id, o, paid_now=paid, day=c.today)
                    st.toast(t("Order delivered") + (f" · {t('udhaar')} {rs(left)}" if left else ""), icon="📦")
                    st.rerun()
                with st.popover(t("Cancel order"), width="stretch"):
                    st.caption(t("Any advance is not refunded automatically: return it in cash if needed."))
                    if st.button(t("Yes, cancel"), key=f"{k}_cancel"):
                        storage.update("orders", o["id"], {"status": "cancelled"}, c.shop_id)
                        st.rerun()
            elif status == "delivered":
                st.caption(t("Delivered on {d}", d=str(o.get("delivered_on"))[:10]))
