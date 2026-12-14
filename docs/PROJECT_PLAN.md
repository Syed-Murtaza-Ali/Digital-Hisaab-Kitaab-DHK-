# Digital Hisaab Kitaab: LEAP Technology Project Plan

How the Digital Hisaab Kitaab idea maps onto every stage and deliverable in the LEAP brief, with ready-to-use material for each one.
Items marked **[fill in]** need your own evidence. The brief's rule 7 asks for evidence behind every claim, so don't invent numbers.

**Flow:** Problem → Opportunity → Customer → Technology Solution → Prototype → Validation → Business Model → Demonstration

---

## Stage 1: Problem & Technology Gap

**Problem statement (draft)**
Most kiryana shops in Pakistan still record customer credit (udhaar) in a paper khata. This causes:
- **Forgotten money.** Nobody adds up totals or tracks how old each balance is, so old udhaar quietly becomes bad debt.
- **Awkward collection.** The shopkeeper has to bring up the debt face to face. Many avoid it.
- **Disputes.** "I paid you last week" can't be checked quickly.
- **No visibility.** There is no view of total money stuck in credit, so cash-flow problems with distributors follow.
- **The rest of the shop is on paper too, or in memory.** Sales aren't totalled, stock runs out without warning, a tailor's orders and measurements sit in a diary, and expenses mix with home spending, so the owner can't say whether the shop made a profit this month.

**Existing technology and its limitation**

| Alternative | What it does | Why shopkeepers don't switch |
|---|---|---|
| Paper khata | Fast, familiar, zero cost | No totals, no ageing, no reminders, easy to lose |
| Digital khata apps (e.g. Udhaar Book, Easy Khata, Khatabook/OkCredit in India) **[verify current status and features]** | Typed entries, SMS/WhatsApp reminders | Every entry must be **typed** during a busy counter rush. Years of history stay on paper. Typing Urdu is slow. |
| Excel / notebook photos in WhatsApp | Backup only | No structure, no analysis |
| POS systems | Full billing | Too expensive and complex for small shops |

**Gap:** the digital tools ask the shopkeeper to change how they work. **Digital Hisaab Kitaab works with the habit they already have.** They keep writing on paper and take a photo once a day or once a week.

**Why technology:** reading mixed Urdu/English handwriting was not practical until recent multimodal vision-language models. Those models make zero-typing digitisation possible.

Deliverable → *Problem Identification and Technology Gap Report* (use the sections above plus 3–5 quotes from shop visits).

---

## Stage 2: Ideas & Concept

The brief requires **at least two ideas**, compared with each other:

| Criterion (1–5) | Idea A: Digital Hisaab Kitaab | Idea B **[your second idea]** |
|---|---|---|
| Innovation | 5. No-typing photo digitisation of Urdu handwriting | |
| Customer need | 5. Daily pain for thousands of shops | |
| Technical feasibility | 4. Vision API plus simple analytics | |
| Market potential | 4. Large base; low spending power per shop | |
| **Total** | **18** | |

**Name:** the project began as *KhataLens* (a lens on the khata). Once it covered the whole shop it was renamed **Digital Hisaab Kitaab** (ڈیجیٹل حساب کتاب), the words shopkeepers already use for keeping the shop's accounts.

**Value proposition:** *"Keep writing your khata. Digital Hisaab Kitaab tells you who owes what, reminds them politely in Urdu, and keeps the rest of your hisaab (sales, stock, orders, expenses and profit) on the same phone."*

**Differentiating features:** photo-to-ledger (no typing), Urdu/Roman Urdu support, ageing alerts, explainable risk score, culturally appropriate reminders that the shopkeeper sends themselves; one app for the whole shop, where a part-paid bill or an unpaid order goes into the khata by itself; pages chosen for the shop type (kiryana, tailor, dry cleaner, other); a distributor view built on the same data.

**Target users:** kiryana / general store owners first; also tailors, dry cleaners, pharmacies, mobile and hardware shops; and the FMCG distributors who supply them.

---

## Stage 3: Market Research & Customer Validation (25–30 shops)

**Plan:** each member visits 4 shops in different areas (bazaar, residential, near offices). Bring a printed one-page demo and the app on a phone.

**Interview script (about 10 minutes, in Urdu)**
1. Do you give udhaar? Roughly how many customers have udhaar at any time?
2. How do you record it now (khata / app / memory)? Can we photograph a sample page with names covered?
3. Roughly how much money is out in udhaar right now? How much do you think you never get back?
4. How do you remind people? How do you feel about asking?
5. Have you tried a khata app? Why did you stop, or why not try one?
6. *(Show the demo: photo → table → reminder.)* Would you use this? Which part is most useful?
7. Would you pay Rs 199 / 299 / 499 a month for it? Which features would make you pay?
8. Who else would you trust it from (your distributor, a bank, JazzCash/Easypaisa)?
9. Apart from udhaar, what do you keep track of (sales, stock, orders, expenses)? How do you know whether the shop made a profit this month?
10. *(Tailors / dry cleaners)* How do you record orders, due dates and measurements? How often is an order late or a slip lost?

