"""Shop logic on top of the udhaar khata: sales, stock, orders, cash book, profit, messages.

Rules that tie the records together:
- A sale lowers the stock of the products sold. Any unpaid part goes into the credit book.
- An order (tailor, dry cleaner) can take an advance. At delivery the customer pays the rest;
  whatever they still owe goes into the credit book.
- Buying stock from a supplier raises stock and what the shop owes that supplier.
"""
from __future__ import annotations

import difflib
import random
from datetime import date, timedelta

import pandas as pd

from . import biz, storage
from .ledger import customer_summary, normalize_name

S = storage


def _d(v) -> date | None:
    try:
        return date.fromisoformat(str(v)[:10])
    except (TypeError, ValueError):
        return None


def _num(v) -> float:
    try:
        f = float(v)
        return 0.0 if f != f else f
    except (TypeError, ValueError):
        return 0.0


def rs(v: float) -> str:
    return f"Rs {v:,.0f}"


# ================================================================ sales and stock
def sale_totals(items: list[dict], discount: float = 0) -> dict:
    subtotal = sum(_num(i.get("qty")) * _num(i.get("price")) for i in items)
    cost = sum(_num(i.get("qty")) * _num(i.get("cost")) for i in items)
    discount = min(max(_num(discount), 0), subtotal)
    return {"subtotal": round(subtotal, 2), "discount": round(discount, 2),
            "total": round(subtotal - discount, 2), "cost": round(cost, 2)}


def items_text(items: list[dict], limit: int = 4) -> str:
    parts = [f"{i.get('name')} ×{_num(i.get('qty')):g}" for i in items[:limit]]
    return ", ".join(parts) + (f" +{len(items) - limit}" if len(items) > limit else "")


def record_sale(shop_id: str, items: list[dict], *, day: date, customer: str | None = None,
                phone: str | None = None, discount: float = 0, paid: float | None = None,
                method: str = "cash", note: str | None = None) -> dict:
    """Save a bill. items: [{product_id, name, qty, price, cost}]. Returns the sale with its id
    and how much went on udhaar."""
    items = [i for i in items if _num(i.get("qty")) > 0 and i.get("name")]
    if not items:
        raise ValueError("A bill needs at least one item.")
    tot = sale_totals(items, discount)
    paid = tot["total"] if paid is None else min(max(_num(paid), 0), tot["total"])
    if method == "udhaar":
        paid = 0.0
    on_credit = round(tot["total"] - paid, 2)
    customer = (customer or "").strip() or None
    if on_credit > 0 and not customer:
        raise ValueError("Write the customer's name to put part of the bill on udhaar.")
    sale = {"date": day, "customer": customer, "phone": phone, "items": items, **tot,
            "paid": paid, "method": method, "note": note}
    sale["id"] = S.insert("sales", sale, shop_id)
    for i in items:
        if i.get("product_id"):
            change_stock(shop_id, int(i["product_id"]), -_num(i["qty"]), day=day, kind="sale",
                         ref=f"sale {sale['id']}")
    if on_credit > 0:
        S.add_entries([{"customer_name": customer, "phone": phone, "date": day.isoformat(),
                        "entry_type": "credit", "amount": on_credit,
                        "items": f"Bill #{sale['id']}: {items_text(items)}", "source": "sale",
                        "confidence": 1.0}], shop_id)
    sale["on_credit"] = on_credit
    return sale


def cancel_sale(shop_id: str, sale: dict, *, day: date) -> None:
    """Undo a bill: products go back into stock, and the udhaar part is cancelled with a matching
    'payment' line (the credit book keeps its history instead of losing a line)."""
    for i in sale.get("items") or []:
        if i.get("product_id"):
            change_stock(shop_id, int(i["product_id"]), _num(i["qty"]), day=day, kind="return",
                         ref=f"sale {sale['id']} cancelled")
    left = round(_num(sale.get("total")) - _num(sale.get("paid")), 2)
    if left > 0 and sale.get("customer"):
        S.add_entries([{"customer_name": sale["customer"], "phone": sale.get("phone"), "date": day.isoformat(),
                        "entry_type": "payment", "amount": left, "items": f"Bill #{sale['id']} cancelled",
                        "source": "sale", "confidence": 1.0}], shop_id)
    S.delete("sales", sale["id"], shop_id)


