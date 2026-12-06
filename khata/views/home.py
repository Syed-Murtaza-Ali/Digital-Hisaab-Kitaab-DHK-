"""Home: today at a glance and what needs attention, for any kind of shop."""
from __future__ import annotations

from datetime import timedelta

import streamlit as st

from .. import biz, shop as logic, storage, ui
from .common import ctx, ledger_data, link, load, rs

SUBTITLE = {
    "kiryana": "Sales, stock, udhaar and profit: your whole dukaan in one place",
    "tailor": "Orders, measurements, udhaar and profit: your whole shop in one place",
    "dry_cleaner": "Orders, collections, udhaar and profit: your whole shop in one place",
    "other": "Sales, stock, udhaar and profit: your whole shop in one place",
}


def shop_day_extra() -> dict:
    """Today's shop figures for the daily WhatsApp summary (only for pages that are switched on)."""
    c = ctx()
    on, day, out = c.modules, c.today, {}
    try:
        if "sales" in on:
            sales = [s for s in storage.rows("sales", c.shop_id) if str(s.get("date"))[:10] == day.isoformat()]
            out["sales"], out["sales_n"] = sum(s.get("total") or 0 for s in sales), len(sales)
        orders = storage.rows("orders", c.shop_id) if "orders" in on else []
        if "orders" in on:
            a = logic.order_alerts(orders, day)
            out["orders_due"], out["orders_ready"] = len(a["due"]) + len(a["late"]), len(a["ready"])
        book = logic.cash_book(entries=storage.all_entries(c.shop_id),
                               sales=storage.rows("sales", c.shop_id) if "sales" in on else [], orders=orders,
                               expenses=storage.rows("expenses", c.shop_id) if "expenses" in on else [],
                               supplier_txns=[], start=day, end=day)
        out["cash_in"] = float(book["in"].sum())
        if "expenses" in on:
            out["expenses"] = float(book.loc[book.kind == "expense", "out"].sum())
        if "inventory" in on:
            out["low_stock"] = len(logic.low_stock(storage.rows("products", c.shop_id)))
    except Exception:  # noqa: BLE001 - the udhaar summary still works without these
        return {}
    return out


