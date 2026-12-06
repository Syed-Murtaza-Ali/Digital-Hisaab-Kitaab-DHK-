"""Voice / sentence entry: "Aslam ko 500 ka udhaar, Bilal ne 300 diye" -> ledger lines.

- A voice note goes to Gemini, which listens and returns the lines (and what it heard).
- A typed sentence goes to Gemini too; if the AI is unavailable, a rule-based parser
  understands the common Roman-Urdu / Urdu / English patterns, so it works offline.
Either way the shopkeeper checks the lines before saving.
"""
from __future__ import annotations

import re
from datetime import date, timedelta

from .extract import _clean_entry
from .llm import generate_json

VOICE_SCHEMA = {
    "type": "object",
    "properties": {
        "transcript": {"type": "string", "description": "What was said, written as heard"},
        "entries": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "customer_name": {"type": "string"},
                    "entry_type": {"type": "string", "enum": ["credit", "payment"]},
                    "amount": {"type": "number"},
                    "date": {"type": ["string", "null"], "description": "YYYY-MM-DD"},
                    "items": {"type": ["string", "null"]},
                    "phone": {"type": ["string", "null"]},
                    "confidence": {"type": "number"},
                },
                "required": ["customer_name", "entry_type", "amount"],
            },
        },
    },
    "required": ["transcript", "entries"],
}

SYSTEM = """You help a Pakistani shopkeeper record udhaar (credit) by voice or a short typed \
sentence in Urdu, Roman Urdu, Punjabi-flavoured Urdu or English.

Return one entry per customer transaction mentioned:
- entry_type "credit" when goods/cash were given on udhaar ("ko 500 ka udhaar", "ko saman diya", \
"likh do", "khate mein daal do"); "payment" when the customer paid ("ne 300 diye", "jama", "wapas \
kiye", "ada kiye", "paid").
- amount: a number in rupees with Western digits ("paanch sau" = 500, "dedh hazar" = 1500, \
"dhai hazar" = 2500, "sawa sau" = 125).
- customer_name: as said, in Roman script (e.g. "Aslam bhai").
- date: today ({today}) unless another day is said ("kal" in a past-tense sentence = yesterday).
- items: goods mentioned, else null.
- confidence: lower it if a name or amount was unclear.
transcript: write what was said. Never invent a transaction that was not said."""

# ---------------------------------------------------------------- AI


def from_audio(audio: bytes, mime: str = "audio/wav", today: date | None = None,
               model: str | None = None) -> dict:
    today = today or date.today()
    out = generate_json("Listen to this voice note and extract the udhaar entries.", VOICE_SCHEMA,
                        image=(audio, mime), system=SYSTEM.format(today=today.isoformat()),
                        model=model, mode="quick")
    return _finish(out, today, "voice")


def from_text_ai(text: str, today: date | None = None, model: str | None = None) -> dict:
    today = today or date.today()
    out = generate_json(f"Sentence: {text}", VOICE_SCHEMA, system=SYSTEM.format(today=today.isoformat()),
                        model=model, mode="quick")
    return _finish(out, today, "voice")


def _finish(out: dict, today: date, source: str) -> dict:
    entries = []
    for e in out.get("entries", []):
        e.setdefault("date", today.isoformat())
        if (c := _clean_entry(e)):
            c["source"] = source
            entries.append(c)
    return {"transcript": out.get("transcript", ""), "entries": entries}


# ---------------------------------------------------------------- rules (offline)
URDU_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

WORD_NUM = {
    "ek": 1, "aik": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "panch": 5, "paanch": 5,
    "chay": 6, "chhe": 6, "saat": 7, "aath": 8, "nau": 9, "das": 10, "bees": 20, "pachas": 50,
    "pachaas": 50, "sau": 100, "so": 100, "hazar": 1000, "hazaar": 1000, "lakh": 100000,
    "dedh": 1.5, "dhai": 2.5, "dhaai": 2.5, "sawa": 1.25, "paune": 0.75,
}

PAYMENT_WORDS = r"(diye|diay|de\s*diye|de\s*gaye|de\s*gya|de\s*gaya|jama|wapas|wapis|ada|mile|mil\s*gaye|paid|" \
                r"pay|received|دیے|دئیے|دے\s*دیے|دے\s*گئے|جمع|واپس|ادا|ملے)"
CREDIT_WORDS = r"(udhaar|udhar|udhaar|ka\s*saman|ki\s*cheez|likh|khate|credit|ادھار|اُدھار|لکھ|کھاتے|سامان)"

_SPLIT = re.compile(r"\s*(?:(?<!\d),|,(?!\d)|،|۔|\n|;|\baur\b|\bphir\b|\band\b|\sاور\s)\s*", re.I)


def _amount(text: str) -> float | None:
    """Digits ("1,500", "۵۰۰") or simple Urdu number words ("dedh hazar", "paanch sau")."""
    t = text.translate(URDU_DIGITS)
    m = re.search(r"(?<![\d.])(\d[\d,]*(?:\.\d+)?)\s*(k|hazar|hazaar|ہزار)?\b", t, re.I)
    if m:
        v = float(m.group(1).replace(",", ""))
        return v * 1000 if m.group(2) else v
    words = re.findall(r"[a-z]+", t.lower())
    total, cur, found = 0.0, 0.0, False
    if not any(WORD_NUM.get(w, 0) >= 100 for w in words):
        return None  # "do"/"ek" alone are too often verbs/articles ("de do"), not amounts
    for w in words:
        if w not in WORD_NUM:
            continue
        n, found = WORD_NUM[w], True
        if n in (100, 1000, 100000):
            cur = (cur or 1) * n
            if n >= 1000:
                total, cur = total + cur, 0
        else:
            cur += n
    return (total + cur) if found and (total + cur) > 0 else None


_NAME_STOP = re.compile(r"\s+(ko|ne|se|ka|ki|ke|کو|نے|سے|کا|کی|کے)\b.*$|\s+\d.*$", re.I)


def _name(chunk: str) -> str | None:
    name = re.sub(r"^(rs\.?\s*)?[\d,۰-۹]+\s*(rs|rupay|rupees|روپے)?\s*", "", chunk.strip(), flags=re.I)
    name = _NAME_STOP.sub("", name)
    name = re.sub(r"^(aaj|aj|kal|today|yesterday|آج|کل)\s+", "", name, flags=re.I).strip(" -:")
    return name.title() if re.search(r"[A-Za-z]", name) else (name or None)


def parse_rules(text: str, today: date | None = None) -> list[dict]:
    """Offline parser for sentences like 'Aslam ko 500 ka udhaar, Bilal ne 300 diye'."""
    today = today or date.today()
    out = []
    for chunk in filter(None, (c.strip() for c in _SPLIT.split(text))):
        amount = _amount(chunk)
        name = _name(chunk)
        if not amount or not name or re.fullmatch(f"{PAYMENT_WORDS}|{CREDIT_WORDS}", name, re.I):
            continue
        is_payment = bool(re.search(r"\b(ne|نے)\b", chunk, re.I) or re.search(PAYMENT_WORDS, chunk, re.I))
        if re.search(CREDIT_WORDS, chunk, re.I) and not re.search(PAYMENT_WORDS, chunk, re.I):
            is_payment = False
        day = today - timedelta(days=1) if re.search(r"\b(kal|yesterday)\b", chunk, re.I) else today
        out.append({"customer_name": name, "entry_type": "payment" if is_payment else "credit",
                    "amount": amount, "date": day.isoformat(), "items": None, "phone": None,
                    "raw_text": chunk, "confidence": 0.75, "source": "voice"})
    return out