def change_stock(shop_id: str, product_id: int, qty: float, *, day: date, kind: str,
                 note: str | None = None, ref: str | None = None) -> float | None:
    """Add (+) or remove (-) stock and log the move. Returns the new stock (None if not tracked)."""
    p = S.get("products", product_id, shop_id)
    if not p:
        return None
    S.insert("stock_moves", {"product_id": product_id, "date": day, "qty": qty, "kind": kind,
                             "note": note, "ref": ref}, shop_id)
    if p.get("track_stock") in (0, False):
        return None
    new = round(_num(p.get("stock")) + qty, 3)
    S.update("products", product_id, {"stock": new}, shop_id)
    return new


def stock_in(shop_id: str, product_id: int, qty: float, *, day: date, unit_cost: float | None = None,
             supplier: str | None = None, note: str | None = None) -> float | None:
    """Goods bought: stock up, new cost price, and (with a supplier) a purchase on their account."""
    new = change_stock(shop_id, product_id, abs(qty), day=day, kind="purchase", note=note,
                       ref=supplier)
    if unit_cost:
        S.update("products", product_id, {"cost_price": unit_cost}, shop_id)
    if supplier and unit_cost:
        p = S.get("products", product_id, shop_id) or {}
        S.insert("supplier_txns", {"supplier": supplier, "date": day, "kind": "purchase",
                                   "amount": abs(qty) * unit_cost,
                                   "items": f"{p.get('name', '')} ×{abs(qty):g}", "note": note}, shop_id)
    return new


def low_stock(products: list[dict]) -> list[dict]:
    """Tracked, active products at or below their reorder level, emptiest first."""
    out = [p for p in products if p.get("track_stock") and p.get("active", 1) != 0
           and _num(p.get("stock")) <= _num(p.get("reorder_level"))]
    return sorted(out, key=lambda p: _num(p.get("stock")) - _num(p.get("reorder_level")))


def stock_value(products: list[dict]) -> tuple[float, float]:
    """(at cost, at sale price) of the stock on hand."""
    tracked = [p for p in products if p.get("track_stock") and p.get("active", 1) != 0]
    return (sum(max(_num(p.get("stock")), 0) * _num(p.get("cost_price")) for p in tracked),
            sum(max(_num(p.get("stock")), 0) * _num(p.get("sale_price")) for p in tracked))


def suggest_qty(p: dict) -> float:
    """Order enough for twice the reorder level (a simple, explainable rule)."""
    return max(round(2 * _num(p.get("reorder_level")) - _num(p.get("stock"))), 1)


def match_product(name: str, products: list[dict], cutoff: float = 0.6) -> dict | None:
    """Closest product by name (for supplier bills read by the AI)."""
    names = {normalize_name(p["name"]).lower(): p for p in products}
    hit = difflib.get_close_matches(normalize_name(name).lower(), list(names), n=1, cutoff=cutoff)
    return names[hit[0]] if hit else None


# ================================================================ orders (tailor, dry cleaner)
def next_order_no(orders: list[dict]) -> int:
    return max([int(_num(o.get("order_no"))) for o in orders] + [1000]) + 1


def order_balance(o: dict) -> float:
    return round(_num(o.get("total")) - _num(o.get("advance")) - _num(o.get("paid_on_delivery")), 2)


def create_order(shop_id: str, *, customer: str, phone: str | None, kind: str, items: list[dict],
                 received: date, due: date, advance: float = 0, notes: str | None = None,
                 measurements: dict | None = None, existing: list[dict] | None = None) -> dict:
    items = [i for i in items if _num(i.get("qty")) > 0 and i.get("name")]
    if not customer.strip():
        raise ValueError("Write the customer's name.")
    if not items:
        raise ValueError("An order needs at least one item.")
    total = sale_totals(items)["total"]
    order = {"order_no": next_order_no(existing if existing is not None else S.rows("orders", shop_id)),
             "customer": customer.strip(), "phone": phone, "kind": kind, "items": items,
             "received": received, "due": due, "status": "received", "total": total,
             "advance": min(_num(advance), total), "paid_on_delivery": 0, "notes": notes,
             "measurements": measurements or None}
    order["id"] = S.insert("orders", order, shop_id)
    return order


def deliver_order(shop_id: str, order: dict, *, paid_now: float, day: date) -> float:
    """Hand over the order. Whatever is still owed after paid_now goes on udhaar; returns that."""
    paid_now = min(max(_num(paid_now), 0), max(order_balance(order), 0))
    S.update("orders", order["id"], {"status": "delivered", "delivered_on": day,
                                     "paid_on_delivery": paid_now}, shop_id)
    left = round(order_balance({**order, "paid_on_delivery": paid_now}), 2)
    if left > 0:
        S.add_entries([{"customer_name": order["customer"], "phone": order.get("phone"),
                        "date": day.isoformat(), "entry_type": "credit", "amount": left,
                        "items": f"Order #{order['order_no']}: {items_text(order.get('items') or [])}",
                        "source": "order", "confidence": 1.0}], shop_id)
    return left


