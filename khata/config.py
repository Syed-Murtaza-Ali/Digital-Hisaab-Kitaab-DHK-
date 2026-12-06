"""Settings from Streamlit secrets (online) or .env / environment (laptop), plus shop login.

Online, put these in Streamlit Cloud -> App settings -> Secrets (see DEPLOY.md):

    GEMINI_API_KEY = "..."
    DATABASE_URL   = "postgresql://...neon.tech/neondb?sslmode=require"

    [shops.madina]
    name = "Madina Store"
    password = "choose-a-strong-one"

    [distributors.rehman_traders]          # optional: a distributor sees its shops' totals
    name = "Rehman Traders"
    password = "another-strong-one"
    shops = ["madina", "esha_boutique"]    # shop IDs from [shops]
"""
from __future__ import annotations

import hmac
import os

import streamlit as st

from . import app_name

PASSED_TO_ENV = ("GEMINI_API_KEY", "DATABASE_URL", "GEMINI_MODEL")


def _secrets() -> dict:
    try:
        return st.secrets.to_dict()
    except Exception:  # no secrets file on this machine: that's fine locally
        return {}


def load_secrets() -> None:
    """Copy secrets into environment variables, where the rest of the app looks."""
    sec = _secrets()
    for k in PASSED_TO_ENV:
        if sec.get(k) and not os.environ.get(k):
            os.environ[k] = str(sec[k])


def key_from_server() -> bool:
    """True when the Gemini key is provided by the host (secrets/env), not pasted by a user."""
    return bool(_secrets().get("GEMINI_API_KEY"))


def shops() -> dict[str, dict]:
    """{shop_id: {"name": ..., "password": ...}} from the [shops] secrets table."""
    out = {}
    for sid, val in (_secrets().get("shops") or {}).items():
        if isinstance(val, dict):
            out[sid] = {"name": val.get("name", sid.replace("_", " ").title()),
                        "password": str(val.get("password", ""))}
        else:  # short form:  madina = "password"
            out[sid] = {"name": sid.replace("_", " ").title(), "password": str(val)}
    return out


def distributors() -> dict[str, dict]:
    """{dist_id: {"name", "password", "shops": [shop_id, ...]}} from [distributors] secrets."""
    out = {}
    for did, val in (_secrets().get("distributors") or {}).items():
        if isinstance(val, dict):
            out[did] = {"name": val.get("name", did.replace("_", " ").title()),
                        "password": str(val.get("password", "")),
                        "shops": [str(x) for x in val.get("shops", [])]}
    return out


def is_hosted() -> bool:
    """Running as a shared online app (database URL or shop logins configured)."""
    return bool(os.environ.get("DATABASE_URL") or shops())


def _accounts() -> dict[str, tuple[str, dict]]:
    acc = {sid: ("shop", v) for sid, v in shops().items()}
    acc.update({did: ("distributor", v) for did, v in distributors().items() if did not in acc})
    return acc


def require_login(t=lambda s, **k: s.format(**k) if k else s, controls=None) -> tuple[str, str, str]:
    """Show a login screen when shops are configured. Returns (role, account_id, name).

    role is "shop" or "distributor". With no [shops] in secrets (e.g. on your laptop)
    everyone is the single local shop.
    """
    accounts = _accounts()
    if not shops():
        return "shop", "local", st.session_state.get("shop", "Madina Store")
    if st.session_state.get("shop_id") in accounts:
        aid = st.session_state.shop_id
        role, info = accounts[aid]
        return role, aid, info["name"]

    _, mid, _ = st.columns([1, 1.2, 1])
    with mid:
        st.markdown("<div style='height:4vh'></div>", unsafe_allow_html=True)
        if controls:
            controls()
        with st.container(border=True, key="card_login"):
            st.markdown("<div style='text-align:center;font-size:2.4rem'>📒</div>"
                        f"<h3 style='text-align:center;margin:.2rem 0'>{app_name(st.session_state.get('lang') or 'en')}</h3>"
                        "<p style='text-align:center;opacity:.7;margin-bottom:1rem'>"
                        f"{t('Sign in to your shop or distributor account')}</p>", unsafe_allow_html=True)
            with st.form("login", border=False):
                sid = st.text_input(t("Account ID"), placeholder="e.g. madina").strip().lower()
                pw = st.text_input(t("Password"), type="password")
                ok = st.form_submit_button(t("Sign in"), type="primary", width="stretch")
            if ok:
                shop = accounts.get(sid, (None, None))[1]
                # constant-time comparison; same message for unknown shop or wrong password
                if shop and shop["password"] and hmac.compare_digest(pw.encode(), shop["password"].encode()):
                    st.session_state.shop_id = sid
                    st.rerun()
                st.error(t("Account ID or password is wrong."))
    st.stop()


def logout() -> None:
    for k in ("shop_id", "draft", "draft_ai", "draft_meta", "reminder", "read_time",
              "voice_draft", "voice_ai", "voice_meta"):
        st.session_state.pop(k, None)
