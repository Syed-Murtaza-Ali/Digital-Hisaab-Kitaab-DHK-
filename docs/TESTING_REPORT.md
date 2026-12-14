# Digital Hisaab Kitaab: Testing Report (Stage 6)

> Skeleton: everything in **[brackets]** is filled in after the tests. Numbers come from the
> app's **🧪 Accuracy** tab (export CSV) and from `python -m tests.summarize_usability`.

## 1. What we tested and why

| Question | How we test it | Target |
|---|---|---|
| Does the AI read khata pages correctly? | Reading-accuracy test on real pages (§3) | Amounts ≥ 95%, lines found ≥ 90% |
| Is it fast enough to beat typing? | Seconds per page, by model and mode (§4) | < 30 s per page |
| Can a shopkeeper use it without help? | Usability test with 5–8 shopkeepers (§5) | SUS ≥ 68, every task ≥ 80% success |
| Are the ledger and shop rules right (bills, stock, orders, profit)? | Automated unit tests (§2) | All pass |

## 2. Automated tests

`python -m pytest tests` runs **[66]** tests on every change (on SQLite and on Postgres). They cover:

- the risk score, FIFO ageing, name merging and Urdu honorifics/titles in reminders;
- WhatsApp number formatting;
- storage on both SQLite and Postgres (Neon), including keeping shops apart and handling bad dates;
- the accuracy metrics themselves, so the numbers in §3 can be trusted;
- PDF page splitting and the SUS formula;
- the offline sentence parser ("Aslam ko 500 ka udhaar…"), reminder safety checks (wrong amount, threats,
  placeholders) and the AI-to-template fallback;
