"""Generate demo khata pages (images + ground-truth JSON) for testing and live demos.

Real handwritten pages collected during shop visits should be added to
sample_data/real/ with a matching <name>.json ground-truth file.
"""
import json
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = Path(__file__).parent
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

PAGES = {
    "page1": [
        ("Aslam bhai", "0300-1234567", "2026-08-14", "credit", 2450, "aata 20kg, ghee"),
        ("Nasreen baji", "0321-7654321", "2026-08-20", "credit", 1200, "doodh, cheeni"),
        ("Aslam bhai", None, "2026-09-02", "payment", 1000, None),
        ("Bilal", "0333-5550001", "2026-09-10", "credit", 3800, "rice 10kg, daal, oil"),
        ("Nasreen baji", None, "2026-09-25", "payment", 1200, None),
        ("Rashid sahab", "0345-9988776", "2026-10-01", "credit", 5600, "monthly rashan"),
        ("Bilal", None, "2026-10-18", "credit", 950, "soap, surf"),
    ],
    "page2": [
        ("Rashid sahab", None, "2026-10-28", "payment", 2000, None),
        ("Zainab", "0312-4445566", "2026-11-03", "credit", 780, "biscuit, chai patti"),
        ("Aslam bhai", None, "2026-11-08", "credit", 1650, "cooking oil 5L"),
        ("Kamran", "0301-2223334", "2026-11-15", "credit", 4200, "rashan"),
        ("Zainab", None, "2026-11-22", "payment", 500, None),
        ("Nasreen baji", None, "2026-11-25", "credit", 640, "anday, double roti"),
        ("Kamran", None, "2026-12-01", "payment", 1000, None),
    ],
}


def render(name, rows, seed):
    rnd = random.Random(seed)
    W, H = 1240, 1650
    img = Image.new("RGB", (W, H), (246, 240, 222))
    d = ImageDraw.Draw(img)
    for y in range(160, H, 64):  # ruled lines
        d.line([(40, y), (W - 40, y)], fill=(170, 190, 215), width=2)
    d.line([(150, 0), (150, H)], fill=(215, 120, 120), width=3)
    big = ImageFont.truetype(FONT, 46)
    f = ImageFont.truetype(FONT, 34)
    d.text((420, 60), "KHATA  -  Madina Store", font=big, fill=(30, 30, 90))
    y = 182
    for cust, phone, dt, kind, amt, items in rows:
        dd, mm = dt[8:10], dt[5:7]
        label = f"{cust}" + (f" ({phone})" if phone else "")
        detail = items if items else "jama"
        amount = f"{amt}/-" if kind == "credit" else f"- {amt} jama"
        x = 60 + rnd.randint(-6, 6)
        ink = (20, 30, 110) if kind == "credit" else (20, 110, 40)
        d.text((x, y), f"{dd}/{mm}", font=f, fill=ink)
        d.text((x + 140, y + rnd.randint(-4, 4)), label, font=f, fill=ink)
        y += 52
        d.text((x + 170, y), detail, font=f, fill=ink)
        d.text((W - 330 + rnd.randint(-10, 10), y), amount, font=f, fill=ink)
        y += 76
    img = img.rotate(rnd.uniform(-2, 2), expand=False, fillcolor=(80, 70, 60))
    img = img.filter(ImageFilter.GaussianBlur(0.8))
    img.save(HERE / f"{name}.jpg", quality=85)
    truth = [dict(customer_name=c, phone=p, date=dt, entry_type=k, amount=a, items=i,
                  raw_text="", confidence=1.0, source="demo")
             for c, p, dt, k, a, i in rows]
    (HERE / f"{name}.json").write_text(json.dumps({"entries": truth}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    for i, (n, r) in enumerate(PAGES.items()):
        render(n, r, i)
    print("wrote", ", ".join(PAGES))
