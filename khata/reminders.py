"""Polite Urdu WhatsApp reminders: LLM-written when available, template otherwise."""
from __future__ import annotations

import re
import urllib.parse

from .llm import generate_text

TONES = {
    "Low": "very gentle and friendly, like a neighbour reminding a regular customer",
    "Medium": "polite but clear, mention the amount and ask when they can pay",
    "High": "respectful but firm, mention how long it has been and ask for a date to settle",
}

# Offline templates (Urdu script). {name}, {amount}, {shop}, {days} are filled in.
TEMPLATES = {
    "Low": ("السلام علیکم {name} {title}،\n"
            "امید ہے آپ خیریت سے ہوں گے۔ {shop} کے کھاتے میں آپ کا بقایا "
            "Rs {amount} ہے۔ جب سہولت ہو، ادا کر دیجیے گا۔\n"
            "شکریہ! 🙏"),
    "Medium": ("السلام علیکم {name} {title}،\n"
               "{shop} کی طرف سے یاد دہانی: آپ کے کھاتے میں Rs {amount} بقایا ہیں۔ "
               "براہ کرم بتا دیں کہ آپ کب تک ادائیگی کر سکیں گے۔\n"
               "شکریہ۔"),
    "High": ("السلام علیکم {name} {title}،\n"
             "{shop} کے کھاتے میں آپ کا Rs {amount} کا بقایا تقریباً {days} دن سے "
             "واجب الادا ہے۔ گزارش ہے کہ اس ہفتے ادائیگی کر دیں یا کوئی تاریخ بتا دیں "
             "تاکہ حساب صاف ہو سکے۔\n"
             "آپ کے تعاون کا شکریہ۔"),
}


def _display_name(name: str) -> str:
    """Prefer the Urdu-script part of 'اسلم (Aslam)'; else the name as is."""
    base = re.sub(r"\s*\([^)]*\)", "", name).strip() or name
    # drop honorifics already written in the khata; the message adds 'sahab' itself
    base = re.sub(r"^(mr|mrs|miss|ms|مسز|مسٹر)\.?\s+", "", base, flags=re.I)
    return re.sub(r"\s+(bhai|baji|begum|sahab|sahib|saab|ji|apa)$", "", base, flags=re.I).strip()


FEMALE_MARKERS = r"\b(mrs|miss|ms|baji|begum|bibi|aunty|auntie|khala|ammi|apa|sahiba|madam|باجی|بیگم|آپا|مسز)\b"


def _title(name: str) -> str:
    """Respectful form of address: صاحبہ for women, صاحب otherwise."""
    return "صاحبہ" if re.search(FEMALE_MARKERS, name, flags=re.I) else "صاحب"


def template_reminder(name: str, amount: float, risk: str, days: int, shop: str) -> str:
    return TEMPLATES.get(risk, TEMPLATES["Medium"]).format(
        name=_display_name(name), title=_title(name), amount=f"{amount:,.0f}", shop=shop, days=days)


def llm_reminder(name: str, amount: float, risk: str, days: int, shop: str,
                 items: str | None = None, model: str | None = None) -> str:
    """Ask Gemini for a short, culturally appropriate Urdu message. Raises on failure."""
    prompt = (
        f"Write a WhatsApp message in Urdu script from the owner of '{shop}', a neighbourhood "
        f"kiryana shop in Pakistan, to customer {_display_name(name)} "
        f"(as written in the khata: '{name}').\n"
        f"Outstanding udhaar: Rs {amount:,.0f}. Oldest unpaid item is {days} days old."
        + (f" Recent items: {items}." if items else "") +
        f"\nTone: {TONES.get(risk, TONES['Medium'])}.\n"
        "Rules: start with Salam, address them respectfully (sahab, or sahiba for a woman), keep it under 60 words, "
        "write the amount as 'Rs <number>' with Western digits, never threaten or shame, "
        "no mention of interest or penalties. Output only the message text."
    )
    return generate_text(prompt, model=model)


# ---------------------------------------------------------------- checks
URDU_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
HARSH_WORDS = (r"police|court|case|thana|jail|interest|penalty|fine|sood|jurmana|warna|dhamki|"
               r"پولیس|عدالت|کیس|تھانہ|جیل|سود|جرمانہ|ورنہ|دھمکی|بدنام|شرم")
MAX_CHARS = 700


