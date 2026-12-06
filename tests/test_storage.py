"""Storage works the same on SQLite (laptop) and Postgres (Neon).

Postgres tests run only when TEST_DATABASE_URL points at a disposable database.
"""
import os
import sqlite3

import pytest

from khata import storage

ROWS = [
    dict(customer_name="Aslam bhai", entry_type="credit", amount=2450, date="2026-08-14",
         phone="0300-1234567", items="aata", confidence=0.9),
    dict(customer_name="Aslam bhai", entry_type="payment", amount=1000.0, date="2026-13-45"),  # OCR slip
    dict(customer_name="Zainab", entry_type="credit", amount=float("nan"), date=None),
]


@pytest.fixture(params=["sqlite", "postgres"])
def store(request, tmp_path, monkeypatch):
    if request.param == "sqlite":
        monkeypatch.delenv("DATABASE_URL", raising=False)
        monkeypatch.setattr(storage, "DB_PATH", tmp_path / "t.db")
    else:
        url = os.environ.get("TEST_DATABASE_URL")
        if not url:
            pytest.skip("no TEST_DATABASE_URL")
        monkeypatch.setenv("DATABASE_URL", url)
        monkeypatch.setattr(storage, "_pg_ready", False)
        storage.clear("shop_a"); storage.clear("shop_b")
    return request.param


def test_shops_are_separate_and_dates_cleaned(store, tmp_path, monkeypatch):
    if store == "sqlite":  # _sqlite's default arg was bound at import; point it at the temp file
        orig = storage._sqlite
        monkeypatch.setattr(storage, "_sqlite", lambda path=tmp_path / "t.db": orig(path))
    rows = [r for r in ROWS if r["amount"] == r["amount"]]  # NaN amount is rejected by the app first
    assert storage.add_entries(rows, "shop_a") == 2
    storage.add_entries([dict(customer_name="Other", entry_type="credit", amount=5)], "shop_b")

    a = storage.all_entries("shop_a")
    assert [r["customer_name"] for r in a] == ["Aslam bhai", "Aslam bhai"]
    assert a[0]["date"] == "2026-08-14" and a[0]["amount"] == 2450
    assert a[1]["date"] is None            # impossible date stored as empty, not an error
    assert storage.all_entries("shop_b")[0]["customer_name"] == "Other"

    storage.clear("shop_a")
    assert storage.all_entries("shop_a") == []
    assert len(storage.all_entries("shop_b")) == 1
    assert storage.check_connection()


def test_old_sqlite_file_gets_shop_column(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    db = tmp_path / "old.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE entries (id INTEGER PRIMARY KEY AUTOINCREMENT, customer_name TEXT NOT NULL, "
                "phone TEXT, date TEXT, entry_type TEXT NOT NULL, amount REAL NOT NULL, items TEXT, "
                "raw_text TEXT, confidence REAL, source TEXT, created_at TEXT)")
    con.execute("INSERT INTO entries (customer_name, entry_type, amount) VALUES ('Bilal','credit',950)")
    con.commit(); con.close()
    orig = storage._sqlite
    monkeypatch.setattr(storage, "_sqlite", lambda path=db: orig(path))
    assert storage.all_entries("local")[0]["customer_name"] == "Bilal"


def test_accuracy_log(store, tmp_path, monkeypatch):
    if store == "sqlite":
        orig = storage._sqlite
        monkeypatch.setattr(storage, "_sqlite", lambda path=tmp_path / "t.db": orig(path))
    else:
        storage.clear_reads("shop_a"); storage.clear_reads("shop_b")
    from khata import metrics
    ai = [dict(customer_name="اسلم (Aslam)", amount=500, entry_type="credit", date="2026-11-01")]
    saved = [dict(customer_name="Aslam", amount=500.0, entry_type="credit", date="2026-11-01",
                  confidence=float("nan"))]
    storage.log_read({"page_label": "p1", "model": "m", "mode": "fast", "seconds": 12.5,
                      **metrics.compare(ai, saved), "ai_entries": ai, "saved_entries": saved}, "shop_a")
    got = storage.all_reads("shop_a")
    assert len(got) == 1 and got[0]["lines_perfect"] == 1 and "اسلم" in got[0]["ai_entries"]
    assert storage.all_reads("shop_b") == []
    storage.clear_reads("shop_a")
    assert storage.all_reads("shop_a") == []


def test_settings_and_multi_shop(store, tmp_path, monkeypatch):
    if store == "sqlite":
        orig = storage._sqlite
        monkeypatch.setattr(storage, "_sqlite", lambda path=tmp_path / "t.db": orig(path))
    storage.set_setting("shop_a", "owner_phone", "0300-1")
    storage.set_setting("shop_a", "owner_phone", "0300-2")  # update, not duplicate
    assert storage.get_setting("shop_a", "owner_phone") == "0300-2"
    assert storage.get_setting("shop_b", "owner_phone", "none") == "none"
    storage.add_entries([dict(customer_name="A", entry_type="credit", amount=1, date="2026-01-01")], "shop_a")
    storage.add_entries([dict(customer_name="B", entry_type="credit", amount=2, date="2026-01-01")], "shop_b")
    both = storage.entries_for_shops(["shop_a", "shop_b"])
    assert {r["shop_id"] for r in both} == {"shop_a", "shop_b"}
    assert {r["shop_id"] for r in storage.entries_for_shops(["shop_b"])} == {"shop_b"}
    assert storage.entries_for_shops([]) == []
