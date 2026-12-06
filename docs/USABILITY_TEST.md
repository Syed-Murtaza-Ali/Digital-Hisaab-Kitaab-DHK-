# Digital Hisaab Kitaab: shopkeeper usability test kit

**Goal:** check that a real shopkeeper can use Digital Hisaab Kitaab without help, and measure it.
**Who:** 5–8 shopkeepers (kiryana, general store, stationery, boutique), plus 2–3 tailors or dry
cleaners for tasks T8–T9. Choose the matching shop type on the first screen. Five users already
show most usability problems, so 5 is the minimum and 8 is good.
**Time:** about 15 minutes per shop.
**Team roles:** one person guides and reads the tasks; one person times the tasks and takes notes.
Do **not** help during a task unless the shopkeeper is stuck for more than 2 minutes. Getting
stuck is a result too.

Record every session in `docs/usability_results.csv` (copy `usability_results_template.csv`),
then run:

```bash
python -m tests.summarize_usability docs/usability_results.csv
```

---

## Before you start

- [ ] A phone with the live app open (khatalens.streamlit.app), signed in with a **test shop ID**,
      not a real shop's. Load the demo: ⚙️ **Settings** → **Load full shop demo**.
- [ ] A printed **test khata page**: print `sample_data/page2.jpg`, or use the shopkeeper's own
      page if they agree. Don't keep a photo of their page unless they say yes.
