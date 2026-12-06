"""Digital Hisaab Kitaab core (started as KhataLens): extraction, ledger, shop rules and reminders."""

APP_NAME = "Digital Hisaab Kitaab"
APP_NAME_UR = "ڈیجیٹل حساب کتاب"


def app_name(lang: str = "en") -> str:
    return APP_NAME_UR if lang == "ur" else APP_NAME

