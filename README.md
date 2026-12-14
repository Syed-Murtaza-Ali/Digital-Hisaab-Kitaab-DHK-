# Digital Hisaab Kitaab 📒

> **Formerly KhataLens.** The project started as a khata-photo scanner and grew into a whole-shop app, so it was renamed *Digital Hisaab Kitaab* (ڈیجیٹل حساب کتاب): *hisaab kitaab* is what shopkeepers call keeping the shop's accounts. The repository and the web address (khatalens.streamlit.app) keep the old name.

**The udhaar khata, and the whole small shop, on one phone.**

Digital Hisaab Kitaab started as a smart credit book: a photo of a paper khata becomes a table of who owes what.
It now also runs the rest of a small shop (kiryana, tailor, dry cleaner, pharmacy, mobile shop…):
bills, stock, orders, customers, suppliers, expenses and profit. The udhaar khata stays at its centre:
a bill paid only in part, or an order collected without full payment, goes into the khata by itself.

### The udhaar khata

Shopkeepers photograph a handwritten Urdu / English / Roman Urdu credit page (or upload a scanned PDF).
Digital Hisaab Kitaab reads it with vision AI and gives them:

- a clean table of **who owes what**, which they can check and correct,
- **ageing alerts** (0–30 / 31–60 / 61–90 / 90+ days) and an explainable **risk score** for each customer,
- a polite **Urdu WhatsApp reminder** that opens pre-filled in WhatsApp. Every message is **checked** first (amount matches the balance, polite, no threats or placeholders). If the AI's message fails a check or the AI is down, the saved template is used instead. The shopkeeper presses Send; nothing goes out automatically.

Also:

- **🎤 Voice entry:** say or type *"Aslam ko 500 ka udhaar, Bilal ne 300 diye"*. Typed sentences work even without AI, using built-in rules.
- **🎤 Say any transaction** (on **New bill** and **Orders**): one voice note or sentence such as *"Aslam ko 2 cheeni aur 1 atta diya, 500 cash baqi udhaar, bijli ka bill 4500, Rehman Traders se 10 atta liye"* becomes a bill, an expense and a stock purchase. Gemini matches the items to your price list; you check and edit each one, then **Save all** records them with the shop's rules (stock, udhaar, supplier account, receipt). Kinds: sale, udhaar given, payment received, expense, stock bought, supplier payment, tailor/dry-cleaner order. Without AI, udhaar, payment and expense sentences still work.
- **📅 Daily summary** to the shopkeeper's own WhatsApp: today's udhaar and payments, total outstanding, and who to remind.
- **🚚 Distributor view:** sales, profit, stock and udhaar of every shop a distributor supplies: who to visit first (and why), sales by shop, udhaar by age, items running low (a ready order for the sales rep), and one shop in detail. Totals only, never customer names.
- **🌐 English / اردو** interface (right-to-left Urdu) and **🌙 dark mode**: the sidebar switches, or Auto follows the phone.
- **🧪 Accuracy test page:** every checked page is compared with what the AI read. Quick, Normal and Careful reading modes, models and page languages are compared there.

### The shop

On first use the owner picks the kind of shop. Digital Hisaab Kitaab shows the pages that fit it, with an example price
list to edit (all can be changed in **⚙️ Settings**):

| Page | What it does | On by default for |
|---|---|---|
| 🏠 **Home** | Today's sales and money in, udhaar outstanding, 30-day profit; what needs attention (late orders, low stock, risky customers, supplier dues); 14-day sales chart | everyone |
| 🧾 **New bill** | Pick products (or type an item), discount, pay by cash / JazzCash / Easypaisa / bank / udhaar or part of each. Stock goes down; the unpaid part goes to the customer's khata. WhatsApp receipt in Urdu or English. Cancel a bill (stock and udhaar are put back). | kiryana, other |
| 📦 **Inventory** / **Price list & stock** | Product list with sale and cost prices, stock, reorder level; stock in from suppliers; **scan a supplier's bill** (AI reads the items, you check them, all stock is added in one go); low-stock list with one WhatsApp order per supplier; stock history | all |
| 🧵 **Orders** | Tailor / dry-cleaner orders: items, advance, due date, tailor **measurements** in inches with Urdu names (لمبائی، چھاتی، کمر، تیرا، بازو، گلا، پائنچہ…) saved per customer. Received → in progress → ready (WhatsApp "your order is ready") → delivered; whatever is still owed at delivery goes to the khata. Late and due-soon alerts. | tailor, dry cleaner |
| 👥 **Customers** | One list joining the khata, bills and orders: what each customer owes, spends and orders, last visit, phone, notes, measurements; rename / merge two spellings everywhere | all |
| 🚚 **Suppliers** | What you owe each supplier (purchases − payments), history, WhatsApp | kiryana, other |
| 💸 **Expenses** | Rent, bills, wages, committee…; money taken home is kept apart, not counted as a shop expense | all |
| 📈 **Reports** | Profit and loss (sales − cost of goods − expenses), cash book (galla) by payment method, best sellers, udhaar given vs. collected, sales per day | all |
| ⚙️ **Settings** | Shop type, pages on/off, demo data, **Excel backup** of every record | everyone |

