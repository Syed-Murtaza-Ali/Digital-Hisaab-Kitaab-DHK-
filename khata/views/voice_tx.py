"""🎤 Say any transaction: the card on the New bill (and Orders) page.

Listen or read a sentence → Gemini lists the transactions → the shopkeeper checks and edits each
one → Save records them with the shop's own rules (stock, udhaar, supplier account, cash book).
"""
from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

from .. import biz, llm, shop as logic, transactions as tx_logic, ui
from .common import ctx, first_line, load, remember_customer, rs

AUDIO_MIME = "audio/wav"


def _label(kind: str) -> str:
    return ctx().t(tx_logic.KIND_LABELS[kind])


def _kinds() -> list[str]:
    """Kinds this shop can record: orders only with the Orders page, sales only with New bill."""
    mods = ctx().modules
    return [k for k in tx_logic.KINDS
            if (k != "order" or "orders" in mods) and (k != "sale" or "sales" in mods)]


def voice_card(key: str = "vt") -> None:
    c = ctx()
    t = c.t
    with st.container(border=True, key=f"card_{key}"):
        ui.heading(t("🎤 Say it: any sale, udhaar, expense or stock"),
                   t("For example: “Aslam ko 2 cheeni aur 1 atta diya, 500 cash baqi udhaar” or "
                     "“bijli ka bill 4500 diya”. You check everything before it is saved."))
        if st.session_state.get(f"{key}_txs") is None:
            _listen(key)
        else:
            _review(key)


def _listen(key: str) -> None:
    c = ctx()
    t = c.t
    audio = st.audio_input(t("Record a voice note"), key=f"{key}_audio")
    text = st.text_input(t("…or type a sentence"), key=f"{key}_text",
                         placeholder="Aslam ko 2 cheeni aur 1 atta diya, 500 cash baqi udhaar")
    if not st.button(t("🧠 Understand"), type="primary", width="stretch", key=f"{key}_go",
                     disabled=not (audio or text.strip())):
        return
    products = [p for p in load("products") if p.get("active", 1) != 0]
    suppliers = [s["name"] for s in load("suppliers")]
    how, err = "ai", ""
    with st.spinner(t("Listening…") if audio else t("Reading…")):
        try:
            out = tx_logic.understand(text=None if audio else text, audio=(audio.getvalue(), AUDIO_MIME) if audio
                                      else None, today=c.today, products=products, suppliers=suppliers,
                                      kinds=_kinds(), model=c.model if c.use_ai else None)
        except llm.LLMUnavailable as exc:
            if audio:
                st.error(t("Couldn't understand the voice note with AI: {err}. Type the sentence instead: "
                           "simple udhaar, payment and expense sentences work without AI.", err=exc), icon="🔴")
                return
            out, how, err = tx_logic.understand_rules(text, c.today), "rules", str(exc)
    txs = [tx_logic.resolve(x, products, c.today) for x in out["transactions"]]
    txs = [x for x in txs if x["kind"] in _kinds()]
    if not txs:
        st.warning(t("Nothing to record was understood. Say who, what and how much, e.g. "
                     "“Bilal ko 3 doodh diye, paise baad mein”."), icon="🤔")
        if out.get("transcript"):
            st.caption(t("Heard: “{text}”", text=out["transcript"]))
        return
    st.session_state[f"{key}_txs"] = txs
    st.session_state[f"{key}_heard"] = (out.get("transcript") or text or "", how, err)
    st.session_state[f"{key}_n"] = st.session_state.get(f"{key}_n", 0) + 1
    st.rerun()


def _review(key: str) -> None:
    c = ctx()
    t = c.t
    txs: list[dict] = st.session_state[f"{key}_txs"]
    heard, how, err = st.session_state.get(f"{key}_heard", ("", "ai", ""))
    if heard:
        st.caption(t("Heard: “{text}”", text=heard))
    if how == "rules":
        st.warning(t("AI wasn't available, so the built-in rules read your sentence (udhaar, payments and "
                     "expenses only). Check every line. ({err})", err=err), icon="ℹ️")
    st.markdown(t("**{n} to record.** Check each one, fix anything that is wrong, then save.", n=len(txs)))
    products = [p for p in load("products") if p.get("active", 1) != 0]
    n = st.session_state.get(f"{key}_n", 0)
    keep = []
    for i, tx in enumerate(txs):
        with st.container(border=True, key=f"{key}_tx_{n}_{i}"):
            tx = _edit(tx, f"{key}_{n}_{i}", products)
            if tx is not None:
                keep.append(tx)
    st.session_state[f"{key}_txs"] = keep
    blocked = [p for x in keep for p in tx_logic.problems(x)]
    b1, b2 = st.columns([3, 1])
    if b1.button(t("✅ Save all ({n})", n=len(keep)), type="primary", width="stretch", key=f"{key}_save",
                 disabled=not keep or bool(blocked)):
        _save_all(key, keep)
    if b2.button(t("Discard"), width="stretch", key=f"{key}_discard"):
        _clear(key)
        st.rerun()


