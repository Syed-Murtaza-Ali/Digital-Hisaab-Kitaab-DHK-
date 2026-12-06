"""Distributor dashboard: sales, stock, udhaar and profit of the shops a distributor supplies.

Only totals and product names are shown. Customer names, phone numbers and individual bills
stay with each shop.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import config, insights, shop as logic, storage, ui
from .common import BUCKETS, ctx, first_line, rs

TABLES = ("sales", "orders", "expenses", "products", "supplier_txns")


def load_network(ids: list[str] | None) -> dict[str, dict]:
    """Every shop's records, grouped by shop. ids=None: every shop in the database (laptop demo)."""
    data: dict[str, dict] = {}

    def slot(sid):
        return data.setdefault(sid, {"entries": [], **{t: [] for t in TABLES}})

    for sid in ids or []:
        slot(sid)
    for e in storage.entries_for_shops(ids):
        slot(e["shop_id"])["entries"].append(e)
    for table in TABLES:
        for r in storage.rows_for_shops(table, ids):
            slot(r["shop_id"])[table].append(r)
    return data


def reason_text(code: str, value: float) -> str:
    t = ctx().t
    if code == "udhaar_old":
        return t("{p} of udhaar is over 60 days old", p=f"{value:.0%}")
    if code == "sales_down":
        return t("sales down {p} on the month before", p=f"{value:.0%}")
    if code == "loss":
        return t("loss of {x} in the last 30 days", x=rs(value))
    return code


def distributor_view() -> None:
    c = ctx()
    t, today = c.t, c.today
    names = {**insights.DEMO_SHOPS, **{sid: v["name"] for sid, v in config.shops().items()}}
    if c.local:
        names["local"] = st.session_state.get("shop", "Madina Store")
        ids = None  # every shop in this database
        ui.hero(t("Distributor view (demo)"), t("Sales, stock, udhaar and profit of the shops you supply"))
    else:
        ids = config.distributors()[c.shop_id]["shops"]
        ui.hero(c.shop, t("Sales, stock, udhaar and profit of the shops you supply"))

    if c.local:
        demo_controls()

    try:
        data = load_network(ids)
    except Exception as exc:  # noqa: BLE001
        st.error(t("Couldn't load the shops' data: {err}", err=first_line(exc)), icon="🔴")
        return
    data = {sid: d for sid, d in data.items() if ids is not None or any(d.values())}
    net = logic.network_overview(data, today, names)
    if net.empty or not any(any(d.values()) for d in data.values()):
        with st.container(border=True, key="card_d0"):
            ui.empty("🚚", t("No shop data yet"),
                     t("When your shops start using Digital Hisaab Kitaab, their sales, stock, udhaar and profit appear here.")
                     if not c.local else t("Load the demo network to see how this view works."))
        return

    selling = net[net.uses_sales]
    sales, prev = selling.sales_30d.sum(), selling.sales_prev_30d.sum()
    out_total = net.outstanding.sum()
    overdue = (net.outstanding * net.overdue_share).sum()
    ui.kpis([
        (t("Shops"), f"{len(net)}", t("{n} need a visit", n=int((net.health == 'High').sum()))),
        (t("Sales, last 30 days"), rs(sales),
         t("{p} on the month before", p=f"{(sales - prev) / prev:+.0%}") if prev else t("all shops together")),
        (t("Profit, last 30 days"), rs(selling.net_30d.sum()),
         t("{p} margin", p=f"{selling.gross_30d.sum() / sales:.0%}") if sales else "—"),
        (t("Udhaar in the market"), rs(out_total),
         t("{p} older than 60 days", p=f"{overdue / out_total:.0%}") if out_total else "—"),
    ])

    visit_card(net)

    left, right = st.columns(2, gap="large")
    with left, st.container(border=True, key="card_d_sales"):
        ui.heading(t("Sales by shop"), t("Bills and delivered orders, last 30 days"))
        if len(selling) and sales:
            st.altair_chart(ui.rank_bars(selling[["shop", "sales_30d"]], "shop", "sales_30d", c.dark,
                                         {"cat": t("Shop"), "value": t("Sales")}), width="stretch")
        else:
            st.caption(t("These shops only use the udhaar khata so far."))
    with right, st.container(border=True, key="card_d_udhaar"):
        ui.heading(t("Outstanding udhaar by shop"),
                   t("Split by how old it is. Shops with the most old udhaar are at the top."))
        credit = insights.network_table([e for d in data.values() for e in d["entries"]], today, names)
        if len(credit):
            st.altair_chart(ui.network_chart(credit, BUCKETS, c.dark, {"shop": t("Shop"), "age": t("Age"),
                                                                       "outstanding": t("Outstanding")}),
                            width="stretch")
        else:
            st.caption(t("No udhaar recorded."))

    shops_table(net)
    reorder_card(net)
    shop_detail(net, data)


def demo_controls() -> None:
    c = ctx()
    t = c.t
    loaded = bool(storage.rows_for_shops("sales", list(logic.DEMO_NETWORK)))
    c1, c2, _ = st.columns([2, 2, 4])
    if c1.button(t("Load demo network (5 shops)"), type="secondary" if loaded else "primary", width="stretch"):
        with st.spinner(t("Filling the shops…")):
            logic.load_demo_network(c.today)
        st.rerun()
    if loaded and c2.button(t("Remove demo shops"), width="stretch"):
        for sid in logic.DEMO_NETWORK:
            storage.clear_shop(sid)
        st.rerun()