**Record** each interview in a sheet: shop type, area, credit customers (count), udhaar outstanding (Rs), current method, tried an app (Y/N), would use (1–5), willing price, top feature, quote.

**Metrics for the report** **[fill in]**
- % of shops using paper khata
- median udhaar outstanding and estimated % written off
- % who tried an app and quit, with reasons
- % who would use Digital Hisaab Kitaab (rating 4–5), and willingness-to-pay distribution
- feature ranking → use it to prioritise features (MoSCoW)

**Market sizing:** use a top-down estimate (number of retail outlets in Pakistan from a cited source **[find source]**) × % who give credit (from your survey) × % reachable through smartphones.

---

## Stage 4: Technical Architecture & Data Strategy

The code and README already contain this. Summary for the document:

| Layer | Choice | Why |
|---|---|---|
| Interface | Streamlit (Python) web app, mobile browser | Fast to build, works on phones |
| Vision extraction | Google Gemini (Flash model, **free tier**) with image input and **JSON-schema output** | Reads mixed Urdu/English handwriting at zero cost for the project; the schema keeps fields consistent |
| Analytics | pandas: name merging, FIFO payment matching, ageing buckets, rule-based risk score | Explainable, no training data needed |
| Reminders | Gemini writes Urdu text; offline templates as fallback; `wa.me` click-to-chat | No WhatsApp Business API cost; the human stays in control |
| Shop modules | Per shop type (kiryana, tailor, dry cleaner, other): bills, stock, orders, customers, suppliers, expenses, reports; one generic table layer | Same app serves several kinds of small shop; the owner turns pages on or off |
| Storage | SQLite on a laptop; Neon Postgres online, one database for many shops (every row has a `shop_id`) | Zero setup locally; free hosted Postgres for the live demo |

**Data:** (1) real khata page photos from shop visits, collected with consent and anonymised, each hand-labelled with ground-truth JSON; (2) synthetic pages from `sample_data/make_samples.py` for development.

**Privacy & ethics:**
- Customer names and phone numbers are personal data: get consent, blur them in reports, keep data local.
- A distributor sees only totals per shop (sales, profit, stock, udhaar), never customer names, phone numbers or single bills.
- The risk score is shown only to the shopkeeper, as advice with reasons. Never share it with third parties without consent.
- Reminders are written so they cannot shame or threaten, and the shopkeeper always sends them by hand.

**Limitations:** very poor handwriting or photos, pages with crossed-out lines, customers with the same name, ledger formats where columns rather than words show payments. The review step before saving handles all of these.

---

## Stage 5: Prototype ✅ (this repository)

Meets every requirement in the brief:

| Requirement | Where |
|---|---|
| Main features | Scan → review → credit book → alerts → reminder; plus bills, stock, orders, customers, suppliers, expenses and profit reports for the whole shop |
| Accepts user input | Photo, PDF or camera; voice note or typed sentence; editable table; manual entry; bills, orders with measurements, stock, a photo of a supplier's bill |
| Processes with the proposed tech | Vision AI extraction, analytics, LLM reminder |
| Meaningful output | Who owes what, ageing, risk with reasons, checked Urdu message, daily summary, distributor view; profit and loss, cash book, low-stock and reorder message, late/ready orders, receipts |
| Usable interface | Streamlit app in English or Urdu (right-to-left), light or dark mode |

**Next build steps (suggested owners):**
- [ ] Test on 20+ **real** photographed pages, especially Urdu-script ones (AI/ML lead)
- [x] Customer merge/rename tool for spelling variants (back-end)
- [x] **Whole-shop expansion:** shop types (kiryana, tailor, dry cleaner, other) with bills, inventory, supplier-bill scanning, orders with measurements, customers, suppliers, expenses, reports and Excel backup; partial payments and unpaid orders flow into the udhaar khata (product + back-end)
- [ ] Validate the new pages with 2–3 tailors / dry cleaners, not only kiryanas (research)
- [ ] Barcode scanning with the phone camera for products (front-end)
- [ ] Roman Urdu toggle for reminders (AI/ML)
- [x] Deploy to Streamlit Community Cloud for a shareable link (front-end)
- [x] Language toggle for the UI: English / اردو (UX)
- [x] Dark mode (UX)
- [x] Voice entry and typed sentences ("Aslam ko 500 ka udhaar"), with an offline fallback (AI/ML)
- [x] Say **any** transaction by voice on New bill / Orders: sales, udhaar, payments, expenses, stock bought, supplier payments, orders; checked before saving (AI/ML + product)
- [x] Daily summary to the shopkeeper's own WhatsApp (product)
- [x] Distributor dashboard: sales, profit, stock and udhaar across shops, who to visit first, reorder list; no customer names (product)
- [x] Safety checks on every reminder; failed AI messages fall back to the checked template (AI/ML)
- [ ] Automatic evening summary via the WhatsApp Business API (paid; needs Meta approval)

