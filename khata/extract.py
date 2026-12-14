"""Photo of a khata page -> structured ledger entries, using Gemini's vision model.

If no Gemini key is configured (or the free quota is used up), `extract_page`
raises `ExtractionUnavailable`; the app then offers the bundled demo data so a
live demo never depends on the network.
"""
from __future__ import annotations

import io
from datetime import date

from PIL import Image, ImageOps

from .llm import LLMUnavailable, generate_json
from .schema import ENTRY_SCHEMA

MAX_SIDE = 1800  # px; keeps handwriting legible while limiting upload size

SYSTEM_PROMPT = """You read photos of handwritten credit ledgers (khata / udhaar register) \
from small Pakistani grocery (kiryana) shops. Pages may be in Urdu script, English, \
Roman Urdu, or a mix, and may use Urdu/Eastern-Arabic digits (۰۱۲۳۴۵۶۷۸۹).

For every ledger line on the page, return one entry:
- customer_name: as written; transliterate Urdu-script names to Roman Urdu in brackets, \
e.g. "اسلم (Aslam)".
- entry_type: "credit" when goods/cash were given on udhaar (the customer now owes more); \
"payment" when the customer paid back (words like jama, wasool, ada, mila, received, paid, \
or a minus sign / separate 'jama' column).
- amount: a plain number in rupees, Western digits. Never invent an amount.
- date: ISO YYYY-MM-DD. Shopkeepers usually write day/month; assume the year is {year} \
unless written. If a line has no date, reuse the most recent date above it on the page; \
if none, null.
- items: goods mentioned (e.g. "aata 10kg, cheeni"), else null.
- phone: only if a phone number is written for that customer.
- raw_text: the line as it appears.
- confidence: lower it for smudged, crossed-out or ambiguous lines.

Skip page headers, totals rows and crossed-out lines (mention them in notes). \
Report anything you could not read in notes rather than guessing."""


ExtractionUnavailable = LLMUnavailable  # name used by the app


def prepare_image(data: bytes) -> bytes:
    """Fix phone rotation, downscale, re-encode as JPEG."""
    img = Image.open(io.BytesIO(data))
    img = ImageOps.exif_transpose(img).convert("RGB")
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=88)
    return buf.getvalue()


def _clean_entry(e: dict) -> dict | None:
    """Defend against missing/odd fields (the model output is not always perfect)."""
    try:
        amount = abs(float(str(e.get("amount", "")).replace(",", "").replace("/-", "")))
    except ValueError:
        return None
    name = str(e.get("customer_name") or "").strip()
    if not name or amount <= 0:
        return None
    kind = str(e.get("entry_type") or "credit").lower()
    return {
        "customer_name": name,
        "phone": e.get("phone") or None,
        "date": (str(e["date"])[:10] if e.get("date") else None),
        "entry_type": "payment" if kind.startswith(("pay", "jama")) else "credit",
        "amount": amount,
        "items": e.get("items") or None,
        "raw_text": e.get("raw_text") or "",
        "confidence": float(e.get("confidence") or 0.5),
        "source": "photo",
    }


def clean_note(note) -> str:
    """The AI's note, or "" when it only says there is nothing to note ("None", "N/A", "-")."""
    text = str(note or "").strip()
    if text.lower().strip(" .") in {"", "none", "null", "n/a", "na", "nil", "-", "no notes", "nothing"}:
        return ""
    return text


def extract_page(image_bytes: bytes, today: date | None = None, model: str | None = None,
                 careful: bool = False, mode: str | None = None) -> dict:
    """Send one page photo to Gemini and return {"page_language", "entries", "notes"}."""
    today = today or date.today()
    result = generate_json(
        prompt=f"Today is {today.isoformat()}. Extract every ledger line on this page.",
        schema=ENTRY_SCHEMA,
        image=(prepare_image(image_bytes), "image/jpeg"),
        system=SYSTEM_PROMPT.format(year=today.year),
        model=model,
        careful=careful,
        mode=mode,
    )
    entries = [c for e in result.get("entries", []) if (c := _clean_entry(e))]
    return {"page_language": result.get("page_language", ""),
            "entries": entries, "notes": clean_note(result.get("notes"))}


# ---------------------------------------------------------------- supplier bills
BILL_SCHEMA = {
    "type": "object",
    "properties": {
        "supplier": {"type": ["string", "null"], "description": "Seller / wholesaler name on the bill"},
        "date": {"type": ["string", "null"], "description": "YYYY-MM-DD"},
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "qty": {"type": "number"},
                    "unit": {"type": ["string", "null"]},
                    "unit_price": {"type": "number", "description": "Price per unit in rupees"},
                    "line_total": {"type": ["number", "null"]},
                },
                "required": ["name", "qty", "unit_price"],
            },
        },
        "bill_total": {"type": ["number", "null"]},
        "notes": {"type": "string"},
    },
    "required": ["items"],
}

BILL_PROMPT = """You read purchase bills (parchi / invoice) that a small Pakistani shop gets from \
its wholesaler or distributor. They may be printed or handwritten, in English, Urdu or Roman Urdu.

Return every item line: name as written (Roman script), qty, unit (kg, pcs, carton, …), \
unit_price in rupees (if only the line total is written, divide it by qty) and line_total. \
Also the supplier's name, the bill date (year {year} unless written) and the bill total. \
Skip totals, discounts and tax lines (mention them in notes). Never invent a line or a price."""


def extract_bill(image_bytes: bytes, today: date | None = None, model: str | None = None,
                 mode: str | None = "normal") -> dict:
    """Read a supplier bill: {"supplier", "date", "items": [{name, qty, unit, unit_price}], ...}."""
    today = today or date.today()
    out = generate_json(prompt="Extract the items on this purchase bill.", schema=BILL_SCHEMA,
                        image=(prepare_image(image_bytes), "image/jpeg"),
                        system=BILL_PROMPT.format(year=today.year), model=model, mode=mode)
    items = []
    for i in out.get("items", []):
        try:
            qty = abs(float(i.get("qty") or 0))
            price = abs(float(i.get("unit_price") or 0))
        except (TypeError, ValueError):
            continue
        if not qty and i.get("line_total"):
            qty = 1
        if not price and i.get("line_total") and qty:
            price = abs(float(i["line_total"])) / qty
        if str(i.get("name") or "").strip() and qty > 0:
            items.append({"name": str(i["name"]).strip(), "qty": qty, "unit": i.get("unit") or None,
                          "unit_price": round(price, 2)})
    return {"supplier": out.get("supplier") or None, "date": out.get("date") or today.isoformat(),
            "items": items, "bill_total": out.get("bill_total"), "notes": clean_note(out.get("notes"))}
