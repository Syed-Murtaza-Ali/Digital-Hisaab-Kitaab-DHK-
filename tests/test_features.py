"""Voice/sentence parsing, reminder checks, daily summary, distributor view, translations."""
import ast
from datetime import date
from pathlib import Path

from khata import i18n, insights, reminders, voice
from khata.ledger import customer_summary

TODAY = date(2026, 12, 6)


def parsed(text):
    return [(e["customer_name"], e["entry_type"], e["amount"]) for e in voice.parse_rules(text, TODAY)]


def test_sentence_rules_roman_urdu_and_urdu():
    assert parsed("Aslam ko 500 ka udhaar, Bilal ne 300 diye") == [
        ("Aslam", "credit", 500), ("Bilal", "payment", 300)]
    assert parsed("اسلم کو ۵۰۰ کا ادھار اور بلال نے 300 دیے") == [
        ("اسلم", "credit", 500), ("بلال", "payment", 300)]
    assert parsed("Nasreen baji 1,200 jama") == [("Nasreen Baji", "payment", 1200)]
    assert parsed("Rashid sahab ko dedh hazar ka saman") == [("Rashid Sahab", "credit", 1500)]
    assert parsed("Aslam ko saman de do") == []  # no amount: nothing invented


def test_sentence_rules_yesterday():
    e = voice.parse_rules("kal Zubair ne 2k wapas kiye", TODAY)[0]
    assert e["amount"] == 2000 and e["date"] == "2026-12-05"


def test_template_reminders_pass_all_checks():
    for risk in ("Low", "Medium", "High"):
        msg = reminders.template_reminder("Mrs. Ali Mehdi", 17050, risk, 95, "Madina Store")
        checks = reminders.check_message(msg, "Mrs. Ali Mehdi", 17050, "0300-1234567")
        assert all(c["ok"] for c in checks), [c["label"] for c in checks if not c["ok"]]


def test_checks_catch_wrong_amount_threat_and_placeholder():
    bad = reminders.problems(reminders.check_message(
        "السلام علیکم اسلم صاحب، آپ کا 2,500 روپے بقایا ہے ورنہ پولیس", "Aslam", 2450, None))
    assert any("2,500" in b for b in bad) and any("threats" in b for b in bad)
    assert reminders.problems(reminders.check_message("Salam {name}, Rs 2,450 please", "Aslam", 2450, None))
    # days and phone numbers are not mistaken for amounts
    ok = reminders.check_message("السلام علیکم اسلم صاحب، Rs 2,450 بقایا، 95 دن سے۔ 0300-1234567",
                                 "Aslam", 2450, None)
    assert not reminders.problems(ok)


def test_ai_message_with_wrong_amount_falls_back_to_template(monkeypatch):
    monkeypatch.setattr(reminders, "llm_reminder", lambda *a, **k: "السلام علیکم، آپ کا Rs 9,999 بقایا ہے")
    msg, how, why = reminders.make_reminder("Aslam", 2450, "High", 90, "Madina Store")
    assert how == "template" and "failed a check" in why and "2,450" in msg


def test_daily_summary_figures():
    entries = [dict(customer_name="Aslam", entry_type="credit", amount=500, date="2026-12-06"),
               dict(customer_name="Bilal", entry_type="credit", amount=1000, date="2026-08-01"),
               dict(customer_name="Bilal", entry_type="payment", amount=200, date="2026-12-06")]
    s = customer_summary(entries, today=TODAY)
    f = insights.day_figures(entries, s, TODAY)
    assert f["credit_today"] == 500 and f["paid_today"] == 200 and f["outstanding"] == 1300
    assert f["top"][0][0] == "Bilal"
    assert "Rs 1,300" in insights.daily_summary(entries, s, TODAY, "Madina", "ur")


def test_network_table_has_no_customer_names_and_unique_shops():
    net = insights.demo_network(TODAY)
    rows = [dict(r, shop_id=sid) for sid, rs in net.items() for r in rs]
    rows.append(dict(customer_name="X", entry_type="credit", amount=10, date="2026-12-01", shop_id="local"))
    names = dict(insights.DEMO_SHOPS, local="Ghausia Store")  # same name as a demo shop
    tab = insights.network_table(rows, TODAY, names)
    assert len(tab) == 6 and tab.shop.is_unique
    assert "customer_name" not in tab.columns and "customer" not in tab.columns
    assert ((tab.overdue_share >= 0) & (tab.overdue_share <= 1)).all()