def _edit(tx: dict, k: str, products: list[dict]) -> dict | None:
    """The form for one transaction. Returns the edited transaction (None = removed)."""
    c = ctx()
    t = c.t
    h1, h2 = st.columns([3, 2])
    kinds = _kinds()
    kind = h1.selectbox(t("What happened"), kinds, index=kinds.index(tx["kind"]) if tx["kind"] in kinds else 0,
                        format_func=_label, key=f"{k}_kind")
    day = h2.date_input(t("Date"), value=date.fromisoformat(tx["date"]), key=f"{k}_date", format="YYYY/MM/DD")
    tx = {**tx, "kind": kind, "date": day.isoformat()}

    if kind in ("sale", "purchase", "order"):
        tx = _items(tx, k, products)
    who_label = {"sale": t("Customer (needed for udhaar)"), "order": t("Customer"),
                 "udhaar": t("Customer"), "payment": t("Customer"),
                 "purchase": t("Supplier"), "supplier_payment": t("Supplier")}.get(kind)
    f1, f2 = st.columns(2)
    if who_label:
        field = "supplier" if kind in ("purchase", "supplier_payment") else "customer"
        tx[field] = f1.text_input(who_label, value=tx.get(field) or "", key=f"{k}_{field}").strip() or None
    if kind == "expense":
        cats = list(biz.EXPENSE_CATEGORIES)
        tx["category"] = f1.selectbox(t("Category"), cats, index=cats.index(tx.get("category") or "Other"),
                                      format_func=t, key=f"{k}_cat")
    if kind in ("udhaar", "payment", "expense", "supplier_payment"):
        tx["amount"] = f2.number_input(t("Amount (Rs)"), min_value=0.0, value=float(tx.get("amount") or 0),
                                       step=10.0, format="%.0f", key=f"{k}_amt")
    if kind in ("sale", "purchase", "order"):
        total = float(tx.get("amount") or 0)
        f2.metric(t("Total"), rs(total))
        if kind == "sale":
            methods = biz.PAY_METHODS
            tx["method"] = st.segmented_control(t("Payment"), methods, required=True, key=f"{k}_method",
                                                default=tx.get("method") or ("udhaar" if tx.get("paid_now") == 0
                                                                             else "cash"),
                                                format_func=lambda m: t(biz.PAY_LABELS[m]))
        label = {"sale": t("Amount paid now (Rs)"), "purchase": t("Paid to the supplier now (Rs)"),
                 "order": t("Advance (Rs)")}[kind]
        if kind != "sale" or tx["method"] != "udhaar":
            default = tx.get("paid_now")
            default = total if default is None and kind == "sale" else float(default or 0)
            tx["paid_now"] = st.number_input(label, min_value=0.0, max_value=max(total, 0.0),
                                             value=min(float(default), max(total, 0.0)), step=10.0, format="%.0f",
                                             key=f"{k}_paid_{total}")
        left = round(total - tx_logic.paid_amount(tx), 2)
        if left > 0:
            msg = {"sale": t("{amount} goes into {name}'s udhaar.", amount=rs(left), name=tx.get("customer") or "…"),
                   "purchase": t("{amount} will be owed to {name}.", amount=rs(left), name=tx.get("supplier") or "…"),
                   "order": t("{amount} to collect on delivery.", amount=rs(left))}[kind]
            st.caption(msg)
        if kind == "order":
            due = tx.get("due_date") or day.isoformat()
            tx["due_date"] = st.date_input(t("Ready by"), value=date.fromisoformat(due[:10]), key=f"{k}_due",
                                           format="YYYY/MM/DD").isoformat()
    elif kind in ("payment", "expense", "supplier_payment"):
        methods = tx_logic.MONEY_METHODS
        tx["method"] = st.segmented_control(t("Paid by") if kind != "payment" else t("Payment"), methods,
                                            required=True, key=f"{k}_method",
                                            default=tx.get("method") if tx.get("method") in methods else "cash",
                                            format_func=lambda m: t(biz.PAY_LABELS[m]))
    n1, n2 = st.columns([5, 1], vertical_alignment="bottom")
    tx["note"] = n1.text_input(t("Note (optional)"), value=tx.get("note") or "", key=f"{k}_note").strip() or None
    if n2.button("🗑️", key=f"{k}_del", help=t("Remove this one"), width="stretch"):
        return None
    for p in tx_logic.problems(tx):
        st.warning(t(p), icon="✏️")
    if (tx.get("confidence") or 1) < 0.7:
        st.caption(t("🔎 The AI wasn't sure about this one. Please check it."))
    return tx


