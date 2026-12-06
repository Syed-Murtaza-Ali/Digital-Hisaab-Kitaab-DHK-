"""Ledger storage.

- Online (Streamlit Cloud): Neon Postgres, chosen when DATABASE_URL is set.
- On your laptop: a local SQLite file (khatalens.db), no setup needed.

Every row carries a shop_id, so several shops can share one database without
seeing each other's customers.
"""
from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "khatalens.db"
DEFAULT_SHOP = "local"

COLUMNS = ["customer_name", "phone", "date", "entry_type", "amount",
           "items", "raw_text", "confidence", "source"]

PG_SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
    id            BIGSERIAL PRIMARY KEY,
    shop_id       TEXT NOT NULL DEFAULT 'local',
    customer_name TEXT NOT NULL,
    phone         TEXT,
    date          DATE,
    entry_type    TEXT NOT NULL CHECK (entry_type IN ('credit', 'payment')),
    amount        DOUBLE PRECISION NOT NULL CHECK (amount >= 0),
    items         TEXT,
    raw_text      TEXT,
    confidence    REAL,
    source        TEXT,
    created_at    TIMESTAMPTZ DEFAULT now()
);
CREATE INDEX IF NOT EXISTS entries_shop_idx ON entries (shop_id, date);
CREATE TABLE IF NOT EXISTS reads (
    id            BIGSERIAL PRIMARY KEY,
    shop_id       TEXT NOT NULL DEFAULT 'local',
    created_at    TIMESTAMPTZ DEFAULT now(),
    page_label    TEXT, file_kind TEXT, model TEXT, mode TEXT,
    seconds DOUBLE PRECISION, page_language TEXT,
    truth_lines INTEGER, ai_lines INTEGER, lines_found INTEGER,
    lines_missed INTEGER, lines_extra INTEGER, lines_perfect INTEGER,
    name_ok INTEGER, amount_ok INTEGER, type_ok INTEGER, date_ok INTEGER,
    ai_entries TEXT, saved_entries TEXT
);
CREATE INDEX IF NOT EXISTS reads_shop_idx ON reads (shop_id, created_at);
CREATE TABLE IF NOT EXISTS settings (
    shop_id TEXT NOT NULL, key TEXT NOT NULL, value TEXT,
    PRIMARY KEY (shop_id, key)
);
"""

SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_id TEXT NOT NULL DEFAULT 'local',
    customer_name TEXT NOT NULL, phone TEXT, date TEXT,
    entry_type TEXT NOT NULL CHECK (entry_type IN ('credit','payment')),
    amount REAL NOT NULL, items TEXT, raw_text TEXT,
    confidence REAL, source TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS reads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_id TEXT NOT NULL DEFAULT 'local',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    page_label TEXT, file_kind TEXT, model TEXT, mode TEXT,
    seconds REAL, page_language TEXT,
    truth_lines INTEGER, ai_lines INTEGER, lines_found INTEGER,
    lines_missed INTEGER, lines_extra INTEGER, lines_perfect INTEGER,
    name_ok INTEGER, amount_ok INTEGER, type_ok INTEGER, date_ok INTEGER,
    ai_entries TEXT, saved_entries TEXT);
CREATE TABLE IF NOT EXISTS settings (
    shop_id TEXT NOT NULL, key TEXT NOT NULL, value TEXT,
    PRIMARY KEY (shop_id, key));
"""

READ_COLUMNS = ["page_label", "file_kind", "model", "mode", "seconds", "page_language",
                "truth_lines", "ai_lines", "lines_found", "lines_missed", "lines_extra",
                "lines_perfect", "name_ok", "amount_ok", "type_ok", "date_ok",
                "ai_entries", "saved_entries"]


def database_url() -> str | None:
    return os.environ.get("DATABASE_URL") or None


def backend() -> str:
    return "postgres" if database_url() else "sqlite"


# ---------------------------------------------------------------- connections
_pg_ready = False


@contextmanager
def _pg():
    global _pg_ready
    import psycopg
    from psycopg.rows import dict_row

    # A fresh connection per operation: Neon suspends idle databases, so a long-lived
    # connection would go stale. Use Neon's "pooled" connection string for speed.
    with psycopg.connect(database_url(), row_factory=dict_row, connect_timeout=15) as con:
        if not _pg_ready:
            con.execute(PG_SCHEMA)
            _pg_ready = True
        yield con


