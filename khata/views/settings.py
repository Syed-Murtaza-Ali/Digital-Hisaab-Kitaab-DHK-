"""Settings: kind of shop, which pages to show, demo data, backup and storage."""
from __future__ import annotations

import io
import json

import pandas as pd
import streamlit as st

from .. import biz, shop as logic, storage, ui
from .common import SAMPLES, ctx, db_status, first_line

BIZ_CACHE = "_biz_settings"


def shop_settings(shop_id: str) -> tuple[str, list[str], bool]:
    """(kind, modules, configured), read once per session (cheap on Neon)."""
    cached = st.session_state.get(BIZ_CACHE)
    if cached and cached[0] == shop_id:
        return cached[1], cached[2], cached[3]
    try:
        kind = storage.get_setting(shop_id, "biz_kind")
        mods = storage.get_setting(shop_id, "modules")
    except Exception:  # noqa: BLE001 - fall back to defaults; the pages show the database error
        kind, mods = None, None
    configured = kind is not None
    kind = kind if kind in biz.BUSINESS_TYPES else "kiryana"
    modules = biz.modules_for(kind, mods)
    st.session_state[BIZ_CACHE] = (shop_id, kind, modules, configured)
    return kind, modules, configured


def save_settings(kind: str, modules: list[str]) -> None:
    c = ctx()
    storage.set_setting(c.shop_id, "biz_kind", kind)
    storage.set_setting(c.shop_id, "modules", ",".join(modules))
    st.session_state.pop(BIZ_CACHE, None)


def load_udhaar_demo(shop_id: str) -> None:
    storage.clear(shop_id)
    for f in sorted(SAMPLES.glob("page*.json")):
        storage.add_entries(json.loads(f.read_text())["entries"], shop_id)


def apply_kind(kind: str, *, starter: bool = False, demo: bool = False) -> None:
    """First-run choice: save the kind, set its default pages, optionally add prices or demo data."""
    c = ctx()
    save_settings(kind, biz.modules_for(kind))
    if demo:
        logic.load_demo(c.shop_id, kind, c.today)
        load_udhaar_demo(c.shop_id)
    elif starter and not storage.rows("products", c.shop_id):
        storage.insert_many("products", biz.preset_products(kind), c.shop_id)


def excel_backup(shop_id: str) -> bytes:
    """Every record of the shop, one sheet per table (opens in Excel / Google Sheets)."""
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xl:
        pd.DataFrame(storage.all_entries(shop_id)).to_excel(xl, sheet_name="udhaar", index=False)
        for table in storage.TABLES:
            df = pd.DataFrame(storage.rows(table, shop_id))
            for col, kind in storage.TABLES[table].items():
                if kind == storage.JSON and col in df:
                    df[col] = df[col].map(lambda v: json.dumps(v, ensure_ascii=False) if v else "")
            df.to_excel(xl, sheet_name=table[:31], index=False)
    return buf.getvalue()


def page() -> None:
    c = ctx()
    t = c.t
    ui.hero(c.shop, t("Settings"))

    with st.container(border=True, key="card_set_kind"):
        ui.heading(t("Your shop"), t("Choose the kind of shop and the pages you want in the menu."))
        kind = st.selectbox(t("Shop type"), list(biz.BUSINESS_TYPES), index=list(biz.BUSINESS_TYPES).index(c.kind),
                            format_func=lambda k: t(biz.BUSINESS_TYPES[k]), key="set_kind")
        default = c.modules if kind == c.kind else biz.modules_for(kind)
        mods = st.multiselect(t("Pages"), list(biz.MODULES), default=default, key=f"set_mods_{kind}",
                              format_func=lambda m: t(biz.MODULES[m]),
                              help=t("The udhaar khata pages are always on."))
        add_prices = False
        if kind != c.kind:
            add_prices = st.checkbox(t("Also add the example price list for this shop type"), value=True,
                                     key=f"set_prices_{kind}")
        b1, b2 = st.columns(2)
        if b1.button(t("💾 Save"), type="primary", width="stretch", key="set_save"):
            save_settings(kind, [m for m in biz.MODULES if m in mods])
            if add_prices:
                have = {p["name"] for p in storage.rows("products", c.shop_id)}
                storage.insert_many("products", [p for p in biz.preset_products(kind) if p["name"] not in have],
                                    c.shop_id)
            st.toast(t("Settings saved"), icon="✅")
            st.rerun()
        if b2.button(t("Reset pages to the default for this shop type"), width="stretch", key="set_reset"):
            save_settings(kind, biz.modules_for(kind))
            st.rerun()

    with st.container(border=True, key="card_set_data"):
        ui.heading(t("Data"), t("Try the app with demo data, or start fresh."))
        ok, where = db_status()
        (st.caption if ok else st.error)(f"{'🟢' if ok else '🔴'} {t('Storage')}: {where}")
        st.caption(t("The demo replaces this shop's records with a month of made-up sales, orders, stock, "
                     "expenses and udhaar."))
        d1, d2, d3 = st.columns(3)
        if d1.button(t("Load udhaar demo only"), width="stretch", key="set_demo_u"):
            load_udhaar_demo(c.shop_id)
            st.session_state.pop("draft", None)
            st.toast(t("Demo ledger loaded"), icon="📒")
        if d2.button(t("Load full shop demo"), width="stretch", key="set_demo_all", type="primary"):
            with st.spinner(t("Filling the shop…")):
                logic.load_demo(c.shop_id, c.kind, c.today)
                load_udhaar_demo(c.shop_id)
            st.toast(t("Demo shop loaded"), icon="🏪")
        with d3.popover(t("🧹 Clear everything"), width="stretch"):
            st.warning(t("This deletes this shop's credit book, sales, stock, orders, customers, suppliers and "
                         "expenses. Download a backup first."), icon="⚠️")
            if st.button(t("Yes, delete all"), type="primary", key="set_clear"):
                storage.clear_shop(c.shop_id)
                st.session_state.pop("draft", None)
                st.session_state.pop("cart", None)
                st.toast(t("Everything cleared"), icon="🧹")
                st.rerun()

    with st.container(border=True, key="card_set_backup"):
        ui.heading(t("Backup"), t("Keep a copy of all your records. It opens in Excel or Google Sheets."))
        if st.button(t("Prepare backup"), key="set_backup"):
            try:
                st.session_state.backup = excel_backup(c.shop_id)
            except Exception as exc:  # noqa: BLE001
                st.error(t("Couldn't make the backup: {err}", err=first_line(exc)), icon="🔴")
        if st.session_state.get("backup"):
            st.download_button(t("⬇️ Download backup (Excel)"), st.session_state.backup,
                               f"hisaab_kitaab_backup_{c.today.isoformat()}.xlsx",
                               "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                               type="primary")
