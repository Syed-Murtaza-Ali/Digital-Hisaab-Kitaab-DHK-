"""Shop records (stock, bills, orders, suppliers, expenses) and the rules that link them to the khata.

Runs on SQLite, and on Postgres too when TEST_DATABASE_URL points at a disposable database.
"""
import os
from datetime import date, timedelta

import pytest

from khata import biz, insights, shop, storage
from khata.ledger import customer_summary

T = date(2026, 12, 6)
SHOP = "test_shop"


@pytest.fixture(params=["sqlite", "postgres"])
def db(request, tmp_path, monkeypatch):
    if request.param == "sqlite":
        monkeypatch.delenv("DATABASE_URL", raising=False)
        monkeypatch.setattr(storage, "DB_PATH", tmp_path / "t.db")
    else:
        url = os.environ.get("TEST_DATABASE_URL")
        if not url:
            pytest.skip("no TEST_DATABASE_URL")
        monkeypatch.setenv("DATABASE_URL", url)
        monkeypatch.setattr(storage, "_pg_ready", False)
    storage.clear_shop(SHOP)
    storage.clear_shop("other")
    yield request.param
    storage.clear_shop(SHOP)
    storage.clear_shop("other")


def _atta():
    return storage.insert("products", {"name": "Atta 10 kg", "kind": "product", "unit": "pack", "sale_price": 1350,
                                       "cost_price": 1230, "stock": 12, "reorder_level": 4, "track_stock": 1,
                                       "active": 1}, SHOP)


def test_crud_json_and_shops_apart(db):
    pid = _atta()
    storage.insert("products", {"name": "Not mine", "stock": 1}, "other")
    assert [p["name"] for p in storage.rows("products", SHOP)] == ["Atta 10 kg"]
    storage.update("products", pid, {"stock": 9}, SHOP)
    storage.update("products", pid, {"stock": 0}, "other")  # wrong shop: no effect
    assert storage.get("products", pid, SHOP)["stock"] == 9
    oid = storage.insert("orders", {"order_no": 1001, "customer": "Kamran", "items": [{"name": "Suit", "qty": 1}],
                                    "measurements": {"chest": 40}, "due": "2026-12-10"}, SHOP)
    o = storage.get("orders", oid, SHOP)
    assert o["items"][0]["name"] == "Suit" and o["measurements"] == {"chest": 40} and o["due"] == "2026-12-10"
    assert storage.insert_many("expenses", [{"category": "Rent", "amount": 100, "date": T},
                                            {"category": "Gas", "amount": 50, "date": T, "note": "x"}], SHOP) == 2
    assert sorted(x["amount"] for x in storage.rows("expenses", SHOP)) == [50, 100]
    storage.delete("orders", oid, SHOP)
    assert storage.rows("orders", SHOP) == []


def test_sale_lowers_stock_and_puts_unpaid_part_on_udhaar(db):
    pid = _atta()
    items = [{"product_id": pid, "name": "Atta 10 kg", "qty": 2, "price": 1350, "cost": 1230}]
    sale = shop.record_sale(SHOP, items, day=T, customer="Aslam bhai", discount=100, paid=1000)
    assert sale["total"] == 2600 and sale["cost"] == 2460 and sale["on_credit"] == 1600
    assert storage.get("products", pid, SHOP)["stock"] == 10
    [e] = storage.all_entries(SHOP)
    assert (e["customer_name"], e["entry_type"], e["amount"], e["source"]) == ("Aslam bhai", "credit", 1600, "sale")

    shop.cancel_sale(SHOP, sale, day=T)  # stock back, udhaar cancelled by a matching payment line
    assert storage.get("products", pid, SHOP)["stock"] == 12
    assert customer_summary(storage.all_entries(SHOP), T).outstanding.sum() == 0
    assert storage.rows("sales", SHOP) == []


def test_sale_rules(db):
    items = [{"name": "Eggs", "qty": 1, "price": 360}]
    with pytest.raises(ValueError):  # udhaar needs a name
        shop.record_sale(SHOP, items, day=T, paid=0)
    s = shop.record_sale(SHOP, items, day=T, customer="Bilal", method="udhaar", paid=360)
    assert s["paid"] == 0 and s["on_credit"] == 360  # method udhaar wins
    s = shop.record_sale(SHOP, items, day=T, discount=1000)  # discount can't exceed the bill
    assert s["total"] == 0