@contextmanager
def _sqlite(path: Path | None = None):
    con = sqlite3.connect(path or DB_PATH)  # read DB_PATH at call time (tests point it elsewhere)
    con.row_factory = sqlite3.Row
    con.executescript(SQLITE_SCHEMA)
    cols = {r[1] for r in con.execute("PRAGMA table_info(entries)")}
    if "shop_id" not in cols:  # database from an older version of the app
        con.execute(f"ALTER TABLE entries ADD COLUMN shop_id TEXT NOT NULL DEFAULT '{DEFAULT_SHOP}'")
    try:
        with con:
            yield con
    finally:
        con.close()


# ---------------------------------------------------------------- helpers
def _clean(col: str, v):
    """NaN/NaT -> NULL; dates -> ISO text; impossible dates (OCR slips) -> NULL."""
    if v is None or (isinstance(v, float) and v != v):
        return None
    if col == "date":
        if isinstance(v, (date, datetime)):
            return v.isoformat()[:10]
        try:
            return date.fromisoformat(str(v)[:10]).isoformat()
        except ValueError:
            return None
    if col in ("amount", "confidence"):
        return float(v)
    return v


def _row(e: dict) -> tuple:
    return tuple(_clean(c, e.get(c)) for c in COLUMNS)


# ---------------------------------------------------------------- API
def add_entries(entries: list[dict], shop_id: str = DEFAULT_SHOP) -> int:
    rows = [(shop_id, *_row(e)) for e in entries]
    if not rows:
        return 0
    cols = "shop_id, " + ", ".join(COLUMNS)
    if backend() == "postgres":
        with _pg() as con, con.cursor() as cur:
            cur.executemany(f"INSERT INTO entries ({cols}) VALUES ({', '.join(['%s'] * (len(COLUMNS) + 1))})",
                            rows)
    else:
        with _sqlite() as con:
            con.executemany(f"INSERT INTO entries ({cols}) VALUES ({', '.join('?' * (len(COLUMNS) + 1))})",
                            rows)
    return len(rows)


def all_entries(shop_id: str = DEFAULT_SHOP) -> list[dict]:
    if backend() == "postgres":
        with _pg() as con:
            rows = con.execute(
                "SELECT * FROM entries WHERE shop_id = %s ORDER BY date NULLS LAST, id", (shop_id,)).fetchall()
        for r in rows:  # same shapes as SQLite: ISO date text
            if isinstance(r.get("date"), date):
                r["date"] = r["date"].isoformat()
            r.pop("created_at", None)
        return rows
    with _sqlite() as con:
        return [dict(r) for r in con.execute(
            "SELECT * FROM entries WHERE shop_id = ? ORDER BY date IS NULL, date, id", (shop_id,))]


def entries_for_shops(shop_ids: list[str] | None = None) -> list[dict]:
    """Entries of several shops (distributor view). None = every shop in the database."""
    if backend() == "postgres":
        with _pg() as con:
            if shop_ids is None:
                rows = con.execute("SELECT * FROM entries ORDER BY shop_id, date NULLS LAST, id").fetchall()
            else:
                rows = con.execute("SELECT * FROM entries WHERE shop_id = ANY(%s) "
                                   "ORDER BY shop_id, date NULLS LAST, id", (list(shop_ids),)).fetchall()
        for r in rows:
            if isinstance(r.get("date"), date):
                r["date"] = r["date"].isoformat()
            r["created_at"] = r["created_at"].isoformat() if r.get("created_at") else None
        return rows
    with _sqlite() as con:
        if shop_ids is None:
            cur = con.execute("SELECT * FROM entries ORDER BY shop_id, date IS NULL, date, id")
        else:
            marks = ",".join("?" * len(shop_ids)) or "''"
            cur = con.execute(f"SELECT * FROM entries WHERE shop_id IN ({marks}) "
                              "ORDER BY shop_id, date IS NULL, date, id", list(shop_ids))
        return [dict(r) for r in cur]


def clear(shop_id: str = DEFAULT_SHOP) -> None:
    if backend() == "postgres":
        with _pg() as con:
            con.execute("DELETE FROM entries WHERE shop_id = %s", (shop_id,))
    else:
        with _sqlite() as con:
            con.execute("DELETE FROM entries WHERE shop_id = ?", (shop_id,))