The daily WhatsApp summary also includes today's sales, money in, expenses, orders due and low stock.

LEAP Technology semester project (Data Science for Product Managers).

---

## Run it

```bash
pip install -r requirements.txt
```

Get a **free** Gemini API key at https://aistudio.google.com/apikey (sign in with a Google account; no card needed), then:

```bash
export GEMINI_API_KEY=your-key-here
```

On **Windows PowerShell** use this instead (lasts until you close the window). Or paste the key in the app's sidebar:

```powershell
$env:GEMINI_API_KEY = "your-key-here"
```

```bash
streamlit run app.py
```

Open http://localhost:8501.

**Free tier limits:** Google caps free requests per minute and per day, per model. If you see "Free-tier limit reached", wait a minute or pick another model in the sidebar. You can force a model with `GEMINI_MODEL=<model-id>`.

**No API key?** The app still works for a demo. Pick **Sample page** and click *Read this page* to load a pre-read version of that page. Open **⚙️ Settings → Load full shop demo** to fill the shop with a month of sales, orders, stock, expenses and udhaar (or *Load udhaar demo only*). Reminders then use the built-in Urdu templates. Only reading *your own* photos needs the key.

## Put it online

See **[DEPLOY.md](DEPLOY.md)**: Streamlit Community Cloud for the app, Neon Postgres for the database, shop logins. All free plans.

## 5-minute live demo

1. **⚙️ Settings** → **Load full shop demo** (kiryana), so every page has a month of data.
2. **🏠 Home**: today's sales, udhaar outstanding, profit, and what needs attention.
3. **📷 Scan a page** → upload a real khata page from your shop visits → **Read this page** → fix any low-confidence line → **Save to credit book**.
4. **📊 Credit book**: total outstanding, overdue alerts, the ageing chart and the risk column with its plain-language reason. Move **Today's date** forward a month in the sidebar: balances age and risk rises.
5. **💬 Reminders** → a high-risk customer → **Write reminder** → **Open in WhatsApp**.
6. **🧾 New bill**: 2 items, customer pays part now → the rest appears in the khata, stock goes down, WhatsApp receipt.
7. **📈 Reports**: profit and loss and the cash book for the last 30 days.
8. *(Optional)* **Settings → shop type: Tailor** → **🧵 Orders**: an order with measurements, marked ready → "your order is ready" on WhatsApp.
9. *(Optional)* Sidebar **View as → 🚚 Distributor** → **Load demo network**: which shops to visit first, and why.

## How it works

```
 khata photo / PDF / voice ─► Gemini (structured JSON) ─► shopkeeper checks & edits ─┐
 new bill · order delivered · manual entry ─► unpaid part ───────────────────────────┤
                                                                                     ▼
                                              udhaar khata (entries table, per shop)
                                                                                     │
      ledger.py: merge names ─► FIFO payment matching ─► ageing buckets ─► risk score
                                                                                     │
     reminders.py: Urdu message (AI, checked; template fallback) ─► wa.me link (sent by hand)

 bills, stock in, orders, expenses, supplier payments ─► shop tables (per shop)
      shop.py ─► stock & low-stock reorder · cash book · profit and loss · customer directory
             ─► home "needs attention" · daily WhatsApp summary · distributor totals (no names)

 storage.py: Neon Postgres online (DATABASE_URL), local SQLite file otherwise
```

