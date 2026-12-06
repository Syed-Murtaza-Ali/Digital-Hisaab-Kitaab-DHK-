"""Digital Hisaab Kitaab (started as KhataLens) - the udhaar khata and the whole small shop on one phone.

Run:  streamlit run app.py

This file does the common setup (language, theme, sign-in, sidebar) and then hands over to
one page from khata/views/. Pages shown depend on the kind of shop (kiryana, tailor, dry
cleaner, other) and on the owner's choice in Settings.
"""
from __future__ import annotations

from datetime import date

import streamlit as st

from khata import app_name, config, i18n, llm, ui
from khata.views import (common, customers, distributor, expenses, home, inventory, orders, reports, sales,
                         settings, suppliers, udhaar)

st.set_page_config(page_title="Digital Hisaab Kitaab · Shop & udhaar on one phone", page_icon="📒", layout="wide")

# ---- language and light/dark mode (chosen in the sidebar; read first so every label follows)
LANG = st.session_state.get("lang") or "en"
t = i18n.Translator(LANG)
ui.inject_css(urdu=LANG == "ur")
APP = app_name(LANG)
ui.TITLE = APP
APPEARANCE = st.session_state.get("appearance") or "auto"
DARK = APPEARANCE == "dark" or (APPEARANCE == "auto" and st.context.theme.type == "dark")
_applied = st.session_state.get("_appearance_applied", "auto")
if APPEARANCE != _applied:  # the user changed it: switch Streamlit's own theme once
    st.session_state._appearance_applied = APPEARANCE
    st.session_state._theme_nonce = st.session_state.get("_theme_nonce", 0) + 1
    ui.theme_sync(pick={"auto": "System", "light": "Light", "dark": "Dark"}[APPEARANCE],
                  nonce=st.session_state._theme_nonce)
else:
    ui.theme_sync()


def display_controls() -> None:
    """Language and theme switches (sidebar, and on the sign-in screen)."""
    st.segmented_control("🌐", ["en", "ur"], key="lang", required=True, default="en", label_visibility="collapsed",
                         format_func=lambda k: "English" if k == "en" else "اردو", width="stretch")
    st.segmented_control(t("Theme"), ["auto", "light", "dark"], key="appearance", required=True, default="auto",
                         width="stretch", help=t("Auto follows your phone or computer."),
                         format_func=lambda k: {"auto": "🌓", "light": "☀️", "dark": "🌙"}[k])


config.load_secrets()                       # Streamlit Cloud secrets -> environment
llm.reload_key()                            # pick up a key that just arrived from secrets
ROLE, shop_id, shop = config.require_login(t, display_controls)  # login screen when [shops] are configured
HOSTED = config.is_hosted()
LOCAL = not config.shops()                  # laptop / demo: no sign-in


# ================= sidebar =================
with st.sidebar:
    st.markdown(f"### 📒 {APP}")
    st.caption(t("Udhaar, sales, stock and orders: your whole shop on one phone."))
    display_controls()
    if not LOCAL:
        icon = "🚚" if ROLE == "distributor" else "🏪"
        st.markdown(f"{icon} **{ui.esc(shop)}**  \n<span style='opacity:.7;font-size:.85rem'>"
                    f"{t('signed in as')} <code>{ui.esc(shop_id)}</code></span>", unsafe_allow_html=True)
        if st.button(t("Sign out"), width="stretch"):
            config.logout()
            st.rerun()
    else:
        view = st.segmented_control(t("View as"), ["shop", "distributor"], required=True, default="shop", key="view",
                                    format_func=lambda k: t("🏪 Shop") if k == "shop" else t("🚚 Distributor"),
                                    width="stretch") or "shop"
        ROLE = view
        if ROLE == "shop":
            shop = st.text_input(t("🏪 Shop name"), value=st.session_state.get("shop", "Madina Store"))
            st.session_state.shop = shop
    today = st.date_input(t("📅 Today's date"), value=date.today(),
                          help=t("Move this forward to see how balances age and risk changes."))

    model = None
    use_ai = True
    if ROLE == "shop":
        with st.expander(t("🤖 AI settings"), expanded=not llm.has_key()):
            use_ai = st.toggle(t("Write reminders with AI"), value=True,
                               help=t("Off = built-in Urdu templates (instant, works offline)."))
            if HOSTED and not llm.has_key():
                # Online, a pasted key would be shared by every visitor of the server, so the
                # key must come from the app's Secrets instead.
                st.warning(t("AI is not set up for this app yet. The app owner adds GEMINI_API_KEY "
                             "in Streamlit Cloud → Settings → Secrets."), icon="🔑")
            elif not llm.has_key():
                st.caption(t("Get a free key at **aistudio.google.com/apikey** and paste it here."))
                key_in = st.text_input(t("Gemini API key"), type="password", key="key_in")
                remember = st.checkbox(t("Remember on this computer"), value=True,
                                       help=t("Saves the key in a .env file in the app folder. "
                                              "Don't share or submit that file."))
                if st.button(t("Connect"), type="primary", width="stretch") and key_in.strip():
                    llm.set_api_key(key_in, remember=remember)
                    st.rerun()
                st.info(t("Offline demo mode until a key is connected."))
            else:
                try:
                    options = llm.available_models()
                    default = llm.default_model()
                    model = st.selectbox(t("Model"), options,
                                         index=options.index(default) if default in options else 0,
                                         help=t("'lite' models are faster; switch if one is busy or out of free quota."))
                    st.success(t("AI connected"), icon="✅")
                except llm.LLMUnavailable as exc:
                    st.warning(str(exc))
                if config.key_from_server() or HOSTED:
                    st.caption(t("🔑 Key provided by the app's settings."))
                elif st.button(t("Change / remove key"), width="stretch"):
                    llm.forget_api_key()
                    st.rerun()