# ---------------------------------------------------------------- accuracy log
def _json(v):
    import json
    return json.dumps(v, ensure_ascii=False, default=str) if isinstance(v, (list, dict)) else v


def log_read(record: dict, shop_id: str = DEFAULT_SHOP) -> None:
    """One checked page: what the AI read vs. what the user saved, plus timing."""
    row = (shop_id, *[_json(_clean("x", record.get(c))) for c in READ_COLUMNS])
    cols = "shop_id, " + ", ".join(READ_COLUMNS)
    if backend() == "postgres":
        with _pg() as con:
            con.execute(f"INSERT INTO reads ({cols}) VALUES ({', '.join(['%s'] * len(row))})", row)
    else:
        with _sqlite() as con:
            con.execute(f"INSERT INTO reads ({cols}) VALUES ({', '.join('?' * len(row))})", row)


def all_reads(shop_id: str = DEFAULT_SHOP) -> list[dict]:
    if backend() == "postgres":
        with _pg() as con:
            rows = con.execute("SELECT * FROM reads WHERE shop_id = %s ORDER BY id", (shop_id,)).fetchall()
        for r in rows:
            r["created_at"] = r["created_at"].isoformat(sep=" ", timespec="seconds") if r.get("created_at") else None
        return rows
    with _sqlite() as con:
        return [dict(r) for r in con.execute("SELECT * FROM reads WHERE shop_id = ? ORDER BY id", (shop_id,))]


def clear_reads(shop_id: str = DEFAULT_SHOP) -> None:
    if backend() == "postgres":
        with _pg() as con:
            con.execute("DELETE FROM reads WHERE shop_id = %s", (shop_id,))
    else:
        with _sqlite() as con:
            con.execute("DELETE FROM reads WHERE shop_id = ?", (shop_id,))


# ---------------------------------------------------------------- per-shop settings
def get_setting(shop_id: str, key: str, default: str | None = None) -> str | None:
    if backend() == "postgres":
        with _pg() as con:
            row = con.execute("SELECT value FROM settings WHERE shop_id = %s AND key = %s",
                              (shop_id, key)).fetchone()
        return row["value"] if row else default
    with _sqlite() as con:
        row = con.execute("SELECT value FROM settings WHERE shop_id = ? AND key = ?", (shop_id, key)).fetchone()
    return row["value"] if row else default


def set_setting(shop_id: str, key: str, value: str | None) -> None:
    if backend() == "postgres":
        with _pg() as con:
            con.execute("INSERT INTO settings (shop_id, key, value) VALUES (%s, %s, %s) "
                        "ON CONFLICT (shop_id, key) DO UPDATE SET value = EXCLUDED.value", (shop_id, key, value))
    else:
        with _sqlite() as con:
            con.execute("INSERT INTO settings (shop_id, key, value) VALUES (?, ?, ?) "
                        "ON CONFLICT (shop_id, key) DO UPDATE SET value = excluded.value", (shop_id, key, value))


def check_connection() -> str:
    """Return a short status line, raising if the database can't be reached."""
    if backend() == "postgres":
        with _pg() as con:
            con.execute("SELECT 1")
        host = database_url().split("@")[-1].split("/")[0].split("?")[0]
        kind = "Neon Postgres" if "neon.tech" in host else "Postgres"
        return f"{kind} ({host.split('.')[0]}…)"
    with _sqlite():
        pass
    return "Local file (khatalens.db)"


# ================================================================ shop records
# Inventory, sales, expenses, customers, orders (tailor / dry cleaner) and suppliers.
# One small generic layer: each table is described once and works on SQLite and Postgres.
# Dates are kept as ISO text ("2026-12-06") so both databases behave the same; lists and
# dicts (sale items, measurements) are stored as JSON text.
NUM, INT, TEXT, JSON, DATE = "num", "int", "text", "json", "date"