| File | Role |
|---|---|
| `khata/ui.py` | Look and feel: theme CSS, KPI cards, risk badges, WhatsApp preview, ageing chart |
| `.streamlit/config.toml` | Theme colours; hides the Deploy button; turns off usage telemetry |
| `khata/llm.py` | Gemini client: model auto-pick, JSON and text calls, friendly errors |
| `khata/extract.py` | Vision prompts: khata page → entries; supplier bill → items |
| `khata/pages.py` | PDF → page images (pypdfium2) |
| `khata/voice.py` | Voice note / sentence → ledger lines (Gemini audio; offline rule parser) |
| `khata/transactions.py` | Voice note / sentence → any shop transaction (sale, udhaar, payment, expense, purchase, supplier payment, order): understand, match to products, check, save |
| `khata/insights.py` | Daily WhatsApp summary; udhaar table per shop; demo shop network |
| `app.py` | Common setup (language, theme, sign-in, sidebar), then the page menu for this shop type |
| `khata/views/` | One file per page: `home`, `sales`, `inventory`, `orders`, `customers`, `suppliers`, `expenses`, `reports`, `settings`, `udhaar` (scan, credit book, reminders, add entry, accuracy), `distributor`; `common.py` holds shared helpers |
| `khata/biz.py` | Shop types, which pages each gets, example price lists, payment methods, tailor measurements, order statuses |
| `khata/shop.py` | Shop rules: bills and stock, orders and delivery, cash book, profit and loss, supplier balances, customer directory, receipts and WhatsApp messages, demo shops |
| `khata/i18n.py`, `khata/i18n_shop.py` | English / Urdu interface text |
| `khata/metrics.py` | Reading accuracy: AI lines vs. checked lines |
| `khata/schema.py` | JSON schema for one ledger line |
| `khata/ledger.py` | Balances, FIFO ageing, 0–100 risk score with reasons |
| `khata/reminders.py` | Urdu reminder (AI + templates), safety checks, Pakistani number → WhatsApp link |
| `khata/storage.py` | Storage: Neon Postgres when `DATABASE_URL` is set, else local SQLite; data kept per shop. Shop tables (products, stock moves, sales, expenses, customers, orders, suppliers, supplier payments) are defined once and created on both. |
| `khata/config.py` | Reads Streamlit Cloud secrets; shop sign-in |
| `sample_data/` | Demo pages + ground truth; `make_samples.py` regenerates them |
| `tests/` | 66 automated tests: ledger, storage (SQLite + Postgres), metrics, voice, reminders, **shop rules** (`test_shop.py`), Urdu coverage |
| `tests/evaluate_extraction.py` | Batch accuracy test on labelled pages, any model/mode |
| `tests/summarize_usability.py` | SUS score and task results from the shopkeeper tests |
| `docs/TESTING_REPORT.md`, `docs/USABILITY_TEST.md` | Testing Report template; shopkeeper test kit (Urdu/English) |

### Risk score (0–100, explainable)

| Points | Signal |
|---|---|
| 40 | Age of the oldest unpaid udhaar (full at 90+ days) |
| 25 | Days without any payment while money is owed (full at 60+) |
| 20 | Share of all udhaar never repaid |
| 15 | Balance compared with the shop's median balance (full at 3×) |

≥60 = **High**, 35–59 = **Medium**, otherwise **Low**. The weights are a starting hypothesis. Tune them with what shopkeepers tell you in validation interviews, and say so in the report.

## Measuring accuracy (Stage 6)

**In the app (easiest):** read a real page, correct every line against the paper, and save with *🧪 Count this page in the accuracy test* ticked. The **🧪 Accuracy** tab shows how many lines were found and how many names, amounts, udhaar/payment types and dates were right. It also shows seconds per page and compares models, modes, page languages and sources, with a CSV export for the report.

**From the command line,** to re-run the same labelled pages with several models: put photos or PDFs in `sample_data/real/`, add a hand-typed `<name>.json` (for a PDF page: `<name>.p<N>.json`) in the format of `sample_data/page1.json`, then:

```bash
python -m tests.evaluate_extraction sample_data/real --model gemini-2.5-flash-lite --careful
```

Each run is appended to `eval_runs.csv` for comparison.

**Shopkeeper usability test:** see `docs/USABILITY_TEST.md`, then `python -m tests.summarize_usability docs/usability_results.csv`.

Unit tests: `python -m pytest tests`. The report template is in `docs/TESTING_REPORT.md`.

## Privacy

- Photos are sent to Google's Gemini API only for reading and are not stored by the app. The ledger, and the accuracy-test log (AI reading vs. corrected lines), stay in the app's own database: a local SQLite file, or Neon online.
- **Free-tier caution:** Google's terms have allowed free-tier prompts and images to be used to improve its products, unlike the paid tier. Check the current terms. For testing, use pages with names and numbers covered, or the synthetic sample pages.
- Reminders are never sent automatically.
- A distributor sees only totals per shop (sales, profit, stock, udhaar). Customer names, phone numbers and single bills never leave the shop's own account.
- Collect pages from shops only with the owner's consent. Blur or replace customer names and phone numbers before anything goes in the report or the slides.

- **⚙️ Settings → Backup** downloads every record of the shop as one Excel file. Keep a copy; it is also how a shop leaves the app with its data.

Uses the Google Gemini API (free tier, Flash models, vision and JSON output), Streamlit, pandas, Pillow and openpyxl.