---

## Stage 6: Testing & Improvement

**Full write-up template:** `docs/TESTING_REPORT.md`. **Shopkeeper test kit:** `docs/USABILITY_TEST.md`.

**Accuracy:** easiest in the app. Read a real page, correct every line against the paper, and save with *🧪 Count this page in the accuracy test* ticked. The **🧪 Accuracy** tab then shows the metrics below, compares models and modes and page languages, and exports a CSV. To re-run the same labelled pages with several models in one go, use `python -m tests.evaluate_extraction sample_data/real --model <id> [--careful]`. Report:

| Metric | Target | Result |
|---|---|---|
| Line recall (lines found / lines on page) | ≥ 90% | **[fill in]** |
| Amount accuracy | ≥ 95% | **[fill in]** |
| Credit vs payment accuracy | ≥ 95% | **[fill in]** |
| Name accuracy | ≥ 85% | **[fill in]** |
| Date accuracy | ≥ 80% | **[fill in]** |
| Seconds per page | < 30 | **[fill in]** |

Break the results down by **page language** (Urdu script / English / Roman Urdu) and **photo quality**. That breakdown is where your improvements come from.

**Usability test (5–8 shopkeepers):** follow `docs/USABILITY_TEST.md`: 5 timed tasks, the System Usability Scale (SUS) in Urdu and English, trust, would-use and willingness to pay. Record the answers in `docs/usability_results.csv` and run `python -m tests.summarize_usability docs/usability_results.csv`.

**Improvement log:** record each change as *what failed → what you changed → new score*. Examples: prompt tweak for Urdu digits, a crop guide for photos, honorific handling in reminders.

**Improvement log so far (real, from testing on 5 Dec 2026):**

| # | What failed | What we changed | Result |
|---|---|---|---|
| 1 | Reading a page took **10–15 minutes** | The Gemini library retried each failed request up to 5× with no time limit, on top of the app's own retries. Turned the library's retries off, added a 75 s request timeout and a 150 s overall budget, and lowered "thinking" in the default fast mode. | **[fill in: new seconds per page]** |
| 2 | Free-tier model often "busy" (HTTP 503) | Automatic retry, then switch to another Flash model; the app shows which model read the page | Reads succeed even when one model is overloaded |
| 3 | A 2-day-old Rs 17,050 boutique bill was rated **Medium risk** ("repaid 0%") | The "repaid little" signal now phases in over the first 30 days | Fresh bills rated Low; old unpaid ones still High |
| 4 | Reminder to "Mrs. Ali Mehdi" would say صاحب | Mrs./Miss/مسز detected → صاحبہ, prefix removed from the greeting | "السلام علیکم علی مہدی صاحبہ" |
| 5 | Sample pages from shops arrived as PDFs (Microsoft Lens, scan apps); the app only took photos | PDF upload: pick a page, read and check it, then the next | PDFs work (6 Dec 2026) |
| 6 | Testing needed hand-typed JSON for every page | Every checked page is logged automatically (AI reading vs. corrected table) → 🧪 Accuracy tab | Labelling = normal use of the app |
| 7 | First real test page took **106.7 s** (target < 30 s), though 6/6 lines were perfect | Added a ⚡ Quick reading mode (minimal AI "thinking"); Quick / Normal / Careful are compared in the Accuracy tab | **[fill in: Quick-mode seconds and accuracy]** |
| 8 | An AI-written reminder could state a wrong amount or an impolite phrase, and the template fallback was unchecked | Every message (AI or template) is checked: amount matches the balance, polite greeting, no threats/interest/penalties, no placeholders, valid number. A failed AI message is replaced by the template automatically; a failed edit blocks the WhatsApp button | Wrong amounts can't be sent by accident |
| 9 | Switching a test shop from kiryana to tailor left only grocery items, so an order had no stitching services to pick | Changing the shop type in Settings now offers that type's example price list | Orders can be taken right after switching |
| 10 | A dry cleaner's default pages hid the price list that its orders are built from | "Price list & stock" is on by default for dry cleaners | Services and rates are editable from day one |
| 11 | On 14 Dec 2026 all three newest Flash models were busy or timed out at the same time, so switching models didn't help | Backups now always include a Flash-Lite model, 3 backups instead of 2 (same 150 s limit), and a plain-words error listing what was tried | Re-test on the live app the same day: the sample page was read by the Flash-Lite backup (gemini-3.5-flash-lite) in 71 s, 7/7 lines, totals right (udhaar Rs 14,000, payments Rs 2,200) |