TABLES: dict[str, dict[str, str]] = {
    "products": {"name": TEXT, "category": TEXT, "unit": TEXT, "kind": TEXT, "sale_price": NUM,
                 "cost_price": NUM, "stock": NUM, "reorder_level": NUM, "track_stock": INT,
                 "supplier": TEXT, "active": INT, "barcode": TEXT},
    "stock_moves": {"product_id": INT, "date": DATE, "qty": NUM, "kind": TEXT, "note": TEXT, "ref": TEXT},
    "sales": {"date": DATE, "customer": TEXT, "phone": TEXT, "items": JSON, "subtotal": NUM,
              "discount": NUM, "total": NUM, "paid": NUM, "method": TEXT, "cost": NUM, "note": TEXT},
    "expenses": {"date": DATE, "category": TEXT, "amount": NUM, "method": TEXT, "note": TEXT},
    "customers": {"name": TEXT, "phone": TEXT, "address": TEXT, "notes": TEXT, "measurements": JSON},
    "orders": {"order_no": INT, "customer": TEXT, "phone": TEXT, "kind": TEXT, "items": JSON,
               "received": DATE, "due": DATE, "status": TEXT, "total": NUM, "advance": NUM,
               "paid_on_delivery": NUM, "delivered_on": DATE, "notes": TEXT, "measurements": JSON},
    "suppliers": {"name": TEXT, "phone": TEXT, "company": TEXT, "notes": TEXT},
    "supplier_txns": {"supplier": TEXT, "date": DATE, "kind": TEXT, "amount": NUM, "items": TEXT,
                      "note": TEXT},
}
_SQL_TYPE = {"sqlite": {NUM: "REAL", INT: "INTEGER", TEXT: "TEXT", JSON: "TEXT", DATE: "TEXT"},
             "postgres": {NUM: "DOUBLE PRECISION", INT: "BIGINT", TEXT: "TEXT", JSON: "TEXT", DATE: "TEXT"}}


def _ddl(kind: str) -> str:
    out = []
    pk = "BIGSERIAL PRIMARY KEY" if kind == "postgres" else "INTEGER PRIMARY KEY AUTOINCREMENT"
    now = "now()" if kind == "postgres" else "CURRENT_TIMESTAMP"
    for name, cols in TABLES.items():
        body = ", ".join(f"{c} {_SQL_TYPE[kind][t]}" for c, t in cols.items())
        out.append(f"CREATE TABLE IF NOT EXISTS {name} (id {pk}, shop_id TEXT NOT NULL, {body}, "
                   f"created_at TEXT DEFAULT ({now}{'::text' if kind == 'postgres' else ''}));")
        out.append(f"CREATE INDEX IF NOT EXISTS {name}_shop_idx ON {name} (shop_id);")
    return "\n".join(out)


PG_SCHEMA += _ddl("postgres")
SQLITE_SCHEMA += _ddl("sqlite")


def _to_db(table: str, row: dict) -> dict:
    import json
    cols = TABLES[table]
    out = {}
    for c, v in row.items():
        if c not in cols:
            continue
        kind = cols[c]
        if v is None or (isinstance(v, float) and v != v):
            out[c] = None
        elif kind == JSON:
            out[c] = json.dumps(v, ensure_ascii=False, default=str)
        elif kind == DATE:
            out[c] = _clean("date", v)
        elif kind == NUM:
            out[c] = float(v)
        elif kind == INT:
            out[c] = int(v)
        else:
            out[c] = str(v)
    return out


def _from_db(table: str, row: dict) -> dict:
    import json
    r = dict(row)
    for c, kind in TABLES[table].items():
        if kind == JSON and isinstance(r.get(c), str):
            try:
                r[c] = json.loads(r[c])
            except ValueError:
                r[c] = None
    if r.get("created_at") is not None:
        r["created_at"] = str(r["created_at"])[:19]
    return r


def _sql(q: str) -> str:
    return q.replace("?", "%s") if backend() == "postgres" else q


def _run(q: str, params=(), fetch: str | None = None):
    """Run one statement on the current backend. fetch: None, 'all', 'one' or 'id'."""
    if backend() == "postgres":
        with _pg() as con:
            if fetch == "id":
                return con.execute(_sql(q) + " RETURNING id", params).fetchone()["id"]
            cur = con.execute(_sql(q), params)
            return cur.fetchall() if fetch == "all" else cur.fetchone() if fetch == "one" else None
    with _sqlite() as con:
        cur = con.execute(q, params)
        if fetch == "id":
            return cur.lastrowid
        if fetch == "all":
            return [dict(r) for r in cur]
        return (dict(r) if (r := cur.fetchone()) else None) if fetch == "one" else None


def insert(table: str, row: dict, shop_id: str = DEFAULT_SHOP) -> int:
    data = _to_db(table, row)
    cols = ["shop_id", *data]
    return _run(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                (shop_id, *data.values()), fetch="id")


