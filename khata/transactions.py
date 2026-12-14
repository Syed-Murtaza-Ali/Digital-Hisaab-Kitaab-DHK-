"""Say or type any shop transaction: "Aslam ko 2 cheeni aur 1 atta diya, 500 cash baqi udhaar",
"bijli ka bill 4500 diya", "Rehman Traders se 10 atta liye 1230 wale", ...

Gemini (or, without AI, simple rules) turns the words into one or more transactions. Each one
is matched to the shop's own products and checked by the shopkeeper, then saved through the
same functions the pages use, so stock, udhaar, the cash book and reports all stay right.

Kinds:
  sale              a bill: items sold; whatever is not paid now goes to the customer's udhaar
  udhaar            udhaar given (no bill), e.g. cash lent or old goods
  payment           a customer paid back udhaar
  expense           rent, electricity, wages, tea, money taken home...
  purchase          stock bought from a supplier (stock goes up; unpaid part is owed to them)
  supplier_payment  money paid to a supplier
  order             a tailor / dry-cleaner order with an advance and a due date
"""
from __future__ import annotations

import re
from datetime import date, timedelta

from . import biz, shop, storage as S
from .ledger import normalize_name
from .llm import generate_json

KINDS = ["sale", "udhaar", "payment", "expense", "purchase", "supplier_payment", "order"]
KIND_LABELS = {"sale": "🧾 Sale / bill", "udhaar": "📒 Udhaar given", "payment": "💵 Payment received",
               "expense": "💸 Expense", "purchase": "📥 Stock bought", "supplier_payment": "🚚 Paid a supplier",
               "order": "🧵 New order"}
MONEY_METHODS = [m for m in biz.PAY_METHODS if m != "udhaar"]

SCHEMA = {
    "type": "object",
    "properties": {
        "transcript": {"type": "string", "description": "What was said, written as heard"},
        "transactions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "kind": {"type": "string", "enum": KINDS},
                    "customer": {"type": ["string", "null"]},
                    "phone": {"type": ["string", "null"]},
                    "supplier": {"type": ["string", "null"]},
                    "category": {"type": "string", "enum": list(biz.EXPENSE_CATEGORIES)},
                    "items": {"type": "array", "items": {
                        "type": "object",
                        "properties": {"name": {"type": "string"}, "qty": {"type": "number"},
                                       "price": {"type": ["number", "null"],
                                                 "description": "price of ONE unit, if said"}},
                        "required": ["name", "qty"]}},
                    "amount": {"type": ["number", "null"],
                               "description": "total in rupees for udhaar/payment/expense/supplier_payment"},
                    "paid_now": {"type": ["number", "null"],
                                 "description": "sale/purchase/order: money paid now; null if not said"},
                    "method": {"type": "string", "enum": list(biz.PAY_METHODS)},
                    "discount": {"type": ["number", "null"]},
                    "due_date": {"type": ["string", "null"], "description": "order: YYYY-MM-DD"},
                    "date": {"type": ["string", "null"], "description": "YYYY-MM-DD"},
                    "note": {"type": ["string", "null"]},
                    "confidence": {"type": "number"},
                },
                "required": ["kind"],
            },
        },
    },
    "required": ["transcript", "transactions"],
}

SYSTEM = """You help a Pakistani shopkeeper record shop transactions by voice or a short typed \
sentence in Urdu, Roman Urdu, Punjabi-flavoured Urdu or English. Today is {today}.

Return one transaction per thing that happened. Kinds:
- "sale": goods or services sold to a customer (a bill). List the items with qty; use the shop's \
product names below when they match ("cheeni" = Sugar, "atta" = Atta 10 kg, "doodh" = Milk pack). \
price = price of ONE unit only if it was said, else null (the shop's price list is used). \
paid_now = money received now if said ("500 cash diye", "poore paise diye" = the full total, \
"baqi udhaar" / "udhaar par" = part or all on credit). method: cash, jazzcash, easypaisa, bank, or \
"udhaar" if nothing was paid. Customer name only if said.
- "udhaar": udhaar given without a bill ("Aslam ko 500 ka udhaar", "500 udhaar likh do"). amount.
- "payment": a customer paid back udhaar ("Bilal ne 300 diye", "jama karwaye"). amount, method.
- "expense": shop or home spending ("bijli ka bill", "kiraya", "tankhwah", "chai", "ghar le gaya" = \
"Home (owner)"). category from: {categories}. amount, method.
- "purchase": stock bought ("Rehman Traders se 10 atta liye", "maal aaya"). supplier, items with \
qty and price = cost of ONE unit if said, paid_now if said.
- "supplier_payment": money paid to a supplier ("Rehman Traders ko 5000 diye"). supplier, amount.
- "order": a tailor / dry-cleaner order ("Kamran ka suit silai ke liye, 500 advance, agle hafte"). \
customer, items, paid_now = advance, due_date.
Kinds this shop uses: {kinds}.

Numbers: Western digits ("paanch sau" = 500, "dedh hazar" = 1500, "dhai sau" = 250, "sawa" = 1.25×).
date: today unless another day is said ("kal" in a past-tense sentence = yesterday).
confidence 0-1: lower it when a name, amount or item was unclear.
transcript: write what was said. Never invent a transaction, an amount or a customer.

The shop's products (name · sale price · cost price):
{products}
Known suppliers: {suppliers}"""