First real-page test: an Urdu handwritten boutique invoice (7 lines). **All 7 amounts, the item names, the date and the customer name were read correctly; total Rs 17,050 matched the page.**

---

## Stage 7: Business Model

| Item | Proposal (validate in Stage 3) |
|---|---|
| Customer segments | Kiryana stores (primary); tailors, dry cleaners, pharmacies, mobile and hardware shops (secondary: the app now has pages for them) |
| Value proposition | Zero-typing digital khata, money recovered sooner; then one simple app for the whole shop (bills, stock, orders, profit) instead of a register, a diary and memory |
| Channels | Shop-to-shop referrals, FMCG distributor sales reps, WhatsApp/TikTok demos in Urdu |
| Revenue | **Freemium**: free for 5 scans/month and unlimited manual entries. **Pro: about Rs 299/month** for unlimited scans, AI reminders and reports. |
| Partnerships | **FMCG distributors** offer it free to their retailers (it improves retailers' cash flow, so they pay distributors on time). Later, with consent, credit-history data for microfinance/BNPL partners. |
| Key resources | AI API, cloud hosting, field sales, Urdu support |

**Unit cost:** the prototype runs on the Gemini API **free tier**, so development and the demo cost nothing. The free tier has per-minute and per-day request caps and is meant for testing, not for a real product. In the report, explain:
- At launch you would move to a paid tier. Look up the current per-token price of the Flash model you used and multiply by the tokens per page. `resp.usage_metadata` in `khata/llm.py` gives real token counts. Compare the cost of a shop's monthly scans with the Rs 299 price.
- Free-tier data may be used by Google to improve its products, while paid-tier data is not, which matters for customer privacy at launch.
- Fully free alternative for the future: run an open-source vision model on your own server (e.g. through Ollama). Hardware costs replace API costs.

Present this trade-off in the report. It shows real unit-economics thinking.

**Costs:** API usage (above), hosting (about Rs 0–3,000/month at pilot scale), field acquisition (a distributor rep's time), support.

**Scalability:** voice entry and the distributor dashboard are built (see Stage 5). Next: payment links (Raast/JazzCash/Easypaisa) inside the reminder, the automatic evening summary through the WhatsApp Business API, and a credit-scoring partnership. The distributor view is also the **B2B revenue line**: a distributor pays to see which retailers' cash flow is at risk before extending them stock on credit.

---

## Stage 8: Final Demonstration

Pitch deck outline (one slide each, ~10 minutes, every member presents one part):
1. Hook: a photo of a real, messy khata page
2. Problem & market opportunity (survey numbers)
3. Existing apps and why shopkeepers don't switch
4. Digital Hisaab Kitaab: the innovation (photo → smart ledger), then the whole shop on one phone (and why it was renamed from KhataLens)
5. Validation: 25–30 shops, quotes, willingness to pay
6. Architecture & tools
7. **Live demo** (follow the README demo script; keep the offline sample in case the internet fails)
8. Testing results & improvements
9. Business model & unit economics
10. Roadmap, then the team

---

## Roles (8 members)

| Role | Digital Hisaab Kitaab responsibilities |
|---|---|
| Project Manager / Product Lead | Timeline, integration, final report, pitch |
| Market Research Lead | Interview script, 25–30 shop visits, survey analysis |
| UX/UI Lead | Shopkeeper flow, Urdu wording, usability tests |
| Data Acquisition Lead | Collect and anonymise pages, label ground-truth JSON |
| AI/ML Lead | Extraction prompt, accuracy evaluation, model choice and cost |
| Front-End Lead | Streamlit app, deployment |
| Back-End Lead | Ledger logic, storage, WhatsApp integration |
| Business & QA Lead | Business model, pricing, testing report |

With 7 members, combine Front-End and Back-End.

## Suggested timeline (≈14 weeks)

| Weeks | Work | Deliverable |
|---|---|---|
| 1–2 | Problem research, competitor review, second idea | Gap Report |
| 3 | Concept and approval presentation | Concept Proposal |
| 4–6 | Shop visits and data collection | Market Research Report |
| 6–7 | Architecture document | Technical Doc |
| 7–10 | Build on top of this prototype, label real pages | Prototype |
| 10–12 | Accuracy and usability testing, improvements | Testing Report |
| 12–13 | Business model, deck | Business Model Report |
| 14 | Final report, demo, contribution record | Final submission |

Keep an **Individual Contribution Record** from week 1: each member's tasks, commits, shop visits and documents.