def page() -> None:
    c = ctx()
    t, today, on = c.t, c.today, c.modules
    ui.hero(c.shop, t(SUBTITLE.get(c.kind, SUBTITLE["other"])))
    if not c.configured:
        first_run()

    entries, summary, owing = ledger_data()
    sales = load("sales") if "sales" in on else []
    orders = load("orders") if "orders" in on else []
    expenses = load("expenses") if "expenses" in on else []
    products = load("products") if "inventory" in on else []
    book = logic.cash_book(entries=entries, sales=sales, orders=orders, expenses=expenses, supplier_txns=[],
                           start=today, end=today)
    month = logic.profit_loss(sales=sales, orders=orders, expenses=expenses, start=today - timedelta(days=29),
                              end=today)

    tiles = []
    if "sales" in on:
        todays = [s for s in sales if str(s.get("date"))[:10] == today.isoformat()]
        tiles.append((t("Sales today"), rs(sum(s.get("total") or 0 for s in todays)),
                      t("{n} bills", n=len(todays))))
    if "orders" in on:
        alerts = logic.order_alerts(orders, today)
        open_n = sum(o.get("status") in biz.OPEN_STATUSES for o in orders)
        tiles.append((t("Open orders"), f"{open_n}", t("{n} ready to collect", n=len(alerts["ready"]))))
    tiles.append((t("Money in today"), rs(book["in"].sum()), t("cash, JazzCash, Easypaisa, bank")))
    tiles.append((t("Udhaar outstanding"), rs(owing.outstanding.sum() if len(owing) else 0),
                  t("{n} customers owing", n=len(owing))))
    if any(m in on for m in ("sales", "orders")):
        tiles.append((t("Profit, last 30 days"), rs(month["net"]),
                      t("after expenses") if "expenses" in on else t("before expenses")))
    ui.kpis(tiles[:4])

    left, right = st.columns([5, 4], gap="large")
    with left, st.container(border=True, key="card_home_todo"):
        ui.heading(t("Needs attention"), t("The most useful things to do today"))
        todo = 0
        if "orders" in on:
            alerts = logic.order_alerts(orders, today)
            for o in alerts["late"][:3]:
                st.markdown(f"🔴 **{t('Late')}**: #{o['order_no']} · {ui.esc(o['customer'])} · "
                            f"{t('was due {d}', d=str(o['due'])[:10])}")
                todo += 1
            for o in alerts["due"][:3]:
                st.markdown(f"🟡 **{t('Due soon')}**: #{o['order_no']} · {ui.esc(o['customer'])} · "
                            f"{t('due {d}', d=str(o['due'])[:10])}")
                todo += 1
            if alerts["ready"]:
                st.markdown("✅ " + t("{n} orders are ready: tell the customers to collect them",
                                     n=len(alerts["ready"])))
                todo += 1
            if alerts["late"] or alerts["due"] or alerts["ready"]:
                link("orders", t("Open orders"), "🧵")
        if "inventory" in on:
            low = logic.low_stock(products)
            if low:
                names = ", ".join(f"{p['name']} ({p.get('stock') or 0:g})" for p in low[:4])
                st.markdown("📦 " + t("Running low: {items}", items=names)
                            + (f" +{len(low) - 4}" if len(low) > 4 else ""))
                link("inventory", t("Reorder stock"), "📦")
                todo += 1
        risky = owing[owing.risk == "High"] if len(owing) else owing
        if len(risky):
            top = ", ".join(f"{r.customer} ({rs(r.outstanding)})" for r in risky.head(3).itertuples())
            st.markdown("📒 " + t("Remind these customers: {names}", names=top))
            link("reminders", t("Send reminders"), "💬")
            todo += 1
        if "suppliers" in on:
            bal = logic.supplier_balances(load("suppliers"), load("supplier_txns"))
            due = bal[bal.balance > 0]
            if len(due):
                st.markdown("🚚 " + t("You owe suppliers {amount}", amount=rs(due.balance.sum())))
                todo += 1
        if not todo:
            ui.empty("✅", t("All clear"), t("Nothing urgent today."))

    with right, st.container(border=True, key="card_home_quick"):
        ui.heading(t("Quick actions"))
        if "sales" in on:
            link("sales", t("New bill"), "🧾")
        if "orders" in on:
            link("orders", t("New order"), "🧵")
        link("scan", t("Scan a khata page"), "📷")
        link("add_entry", t("Add udhaar or payment"), "✍️")
        if "expenses" in on:
            link("expenses", t("Add an expense"), "💸")
        link("reminders", t("Daily summary on WhatsApp"), "📲")

    if any(m in on for m in ("sales", "orders")):
        with st.container(border=True, key="card_home_chart"):
            ui.heading(t("Sales, last 14 days"),
                       t("Bills and delivered orders per day") if "orders" in on else t("Total of the bills per day"))
            daily = logic.daily_revenue(sales, orders, today, 14)
            if daily.revenue.sum():
                st.altair_chart(ui.day_bars(daily, c.dark, {"date": t("Date"), "value": t("Sales")}),
                                width="stretch")
            else:
                ui.empty("📈", t("No sales yet"), t("Bills and delivered orders will show here."))


def first_run() -> None:
    """Shown until the owner says what kind of shop this is."""
    c = ctx()
    t = c.t
    with st.container(border=True, key="card_home_setup"):
        ui.heading(t("Welcome! What kind of shop is this?"),
                   t("Digital Hisaab Kitaab sets up the right pages for you. You can change this later in Settings."))
        kind = st.segmented_control(t("Shop type"), list(biz.BUSINESS_TYPES), default=c.kind, required=True,
                                    format_func=lambda k: t(biz.BUSINESS_TYPES[k]), key="setup_kind",
                                    label_visibility="collapsed")
        starter = st.checkbox(t("Add a starter price list I can edit"), value=True, key="setup_starter")
        demo = st.checkbox(t("Fill the shop with a month of demo data (to try the app)"), key="setup_demo")
        if st.button(t("Start"), type="primary", key="setup_go"):
            from .settings import apply_kind
            apply_kind(kind or "kiryana", starter=starter, demo=demo)
            st.rerun()