def _price_list(products: list[dict], limit: int = 120) -> str:
    rows = [f"- {p['name']} · {p.get('sale_price') or 0:g} · {p.get('cost_price') or 0:g}"
            for p in products[:limit] if p.get("active", 1) != 0]
    return "\n".join(rows) or "(none yet)"


def understand(*, text: str | None = None, audio: tuple[bytes, str] | None = None, today: date,
               products: list[dict], suppliers: list[str] | None = None, kinds: list[str] | None = None,
               model: str | None = None) -> dict:
    """Ask Gemini. Returns {"transcript", "transactions"} (raw, not yet matched to products)."""
    system = SYSTEM.format(today=today.isoformat(), categories=", ".join(biz.EXPENSE_CATEGORIES),
                           kinds=", ".join(kinds or KINDS), products=_price_list(products),
                           suppliers=", ".join(suppliers or []) or "(none yet)")
    if audio:
        out = generate_json("Listen to this voice note and extract every transaction.", SCHEMA,
                            image=audio, system=system, model=model, mode="quick")
    else:
        out = generate_json(f"Sentence: {text}", SCHEMA, system=system, model=model, mode="quick")
    txs = [t for t in out.get("transactions", []) if t.get("kind") in (kinds or KINDS)]
    return {"transcript": out.get("transcript", ""), "transactions": txs}


# ---------------------------------------------------------------- offline rules
EXPENSE_WORDS = {
    "Electricity": r"bijli|electric|wapda|lesco|bill\s*bijli|بجلی",
    "Gas": r"\bgas\b|sui\s*gas|گیس",
    "Rent": r"kiraya|kiraaya|rent|کرایہ",
    "Salaries / wages": r"tankhwah|tankhah|salary|mazdoor|mazdoori|wages|تنخواہ|مزدوری",
    "Transport": r"rickshaw|riksha|petrol|kiraya\s*gaari|transport|bhara|بھاڑا|پٹرول",
    "Tea / food": r"\bchai\b|khana|roti\s*khana|چائے|کھانا",
    "Mobile / internet": r"load|balance|internet|package|موبائل",
    "Committee": r"committee|kameti|کمیٹی",
    "Repairs": r"repair|marammat|مرمت",
    "Home (owner)": r"ghar\s*(le|ke|ka|ko)|home|گھر",
}


def understand_rules(text: str, today: date) -> dict:
    """Without AI: udhaar / payment sentences (the khata rules) and simple expenses."""
    from .voice import _SPLIT, _amount, parse_rules
    txs = []
    for chunk in filter(None, (c.strip() for c in _SPLIT.split(text))):
        cat = next((c for c, pat in EXPENSE_WORDS.items() if re.search(pat, chunk, re.I)), None)
        amount = _amount(chunk)
        if cat and amount:
            day = today - timedelta(days=1) if re.search(r"\b(kal|yesterday)\b", chunk, re.I) else today
            txs.append({"kind": "expense", "category": cat, "amount": amount, "method": "cash",
                        "date": day.isoformat(), "note": chunk, "confidence": 0.7})
            continue
        for e in parse_rules(chunk, today):
            txs.append({"kind": "udhaar" if e["entry_type"] == "credit" else "payment",
                        "customer": e["customer_name"], "amount": e["amount"], "date": e["date"],
                        "method": "cash", "note": e.get("raw_text"), "confidence": e["confidence"]})
    return {"transcript": text, "transactions": txs}