def _items(tx: dict, k: str, products: list[dict]) -> dict:
    """Item table: name, qty, price. Names are matched to the product list again after editing."""
    t = ctx().t
    kind = tx["kind"]
    price_label = t("Cost price") if kind == "purchase" else t("Price")
    df = pd.DataFrame(tx.get("items") or [], columns=["name", "qty", "price"])
    edited = st.data_editor(
        df[["name", "qty", "price"]], num_rows="dynamic", hide_index=True, width="stretch", key=f"{k}_items",
        column_config={"name": st.column_config.TextColumn(t("Item"), required=True),
                       "qty": st.column_config.NumberColumn(t("Qty"), min_value=0, step=1, format="%g"),
                       "price": st.column_config.NumberColumn(price_label, min_value=0, format="Rs %d")})
    old = {i["name"]: i for i in tx.get("items") or []}
    items = []
    for _, row in edited.iterrows():
        name = str(row.get("name") or "").strip()
        if not name or pd.isna(row.get("qty")) or row["qty"] <= 0:
            continue
        prev = old.get(name)
        p = (next((x for x in products if x["id"] == prev["product_id"]), None) if prev and prev.get("product_id")
             else tx_logic.match(name, products))
        price = float(row["price"]) if pd.notna(row.get("price")) and row["price"] else \
            float((p or {}).get("cost_price" if kind == "purchase" else "sale_price") or 0)
        items.append({"product_id": p["id"] if p else None, "name": p["name"] if p else name,
                      "qty": float(row["qty"]), "price": price,
                      "cost": float((p or {}).get("cost_price") or 0), "matched": bool(p)})
    loose = [i["name"] for i in items if not i["matched"]]
    if loose and kind in ("sale", "purchase"):
        st.caption(t("Not in your product list, so stock won't change for: {items}. Add them on the "
                     "Inventory page to track their stock.", items=", ".join(loose)))
    tx["items"] = items
    tx["amount"] = round(sum(i["qty"] * i["price"] for i in items) - float(tx.get("discount") or 0), 2)
    return tx


def _save_all(key: str, txs: list[dict]) -> None:
    c = ctx()
    t = c.t
    saved, sales, failed, left = 0, [], [], []
    orders = load("orders") if any(x["kind"] == "order" for x in txs) else None
    for x in txs:
        try:
            res = tx_logic.save(c.shop_id, x, shop_kind=c.kind, existing_orders=orders)
        except Exception as exc:  # noqa: BLE001 - shown, the rest still saves
            failed.append(f"{_label(x['kind'])}: {first_line(exc)}")
            left.append(x)
            continue
        saved += 1
        if x.get("customer"):
            remember_customer(x["customer"], x.get("phone"))
        if res.get("sale"):
            sales.append(res["sale"])
        if res.get("order") and orders is not None:
            orders.append(res["order"])
    if failed:
        st.session_state[f"{key}_txs"] = left  # the saved ones are done; only these stay to fix
        for f in failed:
            st.error(t("Couldn't save: {err}", err=f), icon="🔴")
        return
    _clear(key)
    st.toast(t("Saved {n}", n=saved), icon="✅")
    if len(sales) == 1 and key == "vt_sale":  # one bill on the New bill page: show its receipt
        st.session_state.last_sale = sales[0]
    st.rerun()


def _clear(key: str) -> None:
    for s in ("txs", "heard", "audio", "text"):
        st.session_state.pop(f"{key}_{s}", None)
