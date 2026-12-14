"""Say-any-transaction: what Gemini returns is matched to products, checked and saved with the shop's rules.

Gemini itself is not called here: the tests feed in the JSON it would return.
Runs on SQLite, and on Postgres too when TEST_DATABASE_URL points at a disposable database.
"""
from datetime import date

from khata import shop, storage, transactions as tx
from khata.ledger import customer_summary

from .test_shop import SHOP, T, _atta, db  # noqa: F401  (db is a fixture)


def _sugar():
    return storage.insert("products", {"name": "Sugar", "kind": "product", "unit": "kg", "sale_price": 165,
                                       "cost_price": 150, "stock": 40, "reorder_level": 15, "track_stock": 1,
                                       "active": 1}, SHOP)


def _products():
    return storage.rows("products", SHOP)


def test_resolve_matches_products_and_fills_prices(db):
    _atta(), _sugar()
    raw = {"kind": "sale", "customer": "Aslam", "items": [{"name": "sugar", "qty": 2},
                                                          {"name": "Atta 10kg", "qty": 1, "price": 1300},
                                                          {"name": "Surf", "qty": 1, "price": 450}],
           "paid_now": 500, "method": "cash"}
    t = tx.resolve(raw, _products(), T)
    names = [(i["name"], i["matched"], i["price"]) for i in t["items"]]
    assert names == [("Sugar", True, 165), ("Atta 10 kg", True, 1300), ("Surf", False, 450)]
    assert t["amount"] == 2 * 165 + 1300 + 450 and t["date"] == T.isoformat()
    assert tx.problems(t) == []
    assert "Aslam" in tx.summary(t) and "paid" in tx.summary(t)


def test_problems_block_bad_transactions(db):
    assert tx.problems(tx.resolve({"kind": "udhaar", "amount": 500}, [], T)) == ["Write the customer's name."]
    assert tx.problems(tx.resolve({"kind": "expense"}, [], T)) == ["Write the amount."]
    part_paid = tx.resolve({"kind": "sale", "items": [{"name": "X", "qty": 1, "price": 100}], "paid_now": 40}, [], T)
    assert "udhaar" in tx.problems(part_paid)[0]          # no name, so the rest can't go on udhaar
    assert tx.problems(tx.resolve({"kind": "purchase", "items": [{"name": "X", "qty": 1, "price": 9}]}, [], T)) \
        == ["Write the supplier's name."]


def test_saving_each_kind_follows_the_shop_rules(db):
    atta, sugar = _atta(), _sugar()
    said = [
        {"kind": "sale", "customer": "Aslam", "items": [{"name": "Sugar", "qty": 2}, {"name": "Atta 10 kg", "qty": 1}],
         "paid_now": 500, "method": "cash"},
        {"kind": "udhaar", "customer": "Bilal", "amount": 300},
        {"kind": "payment", "customer": "Aslam", "amount": 200, "method": "jazzcash"},
        {"kind": "expense", "category": "Electricity", "amount": 4500, "method": "cash"},
        {"kind": "purchase", "supplier": "Rehman Traders", "items": [{"name": "Atta", "qty": 10, "price": 1200},
                                                                    {"name": "Matchbox", "qty": 20, "price": 5}],
         "paid_now": 5000},
        {"kind": "supplier_payment", "supplier": "Rehman Traders", "amount": 1000},
    ]
    for raw in said:
        tx.save(SHOP, tx.resolve(raw, _products(), T))

    # the bill: stock down, unpaid part in Aslam's khata
    sale = storage.rows("sales", SHOP)[0]
    assert sale["total"] == 2 * 165 + 1350 and sale["paid"] == 500
    assert storage.get("products", sugar, SHOP)["stock"] == 38
    owed = customer_summary(storage.all_entries(SHOP), today=T).set_index("customer").outstanding
    assert owed["Aslam"] == sale["total"] - 500 - 200 and owed["Bilal"] == 300
    # the expense
    assert [(e["category"], e["amount"]) for e in storage.rows("expenses", SHOP)] == [("Electricity", 4500)]
    # the purchase: atta stock up 12 - 1 + 10, new cost; matchbox only on the supplier's account
    p = storage.get("products", atta, SHOP)
    assert p["stock"] == 21 and p["cost_price"] == 1200
    bal = shop.supplier_balances(storage.rows("suppliers", SHOP), storage.rows("supplier_txns", SHOP))
    assert bal.set_index("supplier").loc["Rehman Traders", "balance"] == 10 * 1200 + 20 * 5 - 5000 - 1000
    assert [s["name"] for s in storage.rows("suppliers", SHOP)] == ["Rehman Traders"]


def test_order_by_voice(db):
    t = tx.resolve({"kind": "order", "customer": "Kamran", "items": [{"name": "Suit stitching", "qty": 1,
                                                                      "price": 1800}], "paid_now": 500}, [], T)
    assert t["due_date"] == date(2026, 12, 13).isoformat()   # a week by default
    o = tx.save(SHOP, t, shop_kind="tailor")["order"]
    assert o["advance"] == 500 and o["total"] == 1800 and o["kind"] == "stitching"


def test_rules_without_ai_read_udhaar_payments_and_expenses():
    out = tx.understand_rules("Aslam ko 500 ka udhaar, Bilal ne 300 diye, bijli ka bill 4500", T)["transactions"]
    assert [(x["kind"], x.get("customer") or x.get("category"), x["amount"]) for x in out] == [
        ("udhaar", "Aslam", 500), ("payment", "Bilal", 300), ("expense", "Electricity", 4500)]
