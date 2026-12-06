"""Kinds of small shop Digital Hisaab Kitaab serves, and the starting setup for each.

Every shop keeps the udhaar khata. On top of it each kind gets the pages that fit its work:
a kiryana sells products from stock; a tailor and a dry cleaner take orders that are
ready on a due date. The owner can turn pages on or off in Settings.

Prices below are examples to start from. The owner edits them to their own rates.
"""
from __future__ import annotations

BUSINESS_TYPES = {
    "kiryana": "🛒 Kiryana / general store",
    "tailor": "🧵 Tailor",
    "dry_cleaner": "👔 Dry cleaner / laundry",
    "other": "🏪 Other shop (pharmacy, mobile, hardware…)",
}

# Pages a shop can use; the udhaar pages are always on.
MODULES = {
    "sales": "🧾 Sales / bill",
    "inventory": "📦 Inventory",
    "orders": "🧵 Orders",
    "customers": "👥 Customers",
    "suppliers": "🚚 Suppliers",
    "expenses": "💸 Expenses",
    "reports": "📈 Reports",
}

DEFAULT_MODULES = {
    "kiryana": ["sales", "inventory", "customers", "suppliers", "expenses", "reports"],
    "tailor": ["orders", "customers", "expenses", "reports", "inventory"],
    "dry_cleaner": ["orders", "customers", "inventory", "expenses", "reports"],
    "other": ["sales", "inventory", "customers", "suppliers", "expenses", "reports"],
}

PAY_METHODS = ["cash", "jazzcash", "easypaisa", "bank", "udhaar"]
PAY_LABELS = {"cash": "💵 Cash", "jazzcash": "📱 JazzCash", "easypaisa": "📱 Easypaisa",
              "bank": "🏦 Bank transfer", "udhaar": "📒 Udhaar"}

EXPENSE_CATEGORIES = ["Rent", "Electricity", "Gas", "Salaries / wages", "Transport", "Shop supplies",
                      "Repairs", "Mobile / internet", "Committee", "Tea / food", "Home (owner)", "Other"]

UNITS = ["pcs", "kg", "g", "litre", "ml", "dozen", "pack", "box", "carton", "metre", "suit", "service"]

ORDER_STATUSES = ["received", "in_progress", "ready", "delivered", "cancelled"]
STATUS_LABELS = {"received": "📥 Received", "in_progress": "🛠️ In progress", "ready": "✅ Ready",
                 "delivered": "📦 Delivered", "cancelled": "✖️ Cancelled"}
OPEN_STATUSES = ["received", "in_progress", "ready"]

# Tailor measurements, in inches. Urdu names are the words tailors use.
MEASUREMENTS = {
    "kameez": [("length", "Length", "لمبائی"), ("chest", "Chest", "چھاتی"), ("waist", "Waist", "کمر"),
               ("hip", "Hip / ghera", "گھیرا"), ("shoulder", "Shoulder", "تیرا"),
               ("sleeve", "Sleeve", "بازو"), ("cuff", "Cuff", "کف"), ("collar", "Collar / neck", "گلا")],
    "shalwar": [("shalwar_length", "Shalwar length", "شلوار لمبائی"),
                ("pauncha", "Pauncha (bottom)", "پائنچہ")],
}
MEASURE_KEYS = [k for group in MEASUREMENTS.values() for k, _, _ in group]

