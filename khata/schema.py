"""Shared data definitions for a single ledger line."""
from __future__ import annotations

from dataclasses import dataclass, asdict, field
from typing import Optional

# JSON schema the vision model must return (used with structured outputs).
ENTRY_SCHEMA = {
    "type": "object",
    "properties": {
        "page_language": {
            "type": "string",
            "description": "urdu, english, roman_urdu or mixed",
        },
        "entries": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "customer_name": {"type": "string"},
                    "phone": {"type": ["string", "null"]},
                    "date": {
                        "type": ["string", "null"],
                        "description": "ISO date YYYY-MM-DD, or null if not written",
                    },
                    "entry_type": {
                        "type": "string",
                        "enum": ["credit", "payment"],
                        "description": "credit = goods given on udhaar (customer owes more); "
                        "payment = money received (jama / wasool)",
                    },
                    "amount": {"type": "number"},
                    "items": {"type": ["string", "null"]},
                    "raw_text": {
                        "type": "string",
                        "description": "the line exactly as written on the page",
                    },
                    "confidence": {
                        "type": "number",
                        "description": "0 to 1, how sure the reading is",
                    },
                },
                "required": [
                    "customer_name", "phone", "date", "entry_type",
                    "amount", "items", "raw_text", "confidence",
                ],
                "additionalProperties": False,
            },
        },
        "notes": {
            "type": "string",
            "description": "anything unreadable or ambiguous on the page",
        },
    },
    "required": ["page_language", "entries", "notes"],
    "additionalProperties": False,
}


@dataclass
class Entry:
    customer_name: str
    entry_type: str  # "credit" | "payment"
    amount: float
    date: Optional[str] = None
    phone: Optional[str] = None
    items: Optional[str] = None
    raw_text: str = ""
    confidence: float = 1.0
    source: str = "manual"
    id: Optional[int] = field(default=None)

    def to_dict(self) -> dict:
        return asdict(self)