# ---------------------------------------------------------------- match and check
def _num(v) -> float:
    try:
        return float(v) if v is not None and v == v else 0.0
    except (TypeError, ValueError):
        return 0.0


def _day(v, today: date) -> date:
    try:
        return date.fromisoformat(str(v)[:10])
    except (TypeError, ValueError):
        return today


def match(name: str, products: list[dict]) -> dict | None:
    """The product meant by a spoken name: a close spelling ("Atta 10kg"), or the only product
    whose name contains the word said ("atta" → "Atta 10 kg"; not if two products contain it)."""
    if (p := shop.match_product(name, products, cutoff=0.8)):  # strict: "Surf" must not become "Sugar"
        return p
    said = normalize_name(name).lower()
    words = set(re.findall(r"\w+", said))
    if not words:
        return None
    hits = [p for p in products if words <= set(re.findall(r"\w+", normalize_name(p["name"]).lower()))]
    return hits[0] if len(hits) == 1 else None


def resolve(tx: dict, products: list[dict], today: date) -> dict:
    """Clean one transaction and match its items to the shop's products (prices from the list)."""
    kind = tx.get("kind") if tx.get("kind") in KINDS else "sale"
    out = {"kind": kind, "date": _day(tx.get("date"), today).isoformat(),
           "customer": (tx.get("customer") or "").strip() or None, "phone": tx.get("phone") or None,
           "supplier": (tx.get("supplier") or "").strip() or None,
           "category": tx.get("category") if tx.get("category") in biz.EXPENSE_CATEGORIES else None,
           "amount": _num(tx.get("amount")) or None, "paid_now": tx.get("paid_now"),
           "method": tx.get("method") if tx.get("method") in biz.PAY_METHODS else None,
           "discount": _num(tx.get("discount")), "due_date": tx.get("due_date"),
           "note": tx.get("note") or None, "confidence": _num(tx.get("confidence")) or 0.8}
    items = []
    for i in tx.get("items") or []:
        name, qty = str(i.get("name") or "").strip(), _num(i.get("qty")) or 1.0
        if not name:
            continue
        p = match(name, products)
        cost_side = kind == "purchase"
        said = _num(i.get("price"))
        listed = _num(p.get("cost_price" if cost_side else "sale_price")) if p else 0.0
        items.append({"product_id": p["id"] if p else None, "name": p["name"] if p else name.title(),
                      "qty": qty, "price": said or listed, "cost": _num(p.get("cost_price")) if p else 0.0,
                      "matched": bool(p), "price_said": bool(said)})
    out["items"] = items
    if kind in ("sale", "order", "purchase") and not out["amount"]:
        out["amount"] = round(sum(i["qty"] * i["price"] for i in items) - out["discount"], 2)
    if kind == "expense" and not out["category"]:
        out["category"] = "Other"
    if kind == "order" and not out["due_date"]:
        out["due_date"] = (today + timedelta(days=7)).isoformat()
    return out


def problems(tx: dict) -> list[str]:
    """What must be fixed before saving (empty list = ready)."""
    k, out = tx["kind"], []
    total = _num(tx.get("amount"))
    if k in ("sale", "purchase", "order"):
        if not tx.get("items"):
            out.append("Add at least one item.")
        elif any(_num(i.get("price")) <= 0 for i in tx["items"]):
            out.append("Some items have no price.")
    if k in ("udhaar", "payment", "expense", "supplier_payment") and total <= 0:
        out.append("Write the amount.")
    if k in ("udhaar", "payment", "order") and not tx.get("customer"):
        out.append("Write the customer's name.")
    if k == "sale" and paid_amount(tx) < total and not tx.get("customer"):
        out.append("Write the customer's name: part of the bill goes on udhaar.")
    if k in ("purchase", "supplier_payment") and not tx.get("supplier"):
        out.append("Write the supplier's name.")
    return out


def paid_amount(tx: dict) -> float:
    """Money received now for a sale (or paid now for a purchase/order)."""
    total = _num(tx.get("amount"))
    if tx.get("method") == "udhaar":
        return 0.0
    if tx.get("paid_now") is None:
        return total if tx["kind"] == "sale" else 0.0
    return min(max(_num(tx.get("paid_now")), 0.0), total)