# Starting price lists: (name, category, unit, kind, sale_price, cost_price, stock, reorder_level)
PRESETS = {
    "kiryana": [
        ("Atta 10 kg", "Flour & rice", "pack", "product", 1350, 1230, 12, 4),
        ("Basmati rice", "Flour & rice", "kg", "product", 420, 360, 25, 10),
        ("Sugar", "Basics", "kg", "product", 165, 150, 40, 15),
        ("Cooking oil 1 L", "Oil & ghee", "pcs", "product", 560, 450, 18, 6),
        ("Ghee 1 kg", "Oil & ghee", "pack", "product", 590, 530, 10, 4),
        ("Daal chana", "Daal", "kg", "product", 330, 280, 14, 5),
        ("Daal masoor", "Daal", "kg", "product", 310, 265, 9, 5),
        ("Tea 450 g", "Tea & drinks", "pack", "product", 950, 830, 8, 3),
        ("Milk pack 1 L", "Dairy", "pcs", "product", 280, 255, 20, 8),
        ("Eggs", "Dairy", "dozen", "product", 360, 320, 6, 3),
        ("Bread", "Bakery", "pcs", "product", 160, 135, 10, 5),
        ("Soap", "Household", "pcs", "product", 120, 98, 30, 10),
        ("Washing powder 1 kg", "Household", "pack", "product", 450, 390, 7, 3),
        ("Salt", "Basics", "pack", "product", 60, 45, 3, 5),
        ("Biscuits", "Snacks", "pack", "product", 50, 40, 48, 12),
        ("Cold drink 1.5 L", "Tea & drinks", "pcs", "product", 230, 195, 2, 6),
    ],
    "tailor": [
        ("Gents shalwar kameez stitching", "Stitching", "suit", "service", 1800, 0, 0, 0),
        ("Ladies 3-piece stitching", "Stitching", "suit", "service", 2500, 0, 0, 0),
        ("Ladies kameez only", "Stitching", "pcs", "service", 1500, 0, 0, 0),
        ("Kurta", "Stitching", "pcs", "service", 1200, 0, 0, 0),
        ("Waistcoat", "Stitching", "pcs", "service", 3000, 0, 0, 0),
        ("Alteration", "Alteration", "pcs", "service", 300, 0, 0, 0),
        ("Urgent (24 hours) extra", "Extras", "service", "service", 800, 0, 0, 0),
        ("Buttons (set)", "Material", "pack", "product", 150, 90, 40, 10),
        ("Lining cloth", "Material", "metre", "product", 250, 180, 30, 10),
    ],
    "dry_cleaner": [
        ("Shalwar kameez – dry clean", "Dry clean", "suit", "service", 450, 0, 0, 0),
        ("Shalwar kameez – wash & press", "Wash & press", "suit", "service", 250, 0, 0, 0),
        ("Shirt – press only", "Press", "pcs", "service", 60, 0, 0, 0),
        ("Trousers – dry clean", "Dry clean", "pcs", "service", 250, 0, 0, 0),
        ("Coat / blazer – dry clean", "Dry clean", "pcs", "service", 700, 0, 0, 0),
        ("2-piece suit – dry clean", "Dry clean", "suit", "service", 1100, 0, 0, 0),
        ("Bridal / heavy dress", "Dry clean", "pcs", "service", 2500, 0, 0, 0),
        ("Blanket / razai", "Wash", "pcs", "service", 900, 0, 0, 0),
        ("Curtains (per panel)", "Wash", "pcs", "service", 350, 0, 0, 0),
    ],
    "other": [  # a general mix (stationery / mobile accessories); edit or replace with your own
        ("Notebook", "Stationery", "pcs", "product", 120, 95, 40, 10),
        ("Ball pen (box)", "Stationery", "box", "product", 350, 290, 12, 4),
        ("Batteries AA (pair)", "Electrical", "pack", "product", 180, 140, 20, 6),
        ("Phone charger", "Mobile", "pcs", "product", 650, 480, 8, 3),
        ("Data cable", "Mobile", "pcs", "product", 300, 190, 15, 5),
        ("Earphones", "Mobile", "pcs", "product", 450, 320, 3, 4),
        ("Photocopy", "Services", "service", "service", 10, 4, 0, 0),
    ],
}


def modules_for(kind: str, saved: str | None = None) -> list[str]:
    """Pages switched on: the owner's choice if saved, else the default for this kind of shop."""
    if saved is not None:
        return [m for m in saved.split(",") if m in MODULES]
    return list(DEFAULT_MODULES.get(kind, DEFAULT_MODULES["other"]))


def preset_products(kind: str) -> list[dict]:
    cols = ("name", "category", "unit", "kind", "sale_price", "cost_price", "stock", "reorder_level")
    out = []
    for row in PRESETS.get(kind, PRESETS["other"]):
        p = dict(zip(cols, row))
        p["track_stock"] = int(p["kind"] == "product")
        p["active"] = 1
        out.append(p)
    return out