def order_alerts(orders: list[dict], today: date) -> dict[str, list[dict]]:
    """Open orders that are late, due today / tomorrow, or ready but not collected."""
    out = {"late": [], "due": [], "ready": []}
    for o in orders:
        status, due = o.get("status"), _d(o.get("due"))
        if status == "ready":
            out["ready"].append(o)
        elif status in ("received", "in_progress") and due:
            if due < today:
                out["late"].append(o)
            elif due <= today + timedelta(days=1):
                out["due"].append(o)
    for v in out.values():
        v.sort(key=lambda o: str(o.get("due") or ""))
    return out


# ================================================================ money
def cash_book(*, entries: list[dict], sales: list[dict], orders: list[dict], expenses: list[dict],
              supplier_txns: list[dict], start: date, end: date) -> pd.DataFrame:
    """Every rupee in or out of the galla between start and end (inclusive)."""
    rows = []

    def add(day, kind, detail, method, money_in=0.0, money_out=0.0):
        d = _d(day)
        if d and start <= d <= end and (money_in or money_out):
            rows.append({"date": d, "kind": kind, "detail": detail, "method": method or "cash",
                         "in": round(money_in, 2), "out": round(money_out, 2)})

    for s in sales:
        add(s.get("date"), "sale", f"Bill #{s['id']}" + (f" · {s['customer']}" if s.get("customer") else ""),
            s.get("method"), money_in=_num(s.get("paid")))
    for e in entries:
        if e.get("entry_type") == "payment":
            add(e.get("date"), "udhaar_payment", e.get("customer_name"), "cash", money_in=_num(e.get("amount")))
    for o in orders:
        add(o.get("received"), "advance", f"Order #{o.get('order_no')} · {o.get('customer')}", "cash",
            money_in=_num(o.get("advance")))
        add(o.get("delivered_on"), "order_payment", f"Order #{o.get('order_no')} · {o.get('customer')}", "cash",
            money_in=_num(o.get("paid_on_delivery")))
    for x in expenses:
        add(x.get("date"), "expense", x.get("category") + (f" · {x['note']}" if x.get("note") else ""),
            x.get("method"), money_out=_num(x.get("amount")))
    for t in supplier_txns:
        if t.get("kind") == "payment":
            add(t.get("date"), "supplier_payment", t.get("supplier"), "cash", money_out=_num(t.get("amount")))
    df = pd.DataFrame(rows, columns=["date", "kind", "detail", "method", "in", "out"])
    return df.sort_values("date", kind="stable").reset_index(drop=True)


OWNER_DRAWINGS = "Home (owner)"


def profit_loss(*, sales: list[dict], orders: list[dict], expenses: list[dict], start: date, end: date) -> dict:
    """Simple profit and loss for a period.

    Sales count on the bill date (cash or udhaar), orders on the day they are delivered.
    Cost of goods comes from each item's cost price at the time of sale. Money the owner takes
    home is shown apart: it is not a shop expense.
    """
    def within(v):
        d = _d(v)
        return bool(d and start <= d <= end)

    s_in = [s for s in sales if within(s.get("date"))]
    o_in = [o for o in orders if o.get("status") == "delivered" and within(o.get("delivered_on"))]
    x_in = [x for x in expenses if within(x.get("date"))]
    sales_rev = sum(_num(s.get("total")) for s in s_in)
    order_rev = sum(_num(o.get("total")) for o in o_in)
    cogs = sum(_num(s.get("cost")) for s in s_in)
    by_cat: dict[str, float] = {}
    for x in x_in:
        by_cat[x.get("category") or "Other"] = by_cat.get(x.get("category") or "Other", 0) + _num(x.get("amount"))
    drawings = by_cat.pop(OWNER_DRAWINGS, 0.0)
    expenses_total = sum(by_cat.values())
    revenue = sales_rev + order_rev
    gross = revenue - cogs
    return {"sales": sales_rev, "orders": order_rev, "revenue": revenue, "cogs": cogs, "gross": gross,
            "margin": gross / revenue if revenue else None, "expenses": expenses_total,
            "by_category": dict(sorted(by_cat.items(), key=lambda kv: -kv[1])), "net": gross - expenses_total,
            "drawings": drawings, "bills": len(s_in), "orders_n": len(o_in),
            "avg_bill": sales_rev / len(s_in) if s_in else 0.0}