- [ ] A stopwatch (the phone's clock app), this sheet and a pen.
- [ ] Ask for consent (below). If they say no, thank them and leave.

### Consent (read aloud)

> **English:** We are university students testing an app for shopkeepers. We are testing the
> app, not you; there are no wrong answers. It takes about 15 minutes. We won't record your
> name or your customers' names. You can stop at any time. Is that OK?
>
> **اردو:** ہم یونیورسٹی کے طالب علم ہیں اور دکانداروں کے لیے ایک ایپ آزما رہے ہیں۔ ہم ایپ کو
> جانچ رہے ہیں، آپ کو نہیں، کوئی جواب غلط نہیں ہے۔ تقریباً 15 منٹ لگیں گے۔ ہم آپ کا یا آپ کے
> گاہکوں کا نام نہیں لکھیں گے۔ آپ جب چاہیں رک سکتے ہیں۔ کیا یہ ٹھیک ہے؟

### Background questions (write the answers in the CSV)

1. Type of shop. (`shop_type`)
2. Age group: under 30 / 30–45 / over 45. (`age_band`)
3. How do you keep udhaar (and sales, stock or orders) today: register, diary, app, memory? (`current_method`)
4. How comfortable are you with smartphone apps, from 1 (not at all) to 5 (very)? (`phone_comfort`)

---

## Tasks

Read each task aloud and start the stopwatch. Stop it when the success condition is met or the
user gives up. Write `1` for success without help, `0.5` for success after one hint, and `0`
for failure or giving up. Note where they hesitated.

| # | Task (say this) | Success when… | CSV columns |
|---|---|---|---|
| T1 | "Take a photo of this khata page and let the app read it." | The table of lines appears | `t1_success`, `t1_seconds` |
| T2 | "One line is wrong: change [name]'s amount to [the amount on paper]. Then save." | The correct amount is saved | `t2_success`, `t2_seconds` |
| T3 | "How much udhaar is outstanding in total? Who is the most risky customer?" | They say both correctly | `t3_success`, `t3_seconds` |
| T4 | "Send that customer a polite reminder on WhatsApp." (Stop before they press Send in WhatsApp.) | WhatsApp opens with the message | `t4_success`, `t4_seconds` |
| T5 | "Bilal just paid Rs 500. Record it." | The payment appears in the book | `t5_success`, `t5_seconds` |
| T6 | "Now say it instead: record a voice note: *Kamran ko 300 ka udhaar*." (Add entry page) | The line appears and is saved | `t6_success`, `t6_seconds` |
| T7 | "Switch the app to Urdu." Then ask: "Which language do you prefer for the app?" | They find اردو in the sidebar | `t7_success`, `t7_seconds`; answer in `notes` |
| T8 | **Kiryana / general store:** "Make a bill for 2 packs of sugar. The customer pays Rs 200 now; the rest is udhaar." **Tailor / dry cleaner:** "Take an order for one suit, Rs 500 advance, ready in a week." | The bill (or order) is saved and the udhaar shows in the credit book (or the order is on the Orders list) | `t8_success`, `t8_seconds` |
| T9 | **Kiryana:** "Which items are running low? Send the order to the supplier." **Tailor / dry cleaner:** "Order #… is ready. Tell the customer on WhatsApp." | WhatsApp opens with the order message | `t9_success`, `t9_seconds` |

**Observation notes:** what confused them, which words they didn't understand, and anything they
said aloud. Write a short summary in `notes`.

---

## After the tasks: questionnaire

### A. System Usability Scale (SUS)

This is the standard 10-question usability survey. Read each statement; the shopkeeper answers
from **1 = strongly disagree** to **5 = strongly agree**. Write the numbers in `sus1`…`sus10`.
Don't change the order or the wording: the score formula depends on it.

| # | English | اردو |
|---|---|---|
| 1 | I think I would like to use this app often. | میرا خیال ہے میں یہ ایپ اکثر استعمال کرنا چاہوں گا۔ |
| 2 | I found the app unnecessarily complex. | یہ ایپ بلا وجہ پیچیدہ لگی۔ |
| 3 | I thought the app was easy to use. | یہ ایپ استعمال میں آسان لگی۔ |
| 4 | I think I would need help from a technical person to use this app. | اس ایپ کو چلانے کے لیے مجھے کسی ماہر کی مدد چاہیے ہوگی۔ |
| 5 | I found the different parts of the app worked well together. | ایپ کے مختلف حصے آپس میں اچھی طرح جڑے ہوئے لگے۔ |
| 6 | I thought there was too much inconsistency in the app. | ایپ میں بہت زیادہ بے ترتیبی لگی۔ |
| 7 | I think most people would learn to use this app very quickly. | میرا خیال ہے زیادہ تر لوگ یہ ایپ بہت جلدی سیکھ لیں گے۔ |
| 8 | I found the app very awkward to use. | ایپ استعمال کرنا بہت مشکل اور عجیب لگا۔ |
| 9 | I felt very confident using the app. | ایپ استعمال کرتے ہوئے مجھے پورا اعتماد تھا۔ |
| 10 | I needed to learn a lot of things before I could get going with this app. | اس ایپ کو شروع کرنے سے پہلے مجھے بہت کچھ سیکھنا پڑا۔ |

### B. Product questions

| CSV column | Question (English / اردو) | Answer format |
|---|---|---|
| `trust_ai` | Would you trust the amounts the app reads, after checking them? / کیا آپ چیک کرنے کے بعد ایپ کی پڑھی ہوئی رقموں پر بھروسہ کریں گے؟ | 1–5 |
| `would_use` | Would you use this instead of, or next to, your register? / کیا آپ یہ اپنے رجسٹر کی جگہ یا ساتھ استعمال کریں گے؟ | 1–5 |
| `pay_rs_month` | What is the most you would pay per month? / آپ مہینے کے زیادہ سے زیادہ کتنے روپے دیں گے؟ | Rs (0 if nothing) |
| `best_feature` | What did you like most? / سب سے اچھا کیا لگا؟ | text |
| `missing` | What is missing or should change? / کیا کمی ہے یا کیا بدلنا چاہیے؟ | text |

---

## Reading the results

- **SUS:** 68 is the average across many products. Over 80 is excellent and under 50 means
  serious problems. With 5–8 users, report the mean **and** the range, and don't over-claim.
- **Task success:** any task under 80% success is a design problem. Fix it, re-test with 2–3
  shopkeepers, and log the change in the Improvement log in `PROJECT_PLAN.md`.
- **Willingness to pay** feeds the Business Model report. Compare the median with your
  planned monthly fee.
- Never put real customer names, phone numbers or shop photos in the report without consent.