def visit_card(net: pd.DataFrame) -> None:
    t = ctx().t
    with st.container(border=True, key="card_d_visit"):
        ui.heading(t("Who to visit first"), t("Shops whose sales, profit or udhaar need attention"))
        worry = net[net.health != "Low"]
        if worry.empty:
            ui.empty("✅", t("All shops look healthy"), t("Sales are steady and udhaar is being paid back."))
            return
        for r in worry.itertuples():
            icon = "🔴" if r.health == "High" else "🟡"
            why = " · ".join(reason_text(k, v) for k, v in r.reasons)
            st.markdown(f"{icon} **{ui.esc(r.shop)}**: {ui.esc(why)}")
        healthy = net[net.health == "Low"]
        if len(healthy):
            st.caption(t("Healthy: {shops}", shops=", ".join(healthy.shop)))


def shops_table(net: pd.DataFrame) -> None:
    t = ctx().t
    with st.container(border=True, key="card_d2"):
        ui.heading(t("Shops"), t("Only totals are shown: customer names stay with each shop."))
        sold = net.uses_sales
        show = pd.DataFrame({
            t("Shop"): net.shop,
            t("Health"): net.health.map({"High": t("🔴 Visit soon"), "Medium": t("🟡 Watch"), "Low": t("🟢 Healthy")}),
            t("Sales (30 days)"): net.sales_30d.where(sold),
            t("Change"): (net.sales_change * 100).where(sold),
            t("Profit (30 days)"): net.net_30d.where(sold),
            t("Margin"): (net.margin * 100).where(sold),
            t("Stock value"): net.stock_value,
            t("Items running low"): net.low_stock_n,
            t("Outstanding"): net.outstanding,
            t("Older than 60 days"): net.overdue_share * 100,
            t("Owes suppliers"): net.owes_suppliers,
            t("Last entry"): net.last_activity.astype(str).replace("None", ""),
        })
        money = st.column_config.NumberColumn(format="Rs %d")
        pct = st.column_config.NumberColumn(format="%.0f%%")
        st.dataframe(show, hide_index=True, width="stretch", column_config={
            t("Sales (30 days)"): money, t("Profit (30 days)"): money, t("Stock value"): money,
            t("Outstanding"): money, t("Owes suppliers"): money, t("Change"): st.column_config.NumberColumn(
                format="%+.0f%%"), t("Margin"): pct, t("Older than 60 days"): pct})
        st.caption(t("Change compares the last 30 days with the 30 days before. Stock value is at cost price."))
        csv = net.assign(reasons=net.reasons.map(lambda rr: "; ".join(f"{k} {v:.2f}" for k, v in rr)),
                         low_items=net.low_items.map(", ".join))
        st.download_button(t("⬇️ Download (CSV)"), csv.to_csv(index=False).encode("utf-8-sig"),
                           "hisaab_kitaab_shops.csv", "text/csv")


def reorder_card(net: pd.DataFrame) -> None:
    t = ctx().t
    low = net[net.low_stock_n > 0]
    with st.container(border=True, key="card_d_reorder"):
        ui.heading(t("Stock running low"), t("Items each shop needs soon: a ready order for your sales rep."))
        if low.empty:
            st.caption(t("No shop is running low on stock."))
            return
        st.dataframe(pd.DataFrame({t("Shop"): low.shop, t("Items running low"): low.low_stock_n,
                                   t("Items"): low.low_items.map(", ".join)}),
                     hide_index=True, width="stretch")


def shop_detail(net: pd.DataFrame, data: dict[str, dict]) -> None:
    c = ctx()
    t = c.t
    with st.container(border=True, key="card_d_detail"):
        ui.heading(t("One shop in detail"))
        sid = st.selectbox(t("Shop"), list(net.shop_id), key="dist_detail",
                           format_func=lambda s: net.loc[net.shop_id == s, "shop"].iat[0])
        r = net[net.shop_id == sid].iloc[0]
        d = data[sid]
        ui.kpis([
            (t("Sales, last 30 days"), rs(r.sales_30d) if r.uses_sales else "—",
             t("{p} on the month before", p=f"{r.sales_change:+.0%}") if r.uses_sales and pd.notna(r.sales_change)
             else ""),
            (t("Profit, last 30 days"), rs(r.net_30d) if r.uses_sales else "—",
             t("{p} margin", p=f"{r.margin:.0%}") if r.uses_sales and pd.notna(r.margin) else ""),
            (t("Stock value"), rs(r.stock_value), t("{n} items running low", n=int(r.low_stock_n))),
            (t("Udhaar outstanding"), rs(r.outstanding),
             t("{p} older than 60 days", p=f"{r.overdue_share:.0%}")),
        ])
        if r.uses_sales:
            daily = logic.daily_revenue(d["sales"], d["orders"], c.today, 30)
            st.altair_chart(ui.day_bars(daily, c.dark, {"date": t("Date"), "value": t("Sales")}), width="stretch")
        if r.reasons:
            st.info(" · ".join(reason_text(k, v) for k, v in r.reasons), icon="🚚")