# ================= pages =================
KIND, MODULES, CONFIGURED = settings.shop_settings(shop_id) if ROLE == "shop" else ("kiryana", [], True)
common.set_ctx(common.Ctx(t=t, lang=LANG, dark=DARK, role=ROLE, shop_id=shop_id, shop=shop, today=today,
                          model=model, use_ai=use_ai, hosted=HOSTED, local=LOCAL, kind=KIND, modules=MODULES,
                          configured=CONFIGURED))

if ROLE == "distributor":
    nav = st.navigation([st.Page(distributor.distributor_view, title=t("Distributor view"), icon="🚚",
                                 url_path="distributor", default=True)], position="hidden")
    nav.run()
    st.stop()

SERVICE_SHOP = KIND in ("tailor", "dry_cleaner")
SHOP_PAGES = {  # key: (function, title, icon)
    "sales": (sales.page, "New bill", "🧾"),
    "orders": (orders.page, "Orders", "🧵"),
    "inventory": (inventory.page, "Price list & stock" if SERVICE_SHOP else "Inventory", "📦"),
    "customers": (customers.page, "Customers", "👥"),
    "suppliers": (suppliers.page, "Suppliers", "🚚"),
    "expenses": (expenses.page, "Expenses", "💸"),
    "reports": (reports.page, "Reports", "📈"),
}
ORDER = (["orders", "customers", "sales", "inventory", "expenses", "suppliers", "reports"] if SERVICE_SHOP
         else ["sales", "inventory", "customers", "orders", "suppliers", "expenses", "reports"])
UDHAAR_PAGES = {
    "scan": (udhaar.scan, "Scan a page", "📷"),
    "credit_book": (udhaar.credit_book, "Credit book", "📊"),
    "reminders": (udhaar.reminders, "Reminders", "💬"),
    "add_entry": (udhaar.add_entry, "Add entry", "✍️"),
}
MORE_PAGES = {
    "accuracy": (udhaar.accuracy, "Accuracy test", "🧪"),
    "settings": (settings.page, "Settings", "⚙️"),
}


def make(key: str, spec: tuple, default: bool = False):
    fn, title, icon = spec
    p = st.Page(fn, title=t(title), icon=icon, url_path=key, default=default)
    common.PAGES[key] = p
    return p


common.PAGES.clear()
sections = {"": [make("home", (home.page, "Home", "🏠"), default=True)]}
shop_pages = [make(k, SHOP_PAGES[k]) for k in ORDER if k in MODULES]
if shop_pages:
    sections[t("Shop")] = shop_pages
sections[t("Udhaar khata")] = [make(k, v) for k, v in UDHAAR_PAGES.items()]
sections[t("More")] = [make(k, v) for k, v in MORE_PAGES.items()]
st.navigation(sections, position="sidebar", expanded=True).run()
