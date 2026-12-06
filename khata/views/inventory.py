"""Inventory: products and prices, stock in, supplier bills read by AI, low stock and reordering."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from .. import biz, extract, shop as logic, storage, ui
from .common import ctx, first_line, load, rs, wa_button


def page() -> None:
    c = ctx()
    t = c.t
    ui.hero(c.shop, t("Know what's on the shelf, what it's worth and what to reorder"))
    products = load("products")
    active = [p for p in products if p.get("active", 1) != 0]
    at_cost, at_price = logic.stock_value(active)
    low = logic.low_stock(active)
    ui.kpis([
        (t("Products"), f"{len(active)}", t("{n} services", n=sum(p.get('kind') == 'service' for p in active))),
        (t("Stock value"), rs(at_cost), t("at cost price")),
        (t("Expected profit"), rs(at_price - at_cost), t("if all stock sells at today's prices")),
        (t("Running low"), f"{len(low)}", t("at or below reorder level")),
    ])

    tabs = st.tabs([t("📋 Products"), t("📥 Stock in"), t("🧾 Scan supplier bill"), t("🔔 Reorder"),
                    t("🕘 Stock history")])
    with tabs[0]:
        product_list(products)
    with tabs[1]:
        stock_in_form(active)
    with tabs[2]:
        scan_bill(active)
    with tabs[3]:
        reorder(low)
    with tabs[4]:
        history(products)


COLS = ["id", "name", "category", "unit", "kind", "sale_price", "cost_price", "stock", "reorder_level",
        "supplier", "active"]


def product_list(products: list[dict]) -> None:
    c = ctx()
    t = c.t
    with st.container(border=True, key="card_inv_list"):
        ui.heading(t("Products and prices"),
                   t("Edit any cell, add rows at the bottom, then press Save. Changing stock here records an "
                     "adjustment."))
        if not products:
            ui.empty("📦", t("No products yet"), t("Add your first product, or start from an example price list."))
            if st.button(t("Add example price list for my shop type"), type="primary", key="inv_preset"):
                storage.insert_many("products", biz.preset_products(c.kind), c.shop_id)
                st.rerun()
        df = pd.DataFrame(products, columns=COLS) if products else pd.DataFrame(columns=COLS)
        df["active"] = df["active"].fillna(1).astype(bool)
        search = st.text_input(t("Search"), key="inv_search", placeholder=t("Name or category"))
        if search:
            mask = df.name.str.contains(search, case=False, na=False) | df.category.str.contains(search, case=False,
                                                                                                    na=False)
            df = df[mask]
        cats = sorted({p.get("category") for p in products if p.get("category")})
        edited = st.data_editor(
            df, num_rows="dynamic", hide_index=True, width="stretch", key=f"inv_editor_{search}",
            column_order=COLS[1:],
            column_config={
                "name": st.column_config.TextColumn(t("Name"), required=True),
                "category": st.column_config.SelectboxColumn(t("Category"), options=cats or ["General"]),
                "unit": st.column_config.SelectboxColumn(t("Unit"), options=biz.UNITS, default="pcs"),
                "kind": st.column_config.SelectboxColumn(t("Kind"), options=["product", "service"], default="product",
                                                         help=t("Services (stitching, pressing) have no stock.")),
                "sale_price": st.column_config.NumberColumn(t("Sale price"), min_value=0, format="Rs %d"),
                "cost_price": st.column_config.NumberColumn(t("Cost price"), min_value=0, format="Rs %d"),
                "stock": st.column_config.NumberColumn(t("Stock"), format="%g"),
                "reorder_level": st.column_config.NumberColumn(t("Reorder at"), min_value=0, format="%g",
                                                               help=t("Warn me when stock falls to this.")),
                "supplier": st.column_config.TextColumn(t("Supplier")),
                "active": st.column_config.CheckboxColumn(t("In use"), help=t("Untick to hide from bills.")),
            })
        if st.button(t("💾 Save changes"), type="primary", key="inv_save"):
            n = save_products(df, edited, products)
            st.toast(t("Saved {n} changes", n=n), icon="✅")
            st.rerun()
        st.caption(t("Margin = sale price − cost price. Keep cost prices up to date for correct profit figures."))


def save_products(before: pd.DataFrame, after: pd.DataFrame, products: list[dict]) -> int:
    c = ctx()
    old = {p["id"]: p for p in products}
    n = 0
    kept = set()
    for _, row in after.iterrows():
        data = {k: (None if pd.isna(row.get(k)) else row.get(k)) for k in COLS[1:]}
        if not data.get("name"):
            continue
        data["active"] = int(bool(data.get("active", True)))
        data["kind"] = data.get("kind") or "product"
        data["track_stock"] = int(data["kind"] == "product")
        rid = row.get("id")
        if rid is not None and not pd.isna(rid) and int(rid) in old:
            rid = int(rid)
            kept.add(rid)
            prev = old[rid]
            changes = {k: v for k, v in data.items() if v != prev.get(k)}
            if "stock" in changes:
                delta = float(changes["stock"] or 0) - float(prev.get("stock") or 0)
                storage.insert("stock_moves", {"product_id": rid, "date": c.today, "qty": delta, "kind": "adjust",
                                               "note": "edited in product list"}, c.shop_id)
            if changes:
                storage.update("products", rid, changes, c.shop_id)
                n += 1
        else:
            storage.insert("products", data, c.shop_id)
            n += 1
    shown = {int(i) for i in before["id"].dropna()}
    for rid in shown - kept:  # rows deleted in the editor: hide, don't lose their sales history
        storage.update("products", rid, {"active": 0}, c.shop_id)
        n += 1
    return n


def stock_in_form(products: list[dict]) -> None:
    c = ctx()
    t = c.t
    goods = [p for p in products if p.get("kind") != "service"]
    with st.container(border=True, key="card_inv_in"):
        ui.heading(t("Stock in"), t("Goods arrived from a supplier, or you counted the shelf."))
        if not goods:
            st.caption(t("Add products first."))
            return
        by_id = {p["id"]: p for p in goods}
        pid = st.selectbox(t("Product"), list(by_id), key="inv_in_pick",
                           format_func=lambda i: f"{by_id[i]['name']} ({t('stock')} {by_id[i].get('stock') or 0:g})")
        p = by_id[pid]
        a, b = st.columns(2)
        qty = a.number_input(t("Quantity received"), min_value=0.0, step=1.0, key="inv_in_qty")
        cost = b.number_input(t("Cost per unit (Rs)"), min_value=0.0, value=float(p.get("cost_price") or 0),
                              step=1.0, key=f"inv_in_cost_{pid}", format="%.0f")
        suppliers = [s["name"] for s in load("suppliers")]
        sup = st.selectbox(t("Supplier (optional)"), suppliers, index=suppliers.index(p["supplier"])
                           if p.get("supplier") in suppliers else None, accept_new_options=True, key=f"inv_in_sup_{pid}")
        if sup:
            st.caption(t("{amount} will be added to what you owe {name}.", amount=rs(qty * cost), name=sup))
        if st.button(t("📥 Add to stock"), type="primary", key="inv_in_go", disabled=qty <= 0):
            if sup and sup not in suppliers:
                storage.insert("suppliers", {"name": sup}, c.shop_id)
            new = logic.stock_in(c.shop_id, pid, qty, day=c.today, unit_cost=cost or None, supplier=sup or None)
            st.toast(t("{item}: stock is now {n}", item=p["name"], n=f"{new:g}" if new is not None else "—"), icon="📥")
            st.rerun()


def scan_bill(products: list[dict]) -> None:
    c = ctx()
    t = c.t
    with st.container(border=True, key="card_inv_scan"):
        ui.heading(t("Scan a supplier bill"),
                   t("Take a photo of the wholesaler's bill. The AI reads the items; you check them, then all "
                     "stock is added in one go."))
        img = st.file_uploader(t("Bill photo"), type=["jpg", "jpeg", "png", "webp"], key="inv_bill_file")
        if img and st.button(t("🔍 Read the bill"), type="primary", key="inv_bill_read"):
            with st.spinner(t("Reading the bill…")):
                try:
                    st.session_state.bill = extract.extract_bill(img.getvalue(), today=c.today, model=c.model)
                except extract.ExtractionUnavailable as exc:
                    st.error(t("The AI couldn't read the bill: {err}", err=first_line(exc)), icon="🤖")
                except Exception as exc:  # noqa: BLE001
                    st.error(t("The AI couldn't read the bill: {err}", err=first_line(exc)), icon="🤖")
        bill = st.session_state.get("bill")
        if not bill:
            return
        names = {p["id"]: p["name"] for p in products if p.get("kind") != "service"}
        rows = []
        for i in bill["items"]:
            hit = logic.match_product(i["name"], [p for p in products if p.get("kind") != "service"])
            rows.append({"bill_item": i["name"], "product": hit["name"] if hit else None, "qty": i["qty"],
                         "unit_price": i["unit_price"]})
        st.caption(t("Supplier on the bill: **{name}** · {n} items", name=bill.get("supplier") or "?",
                     n=len(rows)))
        new_label = t("➕ New product")
        edited = st.data_editor(pd.DataFrame(rows), hide_index=True, width="stretch", key="inv_bill_editor",
                                column_config={
                                    "bill_item": st.column_config.TextColumn(t("On the bill"), disabled=True),
                                    "product": st.column_config.SelectboxColumn(
                                        t("Your product"), options=[new_label, *names.values()],
                                        help=t("Empty = skip this line.")),
                                    "qty": st.column_config.NumberColumn(t("Qty"), min_value=0),
                                    "unit_price": st.column_config.NumberColumn(t("Cost per unit"), format="Rs %d")})
        total = float((edited.qty.fillna(0) * edited.unit_price.fillna(0)).sum())
        sup = st.text_input(t("Supplier"), value=bill.get("supplier") or "", key="inv_bill_sup")
        st.caption(t("Total {amount}. It is added to what you owe the supplier.", amount=rs(total)))
        a, b = st.columns([3, 1])
        if a.button(t("✅ Add all to stock"), type="primary", width="stretch", key="inv_bill_apply"):
            by_name = {v: k for k, v in names.items()}
            if sup and sup not in [s["name"] for s in load("suppliers")]:
                storage.insert("suppliers", {"name": sup}, c.shop_id)
            n = 0
            for _, r in edited.iterrows():
                if pd.isna(r.get("product")) or pd.isna(r.get("qty")) or not r["product"] or not r["qty"]:
                    continue  # line left empty = skip it
                pid = by_name.get(r["product"])
                if r["product"] == new_label:
                    pid = storage.insert("products", {"name": r["bill_item"], "kind": "product", "unit": "pcs",
                                                      "sale_price": round(float(r["unit_price"] or 0) * 1.1),
                                                      "cost_price": r["unit_price"], "stock": 0, "reorder_level": 0,
                                                      "track_stock": 1, "active": 1, "supplier": sup or None},
                                         c.shop_id)
                if pid is None:
                    continue
                logic.stock_in(c.shop_id, pid, float(r["qty"]), day=c.today, unit_cost=float(r["unit_price"] or 0),
                               supplier=sup or None, note="supplier bill")
                n += 1
            st.session_state.pop("bill", None)
            st.toast(t("Added {n} items to stock", n=n), icon="📥")
            st.rerun()
        if b.button(t("Discard"), width="stretch", key="inv_bill_discard"):
            st.session_state.pop("bill", None)
            st.rerun()
        st.caption(t("New products get a sale price 10% above cost. Change it in the product list."))


def reorder(low: list[dict]) -> None:
    c = ctx()
    t = c.t
    with st.container(border=True, key="card_inv_reorder"):
        ui.heading(t("Running low"), t("Send each supplier one WhatsApp order for everything they supply."))
        if not low:
            ui.empty("✅", t("Stock is fine"), t("Nothing is at or below its reorder level."))
            return
        st.dataframe(pd.DataFrame([{t("Product"): p["name"], t("Stock"): p.get("stock") or 0,
                                    t("Reorder at"): p.get("reorder_level") or 0,
                                    t("Suggested order"): logic.suggest_qty(p), t("Supplier"): p.get("supplier") or "—"}
                                   for p in low]), hide_index=True, width="stretch")
        st.caption(t("Suggested order fills the shelf to twice the reorder level."))
        suppliers = {s["name"]: s for s in load("suppliers")}
        groups: dict[str, list[dict]] = {}
        for p in low:
            groups.setdefault(p.get("supplier") or "", []).append(p)
        lang = st.segmented_control(t("Message language"), ["ur", "en"], default=c.lang, required=True,
                                    key="inv_re_lang", format_func=lambda k: "اردو" if k == "ur" else "English")
        for i, (sup, items) in enumerate(groups.items()):
            with st.expander(f"🚚 {sup or t('No supplier set')} · {len(items)}", expanded=i == 0):
                name = sup or st.selectbox(t("Send to"), list(suppliers), index=None, key=f"inv_re_pick_{i}")
                msg = logic.reorder_message(name or t("Supplier"), items, c.shop, lang)
                text = st.text_area(t("Message"), msg, height=160, key=f"inv_re_msg_{i}_{name}_{lang}")
                wa_button(t("📲 Send order on WhatsApp"), (suppliers.get(name) or {}).get("phone"), text,
                          f"inv_re_{i}")


def history(products: list[dict]) -> None:
    c = ctx()
    t = c.t
    with st.container(border=True, key="card_inv_hist"):
        ui.heading(t("Stock history"), t("Every change to stock: sales, stock in, returns and corrections."))
        moves = load("stock_moves")
        if not moves:
            st.caption(t("No stock changes yet."))
            return
        names = {p["id"]: p["name"] for p in products}
        kinds = {"sale": t("🧾 Sale"), "purchase": t("📥 Stock in"), "adjust": t("✏️ Correction"),
                 "return": t("↩️ Returned")}
        df = pd.DataFrame([{t("Date"): str(m.get("date"))[:10], t("Product"): names.get(m.get("product_id"), "?"),
                            t("Change"): m.get("qty"), t("Type"): kinds.get(m.get("kind"), m.get("kind")),
                            t("Note"): m.get("note") or m.get("ref") or ""} for m in reversed(moves[-300:])])
        st.dataframe(df, hide_index=True, width="stretch",
                     column_config={t("Change"): st.column_config.NumberColumn(format="%+g")})