- the daily summary figures and the distributor overview: sales, profit, stock and udhaar per shop, health reasons, and shops that only use the udhaar khata (no customer names leave a shop);
- the shop rules: a bill lowers stock and puts the unpaid part in the khata; cancelling a bill puts both back;
  udhaar needs a customer name; an order's advance, balance and delivery (the rest goes to the khata); late-order
  alerts; stock in and supplier balances; profit and loss (owner's drawings kept apart) and the cash book;
  merging customer spellings; receipts and WhatsApp messages; demo data for every shop type;
- saying any transaction: items matched to the price list (a short name like "atta" finds "Atta 10 kg", but "Surf" never becomes "Sugar"), missing names/amounts/prices block the save, and each kind is saved with the shop rules (bill → stock and udhaar, purchase → stock, cost price and supplier balance, expense, payment, order); the offline rules for udhaar, payments and expenses;
- that every interface text has an Urdu translation.

Result: **[all pass]**.

## 3. Reading accuracy

**Test set:** **[N]** real pages from **[M]** shops, collected with the owners' consent.

| | Count |
|---|---|
| Urdu script | [ ] |
| Roman Urdu / English | [ ] |
| Mixed | [ ] |
| Photo / PDF scan | [ ] / [ ] |
| Neat / messy (crossed-out lines, smudges, folded paper) | [ ] / [ ] |

**Method.** Each page was read by the app. A team member then checked every line against the
paper and corrected the table (names, amounts, udhaar or payment, dates), adding missed lines and
deleting invented ones. The app compares the AI's reading with the corrected, saved table. The
corrected table is our **ground truth**.

**Metrics:**

- *Lines found (recall)*: true lines the AI found.
- *No invented lines (precision)*: AI lines that were real.
- *Field accuracy*: correct names, amounts, types and dates, out of **all** true lines. A missed
  line counts as wrong, so this is the honest "how much did the shopkeeper have to type" number.
- *No fix needed*: lines where every field was right.

| Metric | Target | Result |
|---|---|---|
| Lines found | ≥ 90% | **[ ]** |
| No invented lines | ≥ 95% | **[ ]** |
| Amounts | ≥ 95% | **[ ]** |
| Udhaar vs payment | ≥ 95% | **[ ]** |
| Names | ≥ 85% | **[ ]** |
| Dates | ≥ 80% | **[ ]** |
| Lines with no fix needed | — | **[ ]** |

**By page language** (Accuracy tab → Group by → Page language): **[paste table]**

**Error analysis:** look at the full-log CSV, list each wrong field and group the errors. Typical
groups: Urdu digits, similar-looking names, payments read as udhaar, a missing year, crossed-out
lines, totals read as a customer line.

| Error type | Count | Example (anonymised) | Fix tried |
|---|---|---|---|
| [ ] | [ ] | [ ] | [ ] |

## 4. Speed and model comparison

Run the same 5–10 pages with each setting (sidebar → 🤖 AI settings → Model; Careful mode on or off).

| Model | Mode | Pages | Avg seconds | Amounts | No fix needed |
|---|---|---|---|---|---|
| [default flash] | quick | | | | |
| [default flash] | normal | 1 | 106.7 | 100% | 100% |
| [default flash] | careful | | | | |
| [flash-lite] | quick | | | | |

**Decision:** **[which setting is the default, and why: e.g. "fast mode is X s quicker and only Y% less accurate"]**

## 5. Usability test with shopkeepers

Protocol: `docs/USABILITY_TEST.md`. Participants: **[N]** shopkeepers (**[shop types]**).

**[paste the output of `python -m tests.summarize_usability docs/usability_results.csv`]**

Key observations (anonymised quotes):
- [ ]

## 6. Improvements made because of testing

Format: *what failed → what we changed → result after re-testing*. The first entries come from
our own testing; add the ones from §3–§5.

| # | What failed | What we changed | Result |
|---|---|---|---|
| 1 | A read took 10–15 min | Library retries off, 75 s timeout, 150 s budget, less "thinking" in fast mode | [first real page: 121 s → **[new]** s] |
| 2 | Free model often busy (HTTP 503) | Retry, then automatic switch to another Flash model | Reads succeed when one model is overloaded |
| 3 | 2-day-old bill rated Medium risk | "Repaid little" signal phases in over 30 days | Fresh bills Low, old unpaid High |
| 4 | Reminder to "Mrs. …" used صاحب | Female titles → صاحبہ | Correct greeting |
| 5 | Shops scan with Microsoft Lens / CamScanner, which make PDFs, not photos | PDF upload, read one page at a time | PDFs accepted |
| 6 | First real page: 6/6 lines perfect but **106.7 s** | ⚡ Quick reading mode; modes compared in the Accuracy tab | [Quick: __ s, __% perfect] |
| 7 | AI reminder could state a wrong amount | Checks on every message; failed AI message → checked template | Wrong amounts blocked |
| 8 | After switching a shop to "tailor", no stitching services to pick in an order | Settings offers the new type's example price list | Orders work right after the switch |
| 9 | Dry-cleaner shops had the price list switched off by default, but orders need it | Price list on by default for dry cleaners | Rates editable from day one |
| 10 | On 14 Dec 2026 the three newest Flash models were all busy (503) or timed out (504) at once, so the automatic switch had nothing healthy to switch to | Backups now always include a Flash-Lite model (which runs separately), 3 backups instead of 2 within the same 150 s limit, and the error lists in plain words which models were tried and why | Re-test on the live app the same day: the sample page was read by the Flash-Lite backup (gemini-3.5-flash-lite) in 71 s, 7/7 lines, totals right (udhaar Rs 14,000, payments Rs 2,200) |
| [ ] | | | |

## 7. Limitations

- Ground truth comes from our own careful checking; a second checker on a sample of pages would
  measure our labelling error.
- The test set is small (**[N]** pages) and comes from **[city]** only.
- Free-tier Gemini speed varies with Google's load, so times are indicative.
- [ ]

## 8. Ethics and privacy

Consent was obtained from every shop owner. Customer names and numbers are blurred in all figures.
Raw photos and the full-log CSV stay off the public repository. Free-tier AI requests may be used
by Google to improve its products, which is why only consenting shops' pages were used.