def summary(tx: dict) -> str:
    """One line for the list: '🧾 Sale · Aslam · Sugar ×2, Atta 10 kg ×1 · Rs 1,680 (Rs 500 paid)'."""
    k = tx["kind"]
    who = tx.get("customer") or tx.get("supplier") or tx.get("category") or ""
    items = shop.items_text(tx.get("items") or [])
    money = shop.rs(_num(tx.get("amount")))
    extra = ""
    if k in ("sale", "purchase", "order"):
        paid = paid_amount(tx)
        extra = f" ({shop.rs(paid)} paid)" if paid < _num(tx.get("amount")) else ""
    return " · ".join(x for x in (KIND_LABELS[k], who, items, money + extra) if x)


# ---------------------------------------------------------------- save
def save(shop_id: str, tx: dict, *, shop_kind: str = "kiryana", existing_orders: list[dict] | None = None) -> dict:
    """Record one checked transaction with the shop's own rules. Returns what was saved."""
    if (bad := problems(tx)):
        raise ValueError(bad[0])
    k, day = tx["kind"], _day(tx.get("date"), date.today())
    total, method = _num(tx.get("amount")), tx.get("method")
    who, phone, note = tx.get("customer"), tx.get("phone"), tx.get("note")

    if k == "sale":
        items = [{"product_id": i.get("product_id"), "name": i["name"], "qty": _num(i["qty"]),
                  "price": _num(i["price"]), "cost": _num(i.get("cost"))} for i in tx["items"]]
        paid = paid_amount(tx)
        sale = shop.record_sale(shop_id, items, day=day, customer=who, phone=phone,
                                discount=_num(tx.get("discount")), paid=paid,
                                method=method if method in biz.PAY_METHODS else ("cash" if paid else "udhaar"),
                                note=note)
        return {"kind": k, "sale": sale}
    if k in ("udhaar", "payment"):
        S.add_entries([{"customer_name": who, "phone": phone, "date": day.isoformat(),
                        "entry_type": "credit" if k == "udhaar" else "payment", "amount": total,
                        "items": note, "source": "voice", "confidence": 1.0}], shop_id)
        return {"kind": k}
    if k == "expense":
        S.insert("expenses", {"date": day, "category": tx.get("category") or "Other", "amount": total,
                              "method": method if method in MONEY_METHODS else "cash", "note": note}, shop_id)
        return {"kind": k}
    if k == "supplier_payment":
        S.insert("supplier_txns", {"supplier": tx["supplier"], "date": day, "kind": "payment",
                                   "amount": total, "note": note or method}, shop_id)
        return {"kind": k}
    if k == "purchase":
        sup = tx["supplier"]
        loose = []
        for i in tx["items"]:
            if i.get("product_id"):  # stock up; the cost goes on the supplier's account
                shop.stock_in(shop_id, int(i["product_id"]), _num(i["qty"]), day=day,
                              unit_cost=_num(i["price"]) or None, supplier=sup, note=note)
            else:
                loose.append(i)
        if loose:  # not in the product list: still owed to the supplier
            S.insert("supplier_txns", {"supplier": sup, "date": day, "kind": "purchase",
                                       "amount": round(sum(_num(i["qty"]) * _num(i["price"]) for i in loose), 2),
                                       "items": shop.items_text(loose), "note": note}, shop_id)
        paid = paid_amount(tx)
        if paid > 0:
            S.insert("supplier_txns", {"supplier": sup, "date": day, "kind": "payment", "amount": paid,
                                       "note": note or method}, shop_id)
        _remember_supplier(shop_id, sup)
        return {"kind": k, "not_in_stock_list": [i["name"] for i in loose]}
    if k == "order":
        items = [{"name": i["name"], "qty": _num(i["qty"]), "price": _num(i["price"])} for i in tx["items"]]
        order = shop.create_order(shop_id, customer=who, phone=phone,
                                  kind="stitching" if shop_kind == "tailor" else
                                  "dry_cleaning" if shop_kind == "dry_cleaner" else "order",
                                  items=items, received=day, due=_day(tx.get("due_date"), day + timedelta(days=7)),
                                  advance=paid_amount(tx), notes=note, existing=existing_orders)
        return {"kind": k, "order": order}
    raise ValueError(f"Unknown kind: {k}")


def _remember_supplier(shop_id: str, name: str) -> None:
    key = normalize_name(name)
    if not any(normalize_name(s["name"]) == key for s in S.rows("suppliers", shop_id)):
        S.insert("suppliers", {"name": name.strip()}, shop_id)