def insert_many(table: str, rows: list[dict], shop_id: str = DEFAULT_SHOP) -> int:
    """Many rows over one connection (one round trip per column layout, not per row)."""
    groups: dict[tuple, list[tuple]] = {}
    for r in rows:
        data = _to_db(table, r)
        groups.setdefault(tuple(data), []).append((shop_id, *data.values()))
    for cols, values in groups.items():
        q = f"INSERT INTO {table} (shop_id, {', '.join(cols)}) VALUES ({', '.join('?' * (len(cols) + 1))})"
        if backend() == "postgres":
            with _pg() as con, con.cursor() as cur:
                cur.executemany(_sql(q), values)
        else:
            with _sqlite() as con:
                con.executemany(q, values)
    return len(rows)


def rows(table: str, shop_id: str = DEFAULT_SHOP, order: str = "id", **where) -> list[dict]:
    assert table in TABLES and all(c in TABLES[table] or c == "id" for c in where)
    order = order if order.lstrip("-") in TABLES[table] or order.lstrip("-") == "id" else "id"
    direction = " DESC" if order.startswith("-") else ""
    cond = "".join(f" AND {c} = ?" for c in where)
    found = _run(f"SELECT * FROM {table} WHERE shop_id = ?{cond} ORDER BY {order.lstrip('-')}{direction}, id",
                 (shop_id, *where.values()), fetch="all")
    return [_from_db(table, r) for r in found]


def rows_for_shops(table: str, shop_ids: list[str] | None = None) -> list[dict]:
    """Rows of several shops (distributor view). None = every shop in the database."""
    assert table in TABLES
    if shop_ids is None:
        found = _run(f"SELECT * FROM {table} ORDER BY shop_id, id", fetch="all")
    elif not shop_ids:
        return []
    elif backend() == "postgres":
        found = _run(f"SELECT * FROM {table} WHERE shop_id = ANY(?) ORDER BY shop_id, id", (list(shop_ids),),
                     fetch="all")
    else:
        found = _run(f"SELECT * FROM {table} WHERE shop_id IN ({','.join('?' * len(shop_ids))}) "
                     "ORDER BY shop_id, id", tuple(shop_ids), fetch="all")
    return [_from_db(table, r) for r in found]


def get(table: str, row_id: int, shop_id: str = DEFAULT_SHOP) -> dict | None:
    found = rows(table, shop_id, id=int(row_id))
    return found[0] if found else None


def update(table: str, row_id: int, changes: dict, shop_id: str = DEFAULT_SHOP) -> None:
    data = _to_db(table, changes)
    if data:
        sets = ", ".join(f"{c} = ?" for c in data)
        _run(f"UPDATE {table} SET {sets} WHERE id = ? AND shop_id = ?", (*data.values(), int(row_id), shop_id))


def delete(table: str, row_id: int, shop_id: str = DEFAULT_SHOP) -> None:
    assert table in TABLES
    _run(f"DELETE FROM {table} WHERE id = ? AND shop_id = ?", (int(row_id), shop_id))


def clear_table(table: str, shop_id: str = DEFAULT_SHOP) -> None:
    assert table in TABLES
    _run(f"DELETE FROM {table} WHERE shop_id = ?", (shop_id,))


def clear_shop(shop_id: str = DEFAULT_SHOP) -> None:
    """Everything of one shop: credit book and all shop records (not the accuracy log or settings)."""
    clear(shop_id)
    for table in TABLES:
        clear_table(table, shop_id)


def rename_customer(old: str, new: str, shop_id: str = DEFAULT_SHOP) -> int:
    """Rename (or merge into) a customer everywhere: credit book, sales, orders, customer list."""
    n = 0
    for table, col in (("entries", "customer_name"), ("sales", "customer"), ("orders", "customer"),
                       ("customers", "name")):
        if backend() == "postgres":
            with _pg() as con:
                n += con.execute(f"UPDATE {table} SET {col} = %s WHERE shop_id = %s AND {col} = %s",
                                 (new, shop_id, old)).rowcount
        else:
            with _sqlite() as con:
                n += con.execute(f"UPDATE {table} SET {col} = ? WHERE shop_id = ? AND {col} = ?",
                                 (new, shop_id, old)).rowcount
    return n