def test_stock_in_low_stock_and_supplier_balance(db):
    pid = _atta()
    storage.update("products", pid, {"stock": 3}, SHOP)
    assert [p["name"] for p in shop.low_stock(storage.rows("products", SHOP))] == ["Atta 10 kg"]
    assert shop.suggest_qty(storage.get("products", pid, SHOP)) == 5  # up to 2 x reorder level
    shop.stock_in(SHOP, pid, 10, day=T, unit_cost=1240, supplier="Haji Wholesale")
    p = storage.get("products", pid, SHOP)
    assert p["stock"] == 13 and p["cost_price"] == 1240 and not shop.low_stock([p])
    storage.insert("supplier_txns", {"supplier": "Haji Wholesale", "kind": "payment", "amount": 4000, "date": T}, SHOP)
    bal = shop.supplier_balances([{"name": "Haji Wholesale", "phone": None}], storage.rows("supplier_txns", SHOP))
    assert bal.loc[0, "balance"] == 12400 - 4000
    moves = storage.rows("stock_moves", SHOP)
    assert [m["kind"] for m in moves] == ["purchase"] and moves[0]["qty"] == 10


def test_order_life_cycle(db):
    items = [{"name": "Gents shalwar kameez", "qty": 2, "price": 1800}]
    o = shop.create_order(SHOP, customer="Kamran", phone="03211234567", kind="stitching", items=items, received=T,
                          due=T + timedelta(days=7), advance=1000, measurements={"chest": 40}, existing=[])
    assert o["order_no"] == 1001 and o["total"] == 3600 and shop.order_balance(o) == 2600
    assert shop.next_order_no(storage.rows("orders", SHOP)) == 1002
    alerts = shop.order_alerts(storage.rows("orders", SHOP), T + timedelta(days=8))
    assert len(alerts["late"]) == 1
    left = shop.deliver_order(SHOP, o, paid_now=2000, day=T + timedelta(days=7))
    assert left == 600
    saved = storage.get("orders", o["id"], SHOP)
    assert saved["status"] == "delivered" and saved["paid_on_delivery"] == 2000
    [e] = storage.all_entries(SHOP)
    assert e["amount"] == 600 and e["source"] == "order" and "Order #1001" in e["items"]
    msg = shop.order_ready_message(o, "Madina Tailors", "ur")
    assert "#1001" in msg and "Rs 2,600" in msg


def test_profit_and_cash_book():
    sales = [{"id": 1, "date": "2026-12-05", "total": 1000, "cost": 800, "paid": 1000, "method": "cash"},
             {"id": 2, "date": "2026-12-06", "total": 500, "cost": 400, "paid": 200, "method": "jazzcash",
              "customer": "Aslam"},
             {"id": 3, "date": "2026-11-01", "total": 9999, "cost": 1, "paid": 9999}]  # outside the period
    orders = [{"order_no": 1001, "customer": "K", "status": "delivered", "total": 3000, "advance": 1000,
               "paid_on_delivery": 2000, "received": "2026-12-01", "delivered_on": "2026-12-06"},
              {"order_no": 1002, "customer": "K", "status": "in_progress", "total": 5000, "advance": 500,
               "received": "2026-12-06"}]
    expenses = [{"date": "2026-12-02", "category": "Rent", "amount": 1500},
                {"date": "2026-12-03", "category": "Home (owner)", "amount": 700}]
    entries = [{"date": "2026-12-06", "entry_type": "payment", "amount": 300, "customer_name": "Bilal"}]
    txns = [{"date": "2026-12-04", "kind": "payment", "amount": 250, "supplier": "Haji"},
            {"date": "2026-12-04", "kind": "purchase", "amount": 9000, "supplier": "Haji"}]
    start, end = date(2026, 12, 1), T
    pl = shop.profit_loss(sales=sales, orders=orders, expenses=expenses, start=start, end=end)
    assert pl["revenue"] == 1500 + 3000 and pl["cogs"] == 1200 and pl["gross"] == 3300
    assert pl["expenses"] == 1500 and pl["net"] == 1800 and pl["drawings"] == 700  # home money is not an expense
    book = shop.cash_book(entries=entries, sales=sales, orders=orders, expenses=expenses, supplier_txns=txns,
                          start=start, end=end)
    assert book["in"].sum() == 1000 + 200 + 1000 + 2000 + 500 + 300  # bills, advances, delivery, udhaar paid
    assert book["out"].sum() == 1500 + 700 + 250                    # purchases on credit are not cash out
    daily = shop.daily_revenue(sales, orders, T, 3)
    assert list(daily.revenue) == [0, 1000, 3500]
    top = shop.top_products([{"date": "2026-12-06", "items": [{"name": "Tea", "qty": 2, "price": 950, "cost": 830}]}],
                            start, end)
    assert top.loc[0, "revenue"] == 1900 and top.loc[0, "profit"] == 240


def test_customer_directory_merges_spellings_and_rename(db):
    storage.insert("customers", {"name": "Aslam bhai", "phone": "03001234567"}, SHOP)
    storage.add_entries([{"customer_name": "Aslam", "entry_type": "credit", "amount": 500, "date": "2026-12-01"}],
                        SHOP)
    storage.insert("sales", {"date": T, "customer": "aslam", "total": 700, "items": []}, SHOP)
    d = shop.customer_directory(customers=storage.rows("customers", SHOP), entries=storage.all_entries(SHOP),
                                sales=storage.rows("sales", SHOP), orders=[], today=T)
    assert len(d) == 1
    row = d.iloc[0]
    assert row.customer == "Aslam bhai" and row.phone == "03001234567" and row.outstanding == 500 and row.spent == 700
    assert storage.rename_customer("Aslam", "Aslam bhai", SHOP) == 1
    assert {e["customer_name"] for e in storage.all_entries(SHOP)} == {"Aslam bhai"}


