"""Reports: profit and loss, the cash book (galla), best sellers, and udhaar given vs collected."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import biz, shop as logic, ui
from .common import PERIODS, ctx, ledger_data, load, period_bounds, rs


def page() -> None:
    c = ctx()
    t = c.t
    ui.hero(c.shop, t("Is the shop making money? Where does it come from and go?"))
    choice = st.segmented_control(t("Period"), list(PERIODS), default="30d", required=True, key="rep_period",
                                  format_func=lambda k: t(PERIODS[k]))
    start, end = period_bounds(choice or "30d", c.today)
    st.caption(t("{a} to {b}", a=f"{start:%d %b %Y}", b=f"{end:%d %b %Y}"))

    entries, _, _ = ledger_data()
    sales, orders, expenses = load("sales"), load("orders"), load("expenses")
    txns = load("supplier_txns")
    pl = logic.profit_loss(sales=sales, orders=orders, expenses=expenses, start=start, end=end)
    book = logic.cash_book(entries=entries, sales=sales, orders=orders, expenses=expenses, supplier_txns=txns,
                           start=start, end=end)
    in_period = [e for e in entries if e.get("date") and start.isoformat() <= str(e["date"])[:10] <= end.isoformat()]
    given = sum(e["amount"] for e in in_period if e["entry_type"] == "credit")
    collected = sum(e["amount"] for e in in_period if e["entry_type"] == "payment")

    ui.kpis([
        (t("Sales"), rs(pl["revenue"]), t("{n} bills · {m} orders delivered", n=pl["bills"], m=pl["orders_n"])),
        (t("Gross profit"), rs(pl["gross"]), t("{p} margin", p=f"{pl['margin']:.0%}") if pl["margin"] is not None
         else "—"),
        (t("Net profit"), rs(pl["net"]), t("after {x} expenses", x=rs(pl["expenses"]))),
        (t("Cash in hand change"), rs(book["in"].sum() - book["out"].sum()),
         t("in {a} · out {b}", a=rs(book["in"].sum()), b=rs(book["out"].sum()))),
    ])

    left, right = st.columns(2, gap="large")
    with left, st.container(border=True, key="card_rep_pl"):
        ui.heading(t("Profit and loss"), t("Sales count on the bill date; orders when delivered."))
        rows = [(t("Sales (bills)"), pl["sales"]), (t("Orders delivered"), pl["orders"]),
                (t("= Total sales"), pl["revenue"]), (t("− Cost of goods sold"), -pl["cogs"]),
                (t("= Gross profit"), pl["gross"])]
        rows += [(f"− {t(k)}", -v) for k, v in pl["by_category"].items()]
        rows += [(t("= Net profit"), pl["net"]), (t("Taken home by owner (not an expense)"), pl["drawings"])]
        st.dataframe(pd.DataFrame(rows, columns=[t("Line"), t("Amount")]), hide_index=True, width="stretch",
                     column_config={t("Amount"): st.column_config.NumberColumn(format="Rs %d")})
        if pl["sales"] and not pl["cogs"]:
            st.caption(t("Cost prices are missing, so gross profit looks too high. Add them on the Inventory page."))
        if pl["avg_bill"]:
            st.caption(t("Average bill: {x}", x=rs(pl["avg_bill"])))

    with right, st.container(border=True, key="card_rep_cash"):
        ui.heading(t("Cash book (galla)"), t("Every rupee in and out in this period."))
        if book.empty:
            st.caption(t("No money in or out in this period."))
        else:
            kinds = {"sale": t("🧾 Sale"), "udhaar_payment": t("📒 Udhaar received"), "advance": t("🧵 Advance"),
                     "order_payment": t("🧵 Order payment"), "expense": t("💸 Expense"),
                     "supplier_payment": t("🚚 Paid to supplier")}
            by = book.assign(kind=book.kind.map(kinds)).groupby("kind", as_index=False)[["in", "out"]].sum()
            st.dataframe(by.rename(columns={"kind": t("Type"), "in": t("In"), "out": t("Out")}), hide_index=True,
                         width="stretch", column_config={t("In"): st.column_config.NumberColumn(format="Rs %d"),
                                                         t("Out"): st.column_config.NumberColumn(format="Rs %d")})
            methods = book.groupby("method")["in"].sum()
            methods = methods[methods > 0]
            if len(methods):
                st.caption(t("Money in by method: {x}", x=" · ".join(
                    f"{t(biz.PAY_LABELS.get(m, m))} {rs(v)}" for m, v in methods.items())))
            with st.expander(t("Every entry")):
                st.dataframe(book.assign(kind=book.kind.map(kinds), date=book.date.astype(str)).rename(columns={
                    "date": t("Date"), "kind": t("Type"), "detail": t("Detail"), "method": t("Method"),
                    "in": t("In"), "out": t("Out")}), hide_index=True, width="stretch")
                st.download_button(t("⬇️ Download (CSV)"), book.to_csv(index=False).encode("utf-8-sig"),
                                   f"hisaab_kitaab_cashbook_{start}_{end}.csv", "text/csv")

    a, b = st.columns(2, gap="large")
    with a, st.container(border=True, key="card_rep_top"):
        ui.heading(t("Best sellers"), t("By sales in this period"))
        top = logic.top_products(sales, start, end, 8)
        if not top.empty:
            st.altair_chart(ui.rank_bars(top, "product", "revenue", c.dark, {"cat": t("Product"), "value": t("Sales")}),
                            width="stretch")
            st.caption(t("Most profit: {x}", x=", ".join(top.sort_values("profit", ascending=False)["product"].head(3))))
        else:
            by_service: dict[str, float] = {}
            for o in orders:
                if o.get("status") == "delivered" and start.isoformat() <= str(o.get("delivered_on"))[:10] <= \
                        end.isoformat():
                    for i in o.get("items") or []:
                        by_service[i["name"]] = by_service.get(i["name"], 0) + float(i["qty"]) * float(i["price"])
            if by_service:
                df = pd.DataFrame({"item": list(by_service), "revenue": list(by_service.values())}).nlargest(8, "revenue")
                st.altair_chart(ui.rank_bars(df, "item", "revenue", c.dark, {"cat": t("Item"), "value": t("Sales")}),
                                width="stretch")
            else:
                ui.empty("📈", t("No sales in this period"), "")
    with b, st.container(border=True, key="card_rep_udhaar"):
        ui.heading(t("Udhaar in this period"), t("Given on credit vs. collected back"))
        ui.kpis([(t("Given"), rs(given), ""), (t("Collected"), rs(collected),
                                               t("{p} of given", p=f"{collected / given:.0%}") if given else "")])
        if given > collected:
            st.caption(t("More udhaar went out than came back. Send reminders to the oldest balances."))
        if expenses:
            ex = [x for x in expenses if start.isoformat() <= str(x.get("date"))[:10] <= end.isoformat()
                  and x.get("category") != logic.OWNER_DRAWINGS]
            if ex:
                df = pd.DataFrame(ex).groupby("category", as_index=False)["amount"].sum()
                df["category"] = df.category.map(t)
                ui.heading(t("Expenses"))
                st.altair_chart(ui.rank_bars(df, "category", "amount", c.dark, {"cat": t("Category"),
                                                                                 "value": t("Amount")}),
                                width="stretch")

    if any(m in c.modules for m in ("sales", "orders")):
        with st.container(border=True, key="card_rep_daily"):
            days = max((end - start).days + 1, 7)
            ui.heading(t("Sales per day"))
            st.altair_chart(ui.day_bars(logic.daily_revenue(sales, orders, end, min(days, 92)), c.dark,
                                        {"date": t("Date"), "value": t("Sales")}), width="stretch")