def daily_revenue(sales: list[dict], orders: list[dict], end: date, days: int = 14) -> pd.DataFrame:
    """Sales + delivered orders per day for the last `days` days (zeros included)."""
    idx = [end - timedelta(days=i) for i in range(days - 1, -1, -1)]
    total = dict.fromkeys(idx, 0.0)
    for s in sales:
        if (d := _d(s.get("date"))) in total:
            total[d] += _num(s.get("total"))
    for o in orders:
        if o.get("status") == "delivered" and (d := _d(o.get("delivered_on"))) in total:
            total[d] += _num(o.get("total"))
    return pd.DataFrame({"date": idx, "revenue": [total[d] for d in idx]})


def top_products(sales: list[dict], start: date, end: date, n: int = 10) -> pd.DataFrame:
    rows = []
    for s in sales:
        d = _d(s.get("date"))
        if d and start <= d <= end:
            for i in s.get("items") or []:
                q, p, c = _num(i.get("qty")), _num(i.get("price")), _num(i.get("cost"))
                rows.append({"product": i.get("name"), "qty": q, "revenue": q * p, "profit": q * (p - c)})
    df = pd.DataFrame(rows, columns=["product", "qty", "revenue", "profit"])
    if df.empty:
        return df
    return (df.groupby("product", as_index=False).sum()
            .sort_values("revenue", ascending=False).head(n).reset_index(drop=True))


def supplier_balances(suppliers: list[dict], txns: list[dict]) -> pd.DataFrame:
    """What the shop owes each supplier: purchases minus payments."""
    names = {s["name"]: s for s in suppliers}
    acc: dict[str, dict] = {}
    for t in txns:
        a = acc.setdefault(t.get("supplier") or "?", {"bought": 0.0, "paid": 0.0, "last": None})
        a["bought" if t.get("kind") == "purchase" else "paid"] += _num(t.get("amount"))
        d = _d(t.get("date"))
        a["last"] = max(filter(None, [a["last"], d]), default=None)
    for n in names:
        acc.setdefault(n, {"bought": 0.0, "paid": 0.0, "last": None})
    rows = [{"supplier": n, "phone": (names.get(n) or {}).get("phone"), "company": (names.get(n) or {}).get("company"),
             "bought": v["bought"], "paid": v["paid"], "balance": round(v["bought"] - v["paid"], 2),
             "last": v["last"]} for n, v in acc.items()]
    df = pd.DataFrame(rows, columns=["supplier", "phone", "company", "bought", "paid", "balance", "last"])
    return df.sort_values("balance", ascending=False).reset_index(drop=True)


# ================================================================ customers
def customer_directory(*, customers: list[dict], entries: list[dict], sales: list[dict],
                       orders: list[dict], today: date) -> pd.DataFrame:
    """One row per customer, joining the customer list, credit book, bills and orders."""
    info: dict[str, dict] = {}

    def person(name):
        key = normalize_name(name or "")
        if not key:
            return None
        return info.setdefault(key, {"customer": str(name).strip(), "key": key, "phone": None, "spent": 0.0, "bills": 0,
                                             "orders": 0, "open_orders": 0, "last": None, "id": None,
                                             "has_measurements": False, "notes": None})

    def seen(p, d):
        d = _d(d)
        if d:
            p["last"] = max(filter(None, [p["last"], d]))

    for c in customers:
        if (p := person(c.get("name"))):
            p.update(id=c["id"], phone=c.get("phone") or p["phone"], notes=c.get("notes"),
                     has_measurements=bool(c.get("measurements")))
    for s in sales:
        if (p := person(s.get("customer"))):
            p["spent"] += _num(s.get("total"))
            p["bills"] += 1
            p["phone"] = p["phone"] or s.get("phone")
            seen(p, s.get("date"))
    for o in orders:
        if (p := person(o.get("customer"))):
            if o.get("status") != "cancelled":
                p["spent"] += _num(o.get("total"))
            p["orders"] += 1
            p["open_orders"] += int(o.get("status") in biz.OPEN_STATUSES)
            p["phone"] = p["phone"] or o.get("phone")
            seen(p, o.get("received"))
    for e in entries:
        if (p := person(e.get("customer_name"))):
            p["phone"] = p["phone"] or e.get("phone")
            seen(p, e.get("date"))
    df = pd.DataFrame(list(info.values()))
    if df.empty:
        return pd.DataFrame(columns=["customer", "phone", "outstanding", "risk", "spent", "bills", "orders",
                                     "open_orders", "last", "id", "has_measurements", "notes"])
    summ = customer_summary(entries, today=today) if entries else pd.DataFrame()
    if not summ.empty:
        summ = summ.assign(key=summ.customer.map(normalize_name))[["key", "outstanding", "risk"]]
        df = df.merge(summ, on="key", how="left")
    else:
        df["outstanding"], df["risk"] = 0.0, None
    df = df.drop(columns="key")
    df["outstanding"] = df.outstanding.fillna(0.0)
    return df.sort_values(["outstanding", "spent"], ascending=False).reset_index(drop=True)