def test_demo_data_for_every_shop_type(db):
    for kind in biz.BUSINESS_TYPES:
        shop.load_demo(SHOP, kind, T)
        assert storage.rows("products", SHOP) and storage.rows("expenses", SHOP)
        if kind in ("tailor", "dry_cleaner"):
            orders = storage.rows("orders", SHOP)
            assert orders and not storage.rows("sales", SHOP)
            assert any(o["status"] == "delivered" for o in orders) and shop.order_alerts(orders, T)["late"]
        else:
            assert storage.rows("sales", SHOP) and shop.low_stock(storage.rows("products", SHOP))
        pl = shop.profit_loss(sales=storage.rows("sales", SHOP), orders=storage.rows("orders", SHOP),
                              expenses=storage.rows("expenses", SHOP), start=T - timedelta(days=29), end=T)
        assert pl["net"] > 0, kind  # a believable demo shop makes money over a month


def test_presets_and_modules():
    for kind in biz.BUSINESS_TYPES:
        presets = biz.preset_products(kind)
        assert presets and all(p["sale_price"] >= p["cost_price"] for p in presets)
        assert all(m in biz.MODULES for m in biz.modules_for(kind))
    assert biz.modules_for("tailor", "orders,bogus") == ["orders"]
    assert "orders" in biz.modules_for("dry_cleaner") and "sales" in biz.modules_for("kiryana")


def test_messages_and_daily_summary_extra():
    sale = {"id": 7, "date": "2026-12-06", "customer": "Aslam", "items": [{"name": "Sugar", "qty": 2, "price": 165}],
            "discount": 0, "total": 330, "paid": 100}
    r = shop.sale_receipt(sale, "Madina Store", "en")
    assert "Bill #7" in r and "Rs 330" in r and "Added to udhaar: Rs 230" in r
    msg = shop.reorder_message("Haji", [{"name": "Salt", "stock": 1, "reorder_level": 5, "unit": "pack"}], "Madina",
                               "en")
    assert "Salt: 9 pack" in msg
    m = shop.measurements_text({"chest": 40, "pauncha": 9}, "ur")
    assert "چھاتی: 40" in m and "پائنچہ: 9" in m
    text = insights.daily_summary([], customer_summary([], T), T, "Madina", "en",
                                  extra={"sales": 5000, "sales_n": 12, "cash_in": 4200, "low_stock": 2})
    assert "Sales today: Rs 5,000 (12 bills)" in text and "Running low: 2 items" in text
    assert "Expenses" not in text  # only figures given are shown


def test_match_product():
    products = [{"name": "Atta 10 kg"}, {"name": "Cooking oil 1 L"}]
    assert shop.match_product("ATTA 10KG", products)["name"] == "Atta 10 kg"
    assert shop.match_product("Surf Excel", products) is None


def test_distributor_overview_sales_stock_udhaar_profit(db):
    shop.load_demo_network(T)
    ids = list(shop.DEMO_NETWORK)
    data = {sid: {"entries": storage.entries_for_shops([sid]),
                  **{tb: storage.rows_for_shops(tb, [sid]) for tb in ("sales", "orders", "expenses", "products",
                                                                     "supplier_txns")}} for sid in ids}
    assert all(r["shop_id"] == "demo_city" for r in storage.rows_for_shops("sales", ["demo_city"]))
    assert storage.rows_for_shops("sales", []) == []
    net = shop.network_overview(data, T, insights.DEMO_SHOPS)
    assert len(net) == 5 and net.shop.is_unique
    assert (net.sales_30d > 0).all() and (net.stock_value > 0).all() and (net.outstanding > 0).all()
    assert set(net.health) == {"High", "Medium", "Low"}  # the demo shows every kind of shop
    falling = net.set_index("shop_id").loc["demo_bismillah"]
    assert falling.sales_change < -0.25 and falling.health == "High"
    assert any(code == "sales_down" for code, _ in falling.reasons)
    # totals only: no customer names, phone numbers or bills leave the shops
    flat = net.to_csv()
    for e in storage.entries_for_shops(ids):
        assert e["customer_name"] not in flat
    for sid in ids:
        storage.clear_shop(sid)


def test_network_overview_handles_udhaar_only_shops():
    entries = [{"customer_name": "A", "entry_type": "credit", "amount": 500, "date": "2026-08-01"}]
    net = shop.network_overview({"s1": {"entries": entries}}, T)
    r = net.iloc[0]
    assert not r.uses_sales and r.sales_30d == 0 and r.outstanding == 500 and r.health == "High"