def _interface_texts() -> set[str]:
    """Every literal passed to t(...) / ctx.t(...) in the app, plus the labels kept in tables."""
    from khata import biz
    from khata.views import common, home

    files = ["app.py", "khata/config.py", *sorted(str(f) for f in Path("khata/views").glob("*.py"))]
    keys = set()
    for f in files:
        tree = ast.parse(Path(f).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            fn = getattr(node, "func", None)
            name = getattr(fn, "id", None) or getattr(fn, "attr", None)
            if isinstance(node, ast.Call) and name == "t" and node.args \
                    and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                keys.add(node.args[0].value)
            # page tables in app.py: (function, "Title", "icon")
            if isinstance(node, ast.Tuple) and len(node.elts) == 3 and f == "app.py":
                for e in ast.walk(node.elts[1]):
                    if isinstance(e, ast.Constant) and isinstance(e.value, str):
                        keys.add(e.value)
    keys |= set(biz.BUSINESS_TYPES.values()) | set(biz.MODULES.values()) | set(biz.PAY_LABELS.values())
    keys |= set(biz.STATUS_LABELS.values()) | set(biz.EXPENSE_CATEGORIES) | set(common.PERIODS.values())
    keys |= set(home.SUBTITLE.values()) | {g.title() for g in biz.MEASUREMENTS}
    return keys


def test_every_interface_text_has_urdu():
    keys = _interface_texts()
    missing = sorted(k for k in keys if k not in i18n.UR)
    assert not missing, missing


def test_translator_placeholders_and_patterns():
    t = i18n.Translator("ur")
    assert t("Saved {n} entries to the credit book", n=3).startswith("3")
    assert t("Heard: “{text}”", text="x") == "سنا: ”x“"
    assert t.why("Oldest unpaid udhaar is 95 days old; Has never made a payment") == \
        "سب سے پرانا ادھار 95 دن کا ہے؛ کبھی ادائیگی نہیں کی"
    assert i18n.Translator("en")("Customer") == "Customer"


def test_fallback_models_include_a_lite_model():
    from khata import llm
    models = ["gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash",
              "gemini-3.8-flash-lite", "gemini-3.6-flash-lite"]
    # a full model first: the backups mix full and lite, never the same model again
    assert llm.fallback_models("gemini-3.8-flash", models, 3) == [
        "gemini-3.7-flash", "gemini-3.8-flash-lite", "gemini-3.6-flash"]
    # already on lite: full models first
    assert llm.fallback_models("gemini-3.8-flash-lite", models, 3) == [
        "gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash"]
    # no lite models available: just the others
    assert llm.fallback_models("a-flash", ["a-flash", "b-flash"], 3) == ["b-flash"]


def test_busy_error_lists_models_in_plain_words(monkeypatch):
    from khata import llm

    def busy(model, contents, config):
        err = llm.LLMUnavailable(f"{model} is overloaded (error 503: high demand).")
        err.retryable = True
        raise err

    monkeypatch.setattr(llm, "_call_once", busy)
    monkeypatch.setattr(llm, "available_models", lambda: ["x-flash", "y-flash", "x-flash-lite"])
    monkeypatch.setattr(llm, "RETRY_WAITS", [0])
    try:
        llm._call("x-flash", ["hi"], {})
        raise AssertionError("should have failed")
    except llm.LLMUnavailable as exc:
        msg = str(exc)
    assert "Tried:" in msg and "x-flash-lite (busy)" in msg and "y-flash (busy)" in msg
    assert [a["model"] for a in llm.last_attempts] == ["x-flash", "x-flash", "y-flash", "x-flash-lite"]


def test_ai_note_that_says_none_is_dropped():
    from khata.extract import clean_note
    for empty in (None, "", "None", "none.", "N/A", "-", "null"):
        assert clean_note(empty) == ""
    assert clean_note("Line 3 crossed out") == "Line 3 crossed out"