# ================================================================ distributor overview
NETWORK_COLS = ["shop_id", "shop", "uses_sales", "sales_30d", "sales_prev_30d", "sales_change", "bills_30d",
                "gross_30d", "net_30d", "margin", "stock_value", "low_stock_n", "low_items", "outstanding",
                "overdue_share", "high_risk", "customers_owing", "owes_suppliers", "last_activity", "health",
                "reasons"]


def network_overview(data: dict[str, dict], today: date, names: dict[str, str] | None = None) -> pd.DataFrame:
    """One row per shop: sales, stock, udhaar and profit, as totals only.

    data: shop_id -> {"entries", "sales", "orders", "expenses", "products", "supplier_txns"} (lists of rows).
    Customer names never leave this function; product names do (the distributor supplies them).
    reasons: list of (code, value) explaining the health, translated by the page.
    """
    from .insights import network_table

    names = names or {}
    start, prev_start = today - timedelta(days=29), today - timedelta(days=59)
    rows = []
    for sid, d in data.items():
        entries, sales, orders = d.get("entries") or [], d.get("sales") or [], d.get("orders") or []
        expenses, products = d.get("expenses") or [], d.get("products") or []
        now = profit_loss(sales=sales, orders=orders, expenses=expenses, start=start, end=today)
        before = profit_loss(sales=sales, orders=orders, expenses=expenses, start=prev_start,
                             end=start - timedelta(days=1))
        credit = network_table([{**e, "shop_id": sid} for e in entries], today) if entries else pd.DataFrame()
        c = credit.iloc[0] if len(credit) else None
        low = low_stock(products)
        value, _ = stock_value(products)
        txns = d.get("supplier_txns") or []
        owes = sum(_num(x.get("amount")) * (1 if x.get("kind") == "purchase" else -1) for x in txns)
        dates = [x for x in ([_d(s.get("date")) for s in sales] + [_d(e.get("date")) for e in entries]
                             + [_d(o.get("received")) for o in orders]) if x]
        uses_sales = bool(sales or orders)
        change = ((now["revenue"] - before["revenue"]) / before["revenue"]) if before["revenue"] else None
        share = float(c.overdue_share) if c is not None else 0.0

        # Each reason is (code, value); the same thresholds decide the health.
        # Low stock is shown apart: for a distributor it is a sale to make, not a risk.
        reasons = []
        if share >= 0.15:
            reasons.append(("udhaar_old", share))
        if uses_sales and change is not None and change <= -0.10:
            reasons.append(("sales_down", -change))
        if uses_sales and now["revenue"] and now["net"] < 0:
            reasons.append(("loss", -now["net"]))
        serious = share >= 0.35 or any(k == "loss" for k, _ in reasons) or \
            any(k == "sales_down" and v >= 0.25 for k, v in reasons)
        health = "High" if serious else "Medium" if reasons else "Low"

        rows.append({
            "shop_id": sid, "shop": names.get(sid, sid.replace("_", " ").title()), "uses_sales": uses_sales,
            "sales_30d": now["revenue"], "sales_prev_30d": before["revenue"], "sales_change": change,
            "bills_30d": now["bills"] + now["orders_n"], "gross_30d": now["gross"], "net_30d": now["net"],
            "margin": now["margin"], "stock_value": value, "low_stock_n": len(low),
            "low_items": [p["name"] for p in low], "outstanding": float(c.outstanding) if c is not None else 0.0,
            "overdue_share": share, "high_risk": int(c.high_risk) if c is not None else 0,
            "customers_owing": int(c.customers_owing) if c is not None else 0, "owes_suppliers": max(owes, 0.0),
            "last_activity": max(dates) if dates else None, "health": health, "reasons": reasons,
        })
    out = pd.DataFrame(rows, columns=NETWORK_COLS)
    if out.empty:
        return out
    dup = out.shop.duplicated(keep=False)  # two shops with the same name stay apart
    out.loc[dup, "shop"] = out.loc[dup, "shop"] + " (" + out.loc[dup, "shop_id"] + ")"
    order = {"High": 0, "Medium": 1, "Low": 2}
    return out.sort_values(["health", "sales_30d"], key=lambda col: col.map(order) if col.name == "health"
                           else -col).reset_index(drop=True)


