from datetime import date

from khata.ledger import customer_summary, normalize_name, risk_band
from khata.reminders import to_pk_msisdn, template_reminder, whatsapp_link

TODAY = date(2026, 12, 5)


def E(name, kind, amt, d, phone=None):
    return dict(customer_name=name, entry_type=kind, amount=amt, date=d, phone=phone)


def test_name_merging():
    assert normalize_name("Aslam bhai") == normalize_name("aslam") == "aslam"
    assert normalize_name("اسلم (Aslam)") == "aslam"


def test_fifo_ageing_and_balance():
    s = customer_summary([
        E("Ali", "credit", 1000, "2026-08-01"),
        E("Ali", "credit", 500, "2026-11-20"),
        E("Ali", "payment", 1000, "2026-11-25"),   # clears the old one first
    ], TODAY).iloc[0]
    assert s.outstanding == 500
    assert s["0-30 days"] == 500 and s["90+ days"] == 0
    assert s.oldest_unpaid_days == 15


def test_paid_up_customer_is_zero_risk():
    s = customer_summary([E("Sara", "credit", 800, "2026-09-01"),
                          E("Sara", "payment", 800, "2026-09-10")], TODAY).iloc[0]
    assert s.outstanding == 0 and s.risk_score == 0 and s.risk == "Low"


def test_old_unpaid_never_paid_is_high_risk():
    s = customer_summary([E("Kamal", "credit", 6000, "2026-07-01"),
                          E("Babar", "credit", 500, "2026-12-01"),
                          E("Babar", "payment", 200, "2026-12-03")], TODAY)
    kamal = s[s.customer == "Kamal"].iloc[0]
    babar = s[s.customer == "Babar"].iloc[0]
    assert kamal.risk == "High" and babar.risk == "Low"
    assert kamal.risk_score > babar.risk_score


def test_phone_and_whatsapp():
    assert to_pk_msisdn("0300-1234567") == "923001234567"
    assert to_pk_msisdn("+92 300 1234567") == "923001234567"
    assert whatsapp_link("0300-1234567", "Salam").startswith("https://wa.me/923001234567?text=")
    msg = template_reminder("اسلم (Aslam)", 2450, "High", 95, "Madina Store")
    assert "اسلم" in msg and "2,450" in msg and "95" in msg


def test_bands():
    assert [risk_band(x) for x in (10, 40, 75)] == ["Low", "Medium", "High"]


def test_fresh_unpaid_bill_is_not_flagged():
    # a big bill from 2 days ago, nothing paid yet: normal, not a warning sign
    s = customer_summary([E("Mrs. Ali Mehdi", "credit", 17050, "2026-12-03"),
                          E("Bilal", "credit", 3000, "2026-09-01")], TODAY)
    fresh = s[s.customer == "Mrs. Ali Mehdi"].iloc[0]
    assert fresh.risk == "Low" and "repaid" not in fresh.why


def test_female_title():
    assert "صاحبہ" in template_reminder("Mrs. Ali Mehdi", 100, "Low", 2, "X")
    assert "مسز" not in template_reminder("Mrs. Ali Mehdi", 100, "Low", 2, "X")
