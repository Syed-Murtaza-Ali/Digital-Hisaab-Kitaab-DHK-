"""Visual building blocks for the Streamlit app: theme CSS, cards, badges, chart."""
from __future__ import annotations

import html

import altair as alt
import pandas as pd
import streamlit as st

BRAND = "#0f6b5c"
BRAND_DARK = "#0a4d42"
INK = "#191919"
INK_2 = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"

# Status palette: never colour alone; every badge carries an icon + word.
RISK = {
    "High":   {"bg": "#dc3c3d", "fg": "#ffffff", "icon": "▲", "soft": "#fdecec"},
    "Medium": {"bg": "#fbb315", "fg": "#0b0b0b", "icon": "●", "soft": "#fff6e0"},
    "Low":    {"bg": "#0aac23", "fg": "#ffffff", "icon": "✓", "soft": "#e8f7eb"},
}
RISK_TEXT = {"High": "🔴 High", "Medium": "🟡 Medium", "Low": "🟢 Low"}

# Ordinal ramp for ageing buckets (one hue, light = fresh, dark = old). Validated.
AGE_COLORS = ["#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Noto+Nastaliq+Urdu:wght@400;600;700&display=swap');
/* palette: light by default, dark when the page is dark (set by theme_sync) */
:root {{
  --kl-card:#ffffff; --kl-border:#e6e9e5; --kl-ink:{INK}; --kl-ink2:{INK_2}; --kl-chip:#eef1ed;
  --kl-accent:{BRAND}; --kl-shadow:0 1px 2px rgba(16,24,20,.04);
  --kl-wa-bg:#efeae2; --kl-wa-border:#e2ddd4; --kl-wa-bubble:#d9fdd3; --kl-wa-text:#111b21; --kl-wa-meta:#667781;
  --kl-ok:#0a8a1f; --kl-warn:#b26b00; --kl-bad:#c62828;
}}
html[data-kl-theme="dark"] {{
  --kl-card:#18211e; --kl-border:#2a3531; --kl-ink:#e6ebe8; --kl-ink2:#a2ada8; --kl-chip:#24302c;
  --kl-accent:#4cc3a6; --kl-shadow:0 1px 2px rgba(0,0,0,.4);
  --kl-wa-bg:#0b141a; --kl-wa-border:#1f2c33; --kl-wa-bubble:#005c4b; --kl-wa-text:#e9edef; --kl-wa-meta:#8696a0;
  --kl-ok:#5fd17a; --kl-warn:#f5b742; --kl-bad:#ff6b6b;
}}
html, body, [class*="css"], .stApp, button, input, textarea, select {{
  font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif;
}}
.block-container {{ padding-top: 1.4rem; max-width: 1280px; }}
header[data-testid="stHeader"] {{ background: transparent; }}
/* the invisible helper frame that syncs the theme takes no space */
.stElementContainer:has(iframe[srcdoc*="klTheme"]),
.element-container:has(iframe[srcdoc*="klTheme"]) {{ display:none; }}

/* sidebar */
section[data-testid="stSidebar"] {{ background: var(--kl-card); border-right: 1px solid var(--kl-border); }}
section[data-testid="stSidebar"] .block-container {{ padding-top: 1rem; }}

/* tabs as pills */
.stTabs [data-baseweb="tab-list"], .stTabs [role="tablist"] {{ gap: .4rem; border-bottom: none; flex-wrap: wrap; }}
.stTabs [data-testid="stTab"], .stTabs [data-baseweb="tab"] {{
  background: var(--kl-card); border: 1px solid var(--kl-border); border-radius: 999px;
  padding: .45rem 1.05rem; height: auto; font-weight: 600; color: var(--kl-ink2);
}}
.stTabs [data-testid="stTab"] p {{ font-weight: 600; }}
.stTabs [data-testid="stTab"][aria-selected="true"] {{ background: {BRAND}; color: #fff !important; border-color: {BRAND}; }}
.stTabs [data-testid="stTab"][aria-selected="true"] p {{ color: #fff !important; }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display: none; }}

/* buttons */
.stButton > button, .stDownloadButton > button, .stLinkButton > a {{ border-radius: 10px; font-weight: 600; }}
/* bordered containers (keyed card_*) become cards */
div[class*="st-key-card_"], div[data-testid="stVerticalBlockBorderWrapper"] {{
  background: var(--kl-card); border-radius: 16px !important; border-color: var(--kl-border) !important;
  box-shadow: var(--kl-shadow);
}}
div[class*="st-key-card_"] {{ padding: 1.1rem 1.2rem 1.2rem !important; border: 1px solid var(--kl-border) !important; }}

/* header */
.kl-hero {{
  display:flex; align-items:center; justify-content:space-between; gap:1rem;
  background: linear-gradient(120deg, {BRAND} 0%, {BRAND_DARK} 100%);
  color:#fff; border-radius: 18px; padding: 1.1rem 1.4rem; margin-bottom: 1rem;
}}
.kl-brand {{ display:flex; align-items:center; gap:.85rem; }}
.kl-logo {{ width:46px; height:46px; border-radius:12px; background:#fff; color:{BRAND};
  display:flex; align-items:center; justify-content:center; font-size:1.55rem; }}
.kl-title {{ font-size:1.45rem; font-weight:800; letter-spacing:-.01em; line-height:1.1; }}
.kl-tag {{ opacity:.85; font-size:.9rem; }}
.kl-shop {{ background: rgba(255,255,255,.14); border:1px solid rgba(255,255,255,.25);
  padding:.45rem .85rem; border-radius:999px; font-weight:600; font-size:.9rem; white-space:nowrap; }}

/* KPI tiles */
.kl-kpis {{ display:grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap:.8rem; margin:.4rem 0 1rem; }}
.kl-kpi {{ background:var(--kl-card); border:1px solid var(--kl-border); border-radius:16px; padding:1rem 1.1rem; }}
.kl-kpi .l {{ color:var(--kl-ink2); font-size:.85rem; font-weight:500; }}
.kl-kpi .v {{ color:var(--kl-ink); font-size:1.75rem; font-weight:800; letter-spacing:-.02em; margin-top:.15rem; }}
.kl-kpi .s {{ color:var(--kl-ink2); font-size:.8rem; margin-top:.1rem; }}
@media (max-width: 900px) {{ .kl-kpis {{ grid-template-columns: repeat(2, minmax(0,1fr)); }} }}

/* badges */
.kl-badge {{ display:inline-flex; align-items:center; gap:.3rem; padding:.18rem .6rem; border-radius:999px;
  font-size:.78rem; font-weight:700; line-height:1.4; white-space:nowrap; }}

/* alert cards */
.kl-alert {{ display:flex; gap:.9rem; align-items:flex-start; background:var(--kl-card); border:1px solid var(--kl-border);
  border-inline-start:4px solid var(--c); border-radius:14px; padding:.8rem 1rem; margin-bottom:.55rem; }}
.kl-alert .n {{ font-weight:700; color:var(--kl-ink); }}
.kl-alert .a {{ font-weight:800; color:var(--kl-ink); margin-inline-start:auto; white-space:nowrap; }}
.kl-alert .w {{ color:var(--kl-ink2); font-size:.88rem; margin-top:.15rem; }}

/* section titles */
.kl-h {{ font-size:1.08rem; font-weight:700; color:var(--kl-ink); margin:.3rem 0 .5rem; }}
.kl-sub {{ color:var(--kl-ink2); font-size:.88rem; margin-top:-.35rem; margin-bottom:.6rem; }}

/* step indicator */
.kl-steps {{ display:flex; gap:.5rem; margin:.2rem 0 1rem; flex-wrap:wrap; }}
.kl-step {{ display:flex; align-items:center; gap:.45rem; padding:.4rem .8rem; border-radius:999px;
  background:var(--kl-card); border:1px solid var(--kl-border); color:var(--kl-ink2); font-weight:600; font-size:.88rem; }}
.kl-step b {{ width:22px; height:22px; border-radius:50%; display:inline-flex; align-items:center;
  justify-content:center; background:var(--kl-chip); color:var(--kl-ink2); font-size:.78rem; }}
.kl-step.on {{ border-color:var(--kl-accent); color:var(--kl-accent); }}
.kl-step.on b {{ background:{BRAND}; color:#fff; }}
.kl-step.done b {{ background:#0aac23; color:#fff; }}

/* checklist (reminder checks) */
.kl-checks {{ list-style:none; padding:0; margin:.3rem 0 .6rem; }}
.kl-checks li {{ display:flex; gap:.5rem; align-items:baseline; padding:.18rem 0; color:var(--kl-ink); font-size:.9rem; }}
.kl-checks li .i {{ font-weight:800; width:1.1rem; text-align:center; }}
.kl-checks li.ok .i {{ color:var(--kl-ok); }}
.kl-checks li.warn .i {{ color:var(--kl-warn); }}
.kl-checks li.bad .i {{ color:var(--kl-bad); }}
.kl-checks li.bad {{ font-weight:600; }}

/* empty state */
.kl-empty {{ text-align:center; padding:2.2rem 1rem; color:var(--kl-ink2); }}
.kl-empty .i {{ font-size:2.4rem; }}
.kl-empty .t {{ color:var(--kl-ink); font-weight:700; font-size:1.05rem; margin:.4rem 0 .2rem; }}

/* WhatsApp preview */
.kl-wa {{ background:var(--kl-wa-bg); border-radius:16px; padding:1rem; border:1px solid var(--kl-wa-border); }}
.kl-wa-top {{ display:flex; align-items:center; gap:.6rem; background:#075e54; color:#fff;
  margin:-1rem -1rem .9rem; padding:.65rem 1rem; border-radius:16px 16px 0 0; }}
html[data-kl-theme="dark"] .kl-wa-top {{ background:#202c33; }}
.kl-wa-av {{ width:32px; height:32px; border-radius:50%; background:#cfd8dc; color:#075e54;
  display:flex; align-items:center; justify-content:center; font-weight:800; }}
.kl-wa-msg {{ background:var(--kl-wa-bubble); margin-left:auto; max-width:92%; border-radius:12px 0 12px 12px;
  padding:.7rem .9rem .4rem; box-shadow:0 1px 1px rgba(0,0,0,.08); }}
.kl-wa-msg .ur {{ direction:rtl; text-align:right; font-family:'Noto Nastaliq Urdu', 'Jameel Noori Nastaleeq', serif;
  font-size:1.05rem; line-height:2.2; color:var(--kl-wa-text); white-space:pre-wrap; unicode-bidi:plaintext; }}
.kl-wa-msg .t {{ text-align:right; color:var(--kl-wa-meta); font-size:.72rem; }}

/* Urdu text areas (messages) */
textarea {{ direction:rtl; text-align:right; font-size:1.05rem !important; line-height:1.9 !important;
  unicode-bidi:plaintext; }}
</style>
"""

# Extra rules when the interface language is Urdu: right-to-left text, Nastaliq font.
URDU_CSS = """
<style>
.stMarkdown, .stCaption, [data-testid="stWidgetLabel"], [data-testid="stAlertContainer"],
.kl-h, .kl-sub, .kl-kpi, .kl-alert, .kl-empty, .kl-checks, .kl-step, .kl-tag,
[data-testid="stExpander"] summary, [data-testid="stTooltipContent"] {
  direction: rtl; text-align: right; unicode-bidi: plaintext;
}
.stMarkdown p, .stMarkdown li, .stCaption, [data-testid="stWidgetLabel"] p, .kl-h, .kl-sub,
.kl-kpi .l, .kl-kpi .s, .kl-alert .w, .kl-empty, .kl-checks li, .kl-step, .kl-tag,
.stTabs [data-testid="stTab"] p, .stButton p, .stDownloadButton p, .stLinkButton p,
[data-testid="stExpander"] summary p, [data-testid="stAlertContainer"] p,
[data-testid="stCheckbox"] p, [data-testid="stButtonGroup"] p {
  font-family: 'Noto Nastaliq Urdu', 'Jameel Noori Nastaleeq', 'Inter', serif !important;
  line-height: 2 !important;
}
.kl-steps, .kl-kpis { direction: rtl; }
</style>
"""

# Runs in an invisible frame: tags <html data-kl-theme="dark|light"> from the app's real
# background, so custom elements follow Streamlit's light/dark switch instantly.
_SYNC_JS = """<script>
const d = window.parent.document;
function sync(){ const app = d.querySelector('.stApp'); if(!app) return;
  const m = getComputedStyle(app).backgroundColor.match(/\\d+/g); if(!m) return;
  const t = (0.299*m[0] + 0.587*m[1] + 0.114*m[2]) < 128 ? 'dark' : 'light';
  if (d.documentElement.dataset.klTheme !== t) d.documentElement.dataset.klTheme = t; }
sync(); setInterval(sync, 400);
%s
</script>"""

# Clicks Streamlit's own ⋮ menu → theme item. %s = "Light" | "Dark" | "System".
_PICK_THEME_JS = """
(async () => { const want = %r; const sleep = ms => new Promise(r => setTimeout(r, ms));
  let menu = null;
  for (let i = 0; i < 30 && !(menu = d.querySelector('[data-testid="stMainMenu"]')); i++) await sleep(150);
  if (!menu) return;
  const btn = menu.querySelector('button') || menu;
  btn.click(); await sleep(300);
  const item = d.querySelector('[data-testid="stMainMenuItem-theme-' + want + '"]');
  if (item) item.click();
  await sleep(250);
  if (d.querySelector('[data-testid="stMainMenuList"]')) {
    d.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}));
    await sleep(150);
    if (d.querySelector('[data-testid="stMainMenuList"]')) btn.click();
  }
})();
"""


def inject_css(urdu: bool = False) -> None:
    st.markdown(CSS + (URDU_CSS if urdu else ""), unsafe_allow_html=True)


def theme_sync(pick: str | None = None, nonce: int = 0) -> None:
    """Keep custom colours in step with light/dark mode; optionally switch Streamlit's theme."""
    extra = (_PICK_THEME_JS % pick) + f"// {nonce}" if pick else ""
    html_ = _SYNC_JS % extra
    if hasattr(st, "iframe"):  # Streamlit >= 1.52; the snippet is our own fixed code, never user input
        st.iframe(html_, height=1)
    else:
        import streamlit.components.v1 as components
        components.html(html_, height=0)


def esc(x) -> str:
    return html.escape(str(x if x is not None else ""))


TITLE = "Digital Hisaab Kitaab"  # app.py sets the Urdu name when the app is in Urdu


def hero(shop: str, subtitle: str) -> None:
    st.markdown(f"""
<div class="kl-hero">
  <div class="kl-brand"><div class="kl-logo">📒</div>
    <div><div class="kl-title">{esc(TITLE)}</div><div class="kl-tag">{esc(subtitle)}</div></div></div>
  <div class="kl-shop">🏪 {esc(shop)}</div>
</div>""", unsafe_allow_html=True)


def kpis(items: list[tuple[str, str, str]]) -> None:
    tiles = "".join(f'<div class="kl-kpi"><div class="l">{esc(l)}</div><div class="v">{esc(v)}</div>'
                    f'<div class="s">{esc(s)}</div></div>' for l, v, s in items)
    st.markdown(f'<div class="kl-kpis">{tiles}</div>', unsafe_allow_html=True)


def badge(risk: str, label: str | None = None) -> str:
    r = RISK.get(risk, RISK["Low"])
    return (f'<span class="kl-badge" style="background:{r["bg"]};color:{r["fg"]}">'
            f'{r["icon"]} {esc(label or f"{risk} risk")}</span>')


def alert(name: str, amount: float, why: str, risk: str, label: str | None = None) -> None:
    c = RISK.get(risk, RISK["Low"])["bg"]
    st.markdown(f"""
<div class="kl-alert" style="--c:{c}">
  <div style="flex:1">
    <div><span class="n">{esc(name)}</span> &nbsp;{badge(risk, label)}</div>
    <div class="w">{esc(why)}</div>
  </div>
  <div class="a">Rs {amount:,.0f}</div>
</div>""", unsafe_allow_html=True)


def heading(title: str, sub: str | None = None) -> None:
    st.markdown(f'<div class="kl-h">{esc(title)}</div>'
                + (f'<div class="kl-sub">{esc(sub)}</div>' if sub else ""), unsafe_allow_html=True)


def steps(current: int, labels=("Photo", "Check", "Save")) -> None:
    parts = []
    for i, lab in enumerate(labels, 1):
        cls = "on" if i == current else "done" if i < current else ""
        mark = "✓" if i < current else str(i)
        parts.append(f'<div class="kl-step {cls}"><b>{mark}</b>{esc(lab)}</div>')
    st.markdown(f'<div class="kl-steps">{"".join(parts)}</div>', unsafe_allow_html=True)


def empty(icon: str, title: str, text: str) -> None:
    st.markdown(f'<div class="kl-empty"><div class="i">{icon}</div><div class="t">{esc(title)}</div>'
                f'<div>{esc(text)}</div></div>', unsafe_allow_html=True)


def checklist(items: list[tuple[str, str]]) -> None:
    """items: (state, text) with state "ok" | "warn" | "bad". Icon + word, never colour alone."""
    icon = {"ok": "✓", "warn": "!", "bad": "✕"}
    lis = "".join(f'<li class="{s}"><span class="i">{icon[s]}</span><span>{esc(t)}</span></li>' for s, t in items)
    st.markdown(f'<ul class="kl-checks">{lis}</ul>', unsafe_allow_html=True)


def whatsapp_preview(name: str, message: str, caption: str = "WhatsApp preview") -> None:
    initial = esc((name.strip()[:1] or "?").upper())
    st.markdown(f"""
<div class="kl-wa">
  <div class="kl-wa-top"><div class="kl-wa-av">{initial}</div><div><b>{esc(name)}</b>
    <div style="font-size:.72rem;opacity:.8">{esc(caption)}</div></div></div>
  <div class="kl-wa-msg"><div class="ur">{esc(message)}</div><div class="t">✓✓</div></div>
</div>""", unsafe_allow_html=True)


# ---------------------------------------------------------------- charts
# Ordinal ageing ramp, one hue. Light: fresh = light, old = dark. Dark mode gets its own
# validated steps (older = brighter), not an automatic flip. Both pass validate_palette --ordinal.
AGE_COLORS_DARK = ["#1757ac", "#257de0", "#6aabf1", "#b6d5f8"]
_TOKENS = {
    False: {"ink": INK, "ink2": INK_2, "grid": GRID, "axis": AXIS, "surface": "#ffffff", "ramp": AGE_COLORS},
    True: {"ink": "#e6ebe8", "ink2": "#a2ada8", "grid": "#2a3531", "axis": "#3a4642", "surface": "#18211e",
           "ramp": AGE_COLORS_DARK},
}


def ageing_chart(totals: dict[str, float], counts: dict[str, int], dark: bool = False,
                 labels: dict[str, str] | None = None) -> alt.Chart:
    """Bar per age bucket. One series, so no legend; buckets are named on the axis."""
    tk, labels = _TOKENS[bool(dark)], labels or {}
    df = pd.DataFrame({"bucket": list(totals), "amount": list(totals.values()),
                       "customers": [counts.get(b, 0) for b in totals]})
    df["label"] = df.amount.map(lambda v: f"Rs {v:,.0f}")
    order = list(totals)
    base = alt.Chart(df).encode(
        x=alt.X("bucket:N", sort=order, title=None,
                axis=alt.Axis(labelAngle=0, labelColor=tk["ink2"], labelFontSize=12, domainColor=tk["axis"],
                              ticks=False, labelPadding=8)),
        y=alt.Y("amount:Q", title=None,
                axis=alt.Axis(format="~s", labelColor=tk["ink2"], gridColor=tk["grid"], domain=False,
                              ticks=False, tickCount=4, labelExpr="'Rs ' + datum.label")),
    )
    bars = base.mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4, size=56).encode(
        color=alt.Color("bucket:N", sort=order, scale=alt.Scale(domain=order, range=tk["ramp"]), legend=None),
        tooltip=[alt.Tooltip("bucket:N", title=labels.get("age", "Age")),
                 alt.Tooltip("label:N", title=labels.get("outstanding", "Outstanding")),
                 alt.Tooltip("customers:Q", title=labels.get("customers", "Customers"))],
    )
    text = base.mark_text(dy=-9, fontSize=12, fontWeight=600, color=tk["ink"]).encode(text="label:N")
    return (bars + text).properties(height=260).configure_view(stroke=None).configure(
        background=tk["surface"], font="Inter")


def network_chart(df: pd.DataFrame, buckets: list[str], dark: bool = False,
                  labels: dict[str, str] | None = None) -> alt.Chart:
    """Stacked horizontal bar: each shop's outstanding udhaar split by age. Legend on top."""
    tk, labels = _TOKENS[bool(dark)], labels or {}
    long = df.melt(id_vars=["shop"], value_vars=buckets, var_name="age", value_name="amount")
    long["label"] = long.amount.map(lambda v: f"Rs {v:,.0f}")
    long["order"] = long.age.map({b: i for i, b in enumerate(buckets)})
    order = list(df.shop)
    bars = alt.Chart(long).mark_bar(stroke=tk["surface"], strokeWidth=2, cornerRadius=3).encode(
        y=alt.Y("shop:N", sort=order, title=None,
                axis=alt.Axis(labelColor=tk["ink"], labelFontSize=12, ticks=False, domain=False, labelPadding=8,
                              labelLimit=220)),
        x=alt.X("amount:Q", stack="zero", title=None,
                axis=alt.Axis(format="~s", labelColor=tk["ink2"], gridColor=tk["grid"], domain=False,
                              ticks=False, tickCount=5, labelExpr="'Rs ' + datum.label")),
        color=alt.Color("age:N", sort=buckets, scale=alt.Scale(domain=buckets, range=tk["ramp"]),
                        legend=alt.Legend(title=None, orient="top", direction="horizontal", columns=2,
                                          labelColor=tk["ink"], symbolType="square", labelLimit=120)),
        order=alt.Order("order:Q"),
        tooltip=[alt.Tooltip("shop:N", title=labels.get("shop", "Shop")),
                 alt.Tooltip("age:N", title=labels.get("age", "Age")),
                 alt.Tooltip("label:N", title=labels.get("outstanding", "Outstanding"))],
    )
    return bars.properties(height=90 + 40 * len(order)).configure_view(stroke=None).configure(
        background=tk["surface"], font="Inter")


# One-series charts (sales by day, top products, expenses). A single colour, no legend: the
# title says what the bars are. Blue from the validated categorical palette.
SERIES = {False: "#257de0", True: "#338ced"}


def day_bars(df: pd.DataFrame, dark: bool = False, labels: dict[str, str] | None = None,
             height: int = 220) -> alt.Chart:
    """df: date, revenue. Bars per day, value in the tooltip."""
    tk, labels = _TOKENS[bool(dark)], labels or {}
    d = df.assign(day=pd.to_datetime(df["date"]), label=df["revenue"].map(lambda v: f"Rs {v:,.0f}"))
    return alt.Chart(d).mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3, color=SERIES[bool(dark)]).encode(
        x=alt.X("yearmonthdate(day):O", title=None,
                axis=alt.Axis(format="%d %b", labelAngle=0, labelColor=tk["ink2"], domainColor=tk["axis"],
                              ticks=False, labelOverlap="greedy", labelPadding=6)),
        y=alt.Y("revenue:Q", title=None,
                axis=alt.Axis(format="~s", labelColor=tk["ink2"], gridColor=tk["grid"], domain=False, ticks=False,
                              tickCount=4, labelExpr="'Rs ' + datum.label")),
        tooltip=[alt.Tooltip("yearmonthdate(day):T", title=labels.get("date", "Date"), format="%d %b %Y"),
                 alt.Tooltip("label:N", title=labels.get("value", "Sales"))],
    ).properties(height=height, padding={"left": 14, "top": 8, "right": 6, "bottom": 4}).configure_view(
        stroke=None).configure(background=tk["surface"], font="Inter")


def rank_bars(df: pd.DataFrame, cat: str, val: str, dark: bool = False, labels: dict[str, str] | None = None,
              height: int | None = None) -> alt.Chart:
    """Horizontal bars, largest on top, value written at the end of each bar."""
    tk, labels = _TOKENS[bool(dark)], labels or {}
    d = df.assign(label=df[val].map(lambda v: f"Rs {v:,.0f}"))
    order = list(d.sort_values(val, ascending=False)[cat])
    base = alt.Chart(d).encode(
        y=alt.Y(f"{cat}:N", sort=order, title=None,
                axis=alt.Axis(labelColor=tk["ink"], labelFontSize=12, ticks=False, domain=False, labelPadding=8,
                              labelLimit=200)),
        # room on the right for the value labels
        x=alt.X(f"{val}:Q", title=None, axis=None,
                scale=alt.Scale(domain=[0, float(d[val].max() or 1) * 1.35], nice=False)),
        tooltip=[alt.Tooltip(f"{cat}:N", title=labels.get("cat", cat)),
                 alt.Tooltip("label:N", title=labels.get("value", val))],
    )
    bars = base.mark_bar(cornerRadiusTopRight=3, cornerRadiusBottomRight=3, color=SERIES[bool(dark)], size=18)
    text = base.mark_text(align="left", dx=6, fontSize=12, color=tk["ink2"]).encode(text="label:N")
    h = height or max(60, 30 * len(d))
    return (bars + text).properties(height=h).configure_view(stroke=None).configure(
        background=tk["surface"], font="Inter")