# ================================================================ messages (WhatsApp / receipts)
def sale_receipt(sale: dict, shop: str, lang: str = "ur") -> str:
    ur = lang == "ur"
    lines = [f"🧾 *{shop}*", f"{'بل' if ur else 'Bill'} #{sale['id']} · {_d(sale['date']):%d %b %Y}"]
    if sale.get("customer"):
        lines.append(("گاہک: " if ur else "Customer: ") + sale["customer"])
    lines.append("")
    for i in sale.get("items") or []:
        lines.append(f"{i['name']}  {_num(i['qty']):g} × {_num(i['price']):,.0f} = {_num(i['qty']) * _num(i['price']):,.0f}")
    lines.append("")
    if _num(sale.get("discount")):
        lines.append(("رعایت: " if ur else "Discount: ") + rs(_num(sale["discount"])))
    lines.append(("کل: " if ur else "Total: ") + rs(_num(sale["total"])))
    lines.append(("ادا کیے: " if ur else "Paid: ") + rs(_num(sale.get("paid"))))
    left = _num(sale["total"]) - _num(sale.get("paid"))
    if left > 0:
        lines.append(("ادھار میں لکھا: " if ur else "Added to udhaar: ") + rs(left))
    lines.append("شکریہ! 🙏" if ur else "Thank you! 🙏")
    return "\n".join(lines)


def order_receipt(order: dict, shop: str, lang: str = "ur") -> str:
    ur = lang == "ur"
    due = _d(order.get("due"))
    lines = [f"🧾 *{shop}*", f"{'آرڈر' if ur else 'Order'} #{order['order_no']} · {order['customer']}"]
    for i in order.get("items") or []:
        lines.append(f"• {i['name']} ×{_num(i['qty']):g} = {_num(i['qty']) * _num(i['price']):,.0f}")
    lines += [("کل: " if ur else "Total: ") + rs(_num(order["total"])),
              ("ایڈوانس: " if ur else "Advance: ") + rs(_num(order.get("advance"))),
              ("باقی: " if ur else "Balance: ") + rs(order_balance(order))]
    if due:
        lines.append((f"تیار ہونے کی تاریخ: {due:%d %b}" if ur else f"Ready on: {due:%d %b}"))
    lines.append("یہ رسید سنبھال کر رکھیں۔" if ur else "Please keep this receipt.")
    return "\n".join(lines)


def order_ready_message(order: dict, shop: str, lang: str = "ur") -> str:
    left = order_balance(order)
    if lang == "ur":
        msg = (f"السلام علیکم {order['customer']}! آپ کا آرڈر #{order['order_no']} تیار ہے۔ "
               f"آپ {shop} سے کسی بھی وقت لے سکتے ہیں۔")
        if left > 0:
            msg += f" باقی رقم: {rs(left)}۔"
        return msg + " شکریہ! 🙏"
    msg = (f"Assalam o Alaikum {order['customer']}! Your order #{order['order_no']} is ready. "
           f"You can collect it from {shop} any time.")
    if left > 0:
        msg += f" Balance due: {rs(left)}."
    return msg + " Thank you! 🙏"


def reorder_message(supplier: str, products: list[dict], shop: str, lang: str = "ur") -> str:
    if lang == "ur":
        lines = [f"السلام علیکم {supplier}،", f"{shop} کے لیے یہ سامان بھیج دیں:"]
    else:
        lines = [f"Assalam o Alaikum {supplier},", f"Please send the following for {shop}:"]
    lines += [f"• {p['name']}: {suggest_qty(p):g} {p.get('unit') or ''}".rstrip() for p in products]
    lines.append("شکریہ" if lang == "ur" else "Thank you")
    return "\n".join(lines)


def measurements_text(m: dict | None, lang: str = "ur") -> str:
    if not m:
        return ""
    parts = []
    for group in biz.MEASUREMENTS.values():
        for key, en, ur in group:
            if m.get(key) not in (None, "", 0):
                parts.append(f"{ur if lang == 'ur' else en}: {m[key]}")
    return " · ".join(parts)