_NUM = r"\d[\d,]*(?:\.\d+)?"
_MONEY = re.compile(rf"(?:rs\.?|pkr|روپے|روپیہ)\s*/?-?\s*({_NUM})|({_NUM})\s*/?-?\s*(?:rs|rupay|rupees|روپے|روپیہ)",
                    re.I)


def _amounts_in(msg: str) -> list[float]:
    """Rupee amounts in a message: numbers written next to Rs / روپے.

    Other numbers (days, dates, phone numbers) are ignored.
    """
    t = msg.translate(URDU_DIGITS)
    return [float((a or b).replace(",", "")) for a, b in _MONEY.findall(t)]


def check_message(msg: str, name: str, amount: float, phone: str | None) -> list[dict]:
    """Safety and quality checks before a reminder is sent (AI or template).

    Each check: {"ok": bool, "critical": bool, "label": str}. A failed critical check
    means the message must not go out as it is (wrong amount, threat, placeholder…).
    """
    msg = msg or ""
    nums = _amounts_in(msg)
    amount_ok = any(abs(n - amount) < 1 for n in nums)
    wrong = [n for n in nums if abs(n - amount) >= 1]
    display = _display_name(name)
    name_parts = [p for p in re.split(r"\s+", display) if len(p) > 1]
    checks = [
        {"key": "amount", "critical": True, "ok": amount_ok and not wrong,
         "label": (f"Amount Rs {amount:,.0f} is in the message" if amount_ok and not wrong else
                   f"Message says Rs {wrong[0]:,.0f}, but the balance is Rs {amount:,.0f}" if wrong else
                   f"Amount Rs {amount:,.0f} is missing")},
        {"key": "name", "critical": False, "ok": any(p.lower() in msg.lower() for p in name_parts) or not name_parts,
         "label": f"Addressed to {display}"},
        {"key": "polite", "critical": False,
         "ok": bool(re.search(r"السلام|سلام|assalam|salam|aoa", msg, re.I)), "label": "Starts politely (Salam)"},
        {"key": "harsh", "critical": True, "ok": not re.search(HARSH_WORDS, msg, re.I),
         "label": "No threats, interest or penalties"},
        {"key": "placeholder", "critical": True,
         "ok": not re.search(r"[{}\[\]<>]|\b(name|amount|customer)\b", msg, re.I) and len(msg.strip()) > 20,
         "label": "No blanks or placeholders left"},
        {"key": "length", "critical": False, "ok": len(msg) <= MAX_CHARS, "label": "Short enough for WhatsApp"},
        {"key": "phone", "critical": False, "ok": bool(to_pk_msisdn(phone)),
         "label": "WhatsApp number is valid" if to_pk_msisdn(phone) else "No valid WhatsApp number yet"},
    ]
    return checks


def problems(checks: list[dict], critical_only: bool = True) -> list[str]:
    return [c["label"] for c in checks if not c["ok"] and (c["critical"] or not critical_only)]


def make_reminder(name: str, amount: float, risk: str, days: int, shop: str,
                  items: str | None = None, use_ai: bool = True,
                  model: str | None = None) -> tuple[str, str, str | None]:
    """Return (message, source, why_not_ai). source is 'ai' or 'template'.

    An AI message is checked first; if it gets the amount wrong, threatens, or leaves a
    placeholder, the saved template is used instead and the reason is returned.
    """
    why = None
    if use_ai:
        try:
            msg = llm_reminder(name, amount, risk, days, shop, items, model)
            bad = problems(check_message(msg, name, amount, phone=None))
            if not bad:
                return msg, "ai", None
            why = "the AI's message failed a check: " + "; ".join(bad)
        except Exception as exc:  # any API/credential problem -> safe offline template
            why = str(exc) or type(exc).__name__
    return template_reminder(name, amount, risk, days, shop), "template", why


def to_pk_msisdn(phone: str | None) -> str | None:
    """'0300-1234567' -> '923001234567' (wa.me format)."""
    if not phone:
        return None
    digits = re.sub(r"\D", "", str(phone))
    if digits.startswith("0092"):
        digits = digits[2:]
    elif digits.startswith("0") and len(digits) == 11:
        digits = "92" + digits[1:]
    elif len(digits) == 10 and digits.startswith("3"):
        digits = "92" + digits
    return digits if len(digits) >= 11 else None


def whatsapp_link(phone: str | None, message: str) -> str:
    """Click-to-chat link; opens WhatsApp with the message pre-filled (shopkeeper hits Send)."""
    number = to_pk_msisdn(phone) or ""
    return f"https://wa.me/{number}?text={urllib.parse.quote(message)}"