# ================================================================ demo data
DEMO_NAMES = ["Aslam bhai", "Bilal Ahmed", "Kamran", "Mrs. Nadia", "Shahid sahib", "Farhan", "Rukhsana baji",
              "Imran", "Zubair", "Saima"]


def load_demo(shop_id: str, kind: str, today: date, seed: int = 3, scale: float = 1.0, trend: float = 0.0,
              vary_stock: bool = False, days: int = 30) -> None:
    """A month of believable records for this kind of shop (the udhaar demo is loaded separately).
    Rows are collected first and written in bulk: one connection per table, quick on Neon too."""
    rnd = random.Random(seed)
    for table in storage.TABLES:
        S.clear_table(table, shop_id)
    presets = biz.preset_products(kind)
    if kind in ("kiryana", "other"):
        for p in presets:
            p["supplier"] = "Punjab Distributors" if p["category"] in ("Oil & ghee", "Dairy") else "Haji Wholesale"
            if vary_stock and p["kind"] == "product":
                p["stock"] = max(0, round(p["stock"] * rnd.uniform(0.1, 1.5)))
    S.insert_many("products", presets, shop_id)
    products = S.rows("products", shop_id)
    phones = {n: f"03{rnd.randint(0, 4)}{rnd.randint(0, 9)}{rnd.randint(1000000, 9999999):07d}" for n in DEMO_NAMES}
    S.insert_many("customers", [{"name": n, "phone": phones[n]} for n in DEMO_NAMES[:6]], shop_id)
    sales, orders, sup, txns = [], [], [], []

    if kind in ("kiryana", "other"):
        sellable = [p for p in products if p["kind"] == "product"]
        sup = [{"name": "Haji Wholesale", "phone": "03001234567", "company": "Akbari Mandi"},
               {"name": "Punjab Distributors", "phone": "03211234567", "company": "Oil & ghee"}]
        for d in range(days - 1, -1, -1):
            day = today - timedelta(days=d)
            # trend > 0: sales growing over the period; < 0: falling (used by the distributor demo)
            busy = scale * (1 + trend * ((days - 1) / 2 - d) / (days - 1))
            for _ in range(max(1, round(rnd.randint(14, 24) * busy))):
                items = [{"product_id": None, "name": p["name"], "qty": rnd.choice([1, 1, 1, 2, 3]),
                          "price": p["sale_price"], "cost": p["cost_price"]}
                         for p in rnd.sample(sellable, min(rnd.choice([1, 1, 2, 2, 3]), len(sellable)))]
                tot = sale_totals(items)
                cust = rnd.choice(DEMO_NAMES + [None] * 12)
                sales.append({"date": day, "customer": cust, "phone": phones.get(cust), "items": items, **tot,
                              "paid": tot["total"], "method": rnd.choice(["cash"] * 7 + ["jazzcash", "easypaisa"])})
        for d, s, amt, paid in ((26, "Haji Wholesale", 160000, 160000), (12, "Punjab Distributors", 68000, 50000),
                                (4, "Haji Wholesale", 95000, 40000)):
            day = today - timedelta(days=d)
            txns.append({"supplier": s, "date": day, "kind": "purchase", "amount": amt * scale, "items": "Stock"})
            txns.append({"supplier": s, "date": day + timedelta(days=1), "kind": "payment", "amount": paid * scale})
        k = max(scale, 0.5)  # a smaller shop has smaller bills too
        costs = [(1, "Rent", 25000 * k), (20, "Electricity", 9400 * k), (2, "Salaries / wages", 22000 * k),
                 (12, "Transport", 2500),
                 (8, "Tea / food", 1800), (5, "Mobile / internet", 1000), (3, "Home (owner)", 15000),
                 (1, "Shop supplies", 900)]
    else:
        tailor = kind == "tailor"
        services = [p for p in products if p["kind"] == "service"]
        if tailor:  # the urgent charge is an extra on another item, not an order of its own
            services = [p for p in services if "Urgent" not in p["name"]]
        no = 1001
        for d in range(29, -4, -1):
            received = today - timedelta(days=d) if d >= 0 else today
            for _ in range(rnd.randint(1, 3) if d >= 0 else 0):
                cust = rnd.choice(DEMO_NAMES)
                pick = rnd.sample(services, rnd.randint(1, 2) if tailor else rnd.randint(1, 3))
                items = [{"product_id": p["id"], "name": p["name"], "qty": rnd.randint(1, 2 if tailor else 3),
                          "price": p["sale_price"], "cost": 0} for p in pick]
                total = sale_totals(items)["total"]
                due = received + timedelta(days=7 if tailor else 3)
                if due < today - 1 * timedelta(days=1):
                    status = rnd.choice(["delivered"] * 8 + ["ready"])
                elif due <= today:
                    status = rnd.choice(["ready", "in_progress", "in_progress"])
                else:
                    status = rnd.choice(["received", "in_progress"])
                advance = round(total * rnd.choice([0, 0.3, 0.5]) / 100) * 100
                m = None
                if tailor:
                    m = {"length": 40 + rnd.randint(0, 4), "chest": 38 + rnd.randint(0, 8),
                         "waist": 34 + rnd.randint(0, 8), "shoulder": 17 + rnd.randint(0, 3),
                         "sleeve": 23 + rnd.randint(0, 2), "collar": 15 + rnd.randint(0, 2),
                         "shalwar_length": 38 + rnd.randint(0, 3), "pauncha": 8 + rnd.randint(0, 2)}
                o = {"order_no": no, "customer": cust, "phone": phones[cust],
                     "kind": "stitching" if tailor else "dry_cleaning", "items": items, "received": received,
                     "due": due, "status": status, "total": total, "advance": advance, "paid_on_delivery": 0,
                     "measurements": m}
                if status == "delivered":
                    o["delivered_on"] = min(due + timedelta(days=rnd.randint(0, 2)), today)
                    o["paid_on_delivery"] = total - advance
                orders.append(o)
                no += 1
        # one late order, so the alert shows
        late = next((o for o in orders if o["status"] in ("received", "in_progress")), None)
        if late:
            late["due"] = today - timedelta(days=2)
        sup = [{"name": "Azam Cloth House", "phone": "03331234567", "company": "Material" if tailor else "Chemicals"}]
        txns = [{"supplier": sup[0]["name"], "date": today - timedelta(days=9), "kind": "purchase",
                 "amount": 14000 if tailor else 22000, "items": "Monthly supplies"},
                {"supplier": sup[0]["name"], "date": today - timedelta(days=8), "kind": "payment", "amount": 10000}]
        costs = [(1, "Rent", 15000 if tailor else 18000), (20, "Electricity", 6000 if tailor else 14000),
                 (2, "Salaries / wages", 20000 if tailor else 18000), (12, "Transport", 1200),
                 (8, "Tea / food", 1500), (5, "Mobile / internet", 1000), (3, "Home (owner)", 10000),
                 (1, "Shop supplies", 2500)]
        if tailor:
            for c in S.rows("customers", shop_id)[:3]:
                S.update("customers", c["id"], {"measurements": {
                    "length": 42, "chest": 40, "waist": 36, "hip": 42, "shoulder": 18, "sleeve": 24, "cuff": 5,
                    "collar": 16, "shalwar_length": 40, "pauncha": 9}}, shop_id)

    S.insert_many("sales", sales, shop_id)
    S.insert_many("orders", orders, shop_id)
    S.insert_many("suppliers", sup, shop_id)
    S.insert_many("supplier_txns", txns, shop_id)
    S.insert_many("expenses", [{"date": today - timedelta(days=d), "category": c, "amount": a, "method": "cash"}
                               for d, c, a in costs], shop_id)


# Five demo shops a distributor supplies, each with its own story:
# (scale of sales, sales trend over two months, seed)
DEMO_NETWORK = {
    "demo_ghausia": (1.2, 0.3, 11),      # busy and growing
    "demo_bismillah": (0.7, -0.9, 12),   # sales falling fast
    "demo_al_rehman": (1.0, 0.0, 13),    # steady
    "demo_city": (1.5, 0.1, 14),         # big, but customers slow to pay udhaar
    "demo_faisal": (0.6, -0.35, 15),     # small and slipping
}


def load_demo_network(today: date) -> None:
    """Shop records + udhaar for the demo distributor network."""
    from .insights import demo_network

    udhaar = demo_network(today, seed=17)  # a seed that gives a clear mix of healthy and struggling shops
    for sid, (scale, trend, seed) in DEMO_NETWORK.items():
        load_demo(sid, "kiryana", today, seed=seed, scale=scale, trend=trend, vary_stock=True, days=60)
        S.clear(sid)
        S.add_entries(udhaar[sid], sid)
