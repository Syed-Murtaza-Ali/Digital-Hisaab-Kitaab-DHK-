"""Urdu for the shop pages (sales, stock, orders, customers, suppliers, expenses, reports, settings).

Kept apart from i18n.py so each file stays readable; i18n.UR includes everything here.
Words are the ones used in shops: بل، اسٹاک، آرڈر، گلہ، خرچہ، ایڈوانس.
"""

UR_SHOP = {
    # ---- menu and page titles
    "Home": "ہوم", "Shop": "دکان", "Udhaar khata": "ادھار کھاتہ", "More": "مزید",
    "New bill": "نیا بل", "Orders": "آرڈر", "Inventory": "اسٹاک", "Price list & stock": "ریٹ لسٹ اور اسٹاک",
    "Customers": "گاہک", "Suppliers": "سپلائر", "Expenses": "خرچے", "Reports": "رپورٹ",
    "Scan a page": "صفحہ اسکین کریں", "Credit book": "ادھار کھاتہ", "Reminders": "یاد دہانی",
    "Add entry": "اندراج کریں", "Accuracy test": "درستگی کا ٹیسٹ", "Settings": "سیٹنگز",
    "Distributor view": "ڈسٹری بیوٹر ویو",
    "Udhaar, sales, stock and orders: your whole shop on one phone.":
        "ادھار، فروخت، اسٹاک اور آرڈر: پوری دکان ایک فون پر۔",

    # ---- page subtitles
    "Sales, stock, udhaar and profit: your whole dukaan in one place":
        "فروخت، اسٹاک، ادھار اور منافع: پوری دکان ایک جگہ",
    "Sales, stock, udhaar and profit: your whole shop in one place":
        "فروخت، اسٹاک، ادھار اور منافع: پوری دکان ایک جگہ",
    "Orders, measurements, udhaar and profit: your whole shop in one place":
        "آرڈر، ناپ، ادھار اور منافع: پوری دکان ایک جگہ",
    "Orders, collections, udhaar and profit: your whole shop in one place":
        "آرڈر، وصولی، ادھار اور منافع: پوری دکان ایک جگہ",
    "Make a bill · take payment · udhaar goes to the khata by itself":
        "بل بنائیں · رقم لیں · ادھار خود کھاتے میں چلا جاتا ہے",
    "Know what's on the shelf, what it's worth and what to reorder":
        "شیلف پر کیا ہے، اس کی مالیت کتنی ہے اور کیا منگوانا ہے",
    "Take orders · know what's due · tell customers when it's ready":
        "آرڈر لیں · کیا دینا ہے دیکھیں · تیار ہونے پر گاہک کو بتائیں",
    "Every customer: what they owe, what they buy, how to reach them":
        "ہر گاہک: کتنا دینا ہے، کیا خریدتا ہے، کیسے رابطہ کریں",
    "What you owe your suppliers, and every purchase and payment":
        "سپلائروں کا کتنا دینا ہے، اور ہر خریداری اور ادائیگی",
    "Write down every expense, so you know your real profit": "ہر خرچہ لکھیں، تاکہ اصل منافع معلوم ہو",
    "Is the shop making money? Where does it come from and go?": "دکان منافع میں ہے؟ پیسہ کہاں سے آتا اور کہاں جاتا ہے؟",
    "Snap your khata page: the AI reads every line, you check it":
        "کھاتے کے صفحے کی تصویر لیں: AI ہر لائن پڑھتا ہے، آپ چیک کرتے ہیں",
    "Who owes what, for how long, and who to remind first": "کس کا کتنا ادھار ہے، کب سے، اور پہلے کس کو یاد دلانا ہے",
    "Polite, checked WhatsApp reminders and your daily summary": "شائستہ، چیک شدہ واٹس ایپ یاد دہانی اور روزانہ کا حساب",
    "Speak, type a sentence or fill the form": "بولیں، جملہ لکھیں یا فارم بھریں",
    "How well does the AI read your pages?": "AI آپ کے صفحے کتنی درستگی سے پڑھتا ہے؟",

    # ---- shop types and pages (biz.py)
    "🛒 Kiryana / general store": "🛒 کریانہ / جنرل اسٹور", "🧵 Tailor": "🧵 درزی",
    "👔 Dry cleaner / laundry": "👔 ڈرائی کلینر / لانڈری",
    "🏪 Other shop (pharmacy, mobile, hardware…)": "🏪 کوئی اور دکان (فارمیسی، موبائل، ہارڈویئر…)",
    "🧾 Sales / bill": "🧾 فروخت / بل", "📦 Inventory": "📦 اسٹاک", "🧵 Orders": "🧵 آرڈر",
    "👥 Customers": "👥 گاہک", "🚚 Suppliers": "🚚 سپلائر", "💸 Expenses": "💸 خرچے", "📈 Reports": "📈 رپورٹ",
    "💵 Cash": "💵 نقد", "📱 JazzCash": "📱 جاز کیش", "📱 Easypaisa": "📱 ایزی پیسہ",
    "🏦 Bank transfer": "🏦 بینک ٹرانسفر", "📒 Udhaar": "📒 ادھار",
    "📥 Received": "📥 وصول ہوا", "🛠️ In progress": "🛠️ کام جاری", "✅ Ready": "✅ تیار",
    "📦 Delivered": "📦 دے دیا", "✖️ Cancelled": "✖️ منسوخ",
    "Rent": "کرایہ", "Electricity": "بجلی", "Gas": "گیس", "Salaries / wages": "تنخواہیں / مزدوری",
    "Transport": "کرایہ گاڑی / ٹرانسپورٹ", "Shop supplies": "دکان کا سامان", "Repairs": "مرمت",
    "Mobile / internet": "موبائل / انٹرنیٹ", "Committee": "کمیٹی", "Tea / food": "چائے / کھانا",
    "Home (owner)": "گھر کا خرچ (مالک)", "Other": "دیگر",
    "Kameez": "قمیض", "Shalwar": "شلوار",
    "Today": "آج", "This week": "اس ہفتے", "This month": "اس مہینے", "Last month": "پچھلا مہینہ",
    "Last 30 days": "پچھلے 30 دن", "This year": "اس سال",

    # ---- home
    "Welcome! What kind of shop is this?": "خوش آمدید! یہ کس قسم کی دکان ہے؟",
    "Digital Hisaab Kitaab sets up the right pages for you. You can change this later in Settings.":
        "ڈیجیٹل حساب کتاب آپ کے لیے صحیح صفحے لگا دیتا ہے۔ بعد میں سیٹنگز میں بدل سکتے ہیں۔",
    "Shop type": "دکان کی قسم", "Add a starter price list I can edit": "شروع کے لیے ریٹ لسٹ ڈال دیں (بعد میں بدل سکتا ہوں)",
    "Fill the shop with a month of demo data (to try the app)": "آزمانے کے لیے ایک مہینے کا نمونہ ڈیٹا ڈال دیں",
    "Start": "شروع کریں",
    "Sales today": "آج کی فروخت", "{n} bills": "{n} بل", "Open orders": "کھلے آرڈر",
    "{n} ready to collect": "{n} لینے کے لیے تیار", "Money in today": "آج گلے میں آیا",
    "cash, JazzCash, Easypaisa, bank": "نقد، جاز کیش، ایزی پیسہ، بینک", "Udhaar outstanding": "بقایا ادھار",
    "Profit, last 30 days": "منافع، پچھلے 30 دن", "after expenses": "خرچوں کے بعد", "before expenses": "خرچوں سے پہلے",
    "Needs attention": "توجہ کریں", "The most useful things to do today": "آج کے سب سے ضروری کام",
    "Late": "دیر", "was due {d}": "{d} کو دینا تھا", "Due soon": "جلد دینا ہے", "due {d}": "{d} کو دینا ہے",
    "{n} orders are ready: tell the customers to collect them": "{n} آرڈر تیار ہیں: گاہکوں کو لینے کا بتائیں",
    "Running low: {items}": "ختم ہو رہا ہے: {items}", "Reorder stock": "سامان منگوائیں",
    "Remind these customers: {names}": "ان گاہکوں کو یاد دلائیں: {names}", "Send reminders": "یاد دہانی بھیجیں",
    "You owe suppliers {amount}": "سپلائروں کا {amount} دینا ہے", "All clear": "سب ٹھیک ہے",
    "Nothing urgent today.": "آج کوئی ضروری کام نہیں۔", "Quick actions": "فوری کام", "New order": "نیا آرڈر",
    "Scan a khata page": "کھاتے کا صفحہ اسکین کریں", "Add udhaar or payment": "ادھار یا ادائیگی لکھیں",
    "Add an expense": "خرچہ لکھیں", "Daily summary on WhatsApp": "واٹس ایپ پر روزانہ کا حساب",
    "Sales, last 14 days": "فروخت، پچھلے 14 دن", "Bills and delivered orders per day": "روزانہ بل اور دیے گئے آرڈر",
    "Total of the bills per day": "روزانہ بلوں کا کل", "Sales": "فروخت", "No sales yet": "ابھی کوئی فروخت نہیں",
    "Bills and delivered orders will show here.": "بل اور دیے گئے آرڈر یہاں نظر آئیں گے۔",

    # ---- sales
    "Add items": "سامان ڈالیں", "Product": "چیز", "Type to search…": "تلاش کے لیے لکھیں…", "stock": "اسٹاک",
    "Quantity": "تعداد", "➕ Add": "➕ ڈالیں",
    "No products yet. Add them on the Inventory page, or add items by hand below.":
        "ابھی کوئی چیز نہیں۔ اسٹاک کے صفحے پر ڈالیں، یا نیچے ہاتھ سے لکھیں۔",
    "Item not in the list": "چیز لسٹ میں نہیں", "Item": "چیز", "Price (Rs)": "قیمت (روپے)", "➕ Add item": "➕ چیز ڈالیں",
    "Bill": "بل", "The bill is empty": "بل خالی ہے", "Add items on the left.": "بائیں طرف سے سامان ڈالیں۔",
    "Qty": "تعداد", "Price": "قیمت",
    "Only {n} {item} in stock. The bill can still be saved.": "اسٹاک میں صرف {n} {item} ہے۔ بل پھر بھی محفوظ ہو سکتا ہے۔",
    "Discount (Rs)": "رعایت (روپے)", "Total": "کل", "Payment": "ادائیگی",
    "Customer (needed for udhaar)": "گاہک (ادھار کے لیے ضروری)", "Walk-in customer": "عام گاہک",
    "Phone (optional)": "فون (اختیاری)", "Amount paid now (Rs)": "ابھی ادا کی گئی رقم (روپے)",
    "{amount} goes into {name}'s udhaar.": "{amount} {name} کے ادھار میں جائے گا۔",
    "✅ Save bill": "✅ بل محفوظ کریں", "Clear": "صاف کریں",
    "Couldn't save the bill: {err}": "بل محفوظ نہیں ہوا: {err}",
    "Choose or type the customer's name to put part of the bill on udhaar.":
        "بل کا کچھ حصہ ادھار میں ڈالنے کے لیے گاہک کا نام چنیں یا لکھیں۔",
    "Bill #{n} saved": "بل #{n} محفوظ ہو گیا", "Total {total} · paid {paid}": "کل {total} · ادا {paid}",
    "{amount} added to {name}'s udhaar.": "{amount} {name} کے ادھار میں لکھ دیا گیا۔",
    "Receipt language": "رسید کی زبان", "Customer's WhatsApp number": "گاہک کا واٹس ایپ نمبر",
    "📲 Send receipt on WhatsApp": "📲 واٹس ایپ پر رسید بھیجیں", "🧾 New bill": "🧾 نیا بل",
    "Today's bills": "آج کے بل", "{n} bills · {total}": "{n} بل · {total}", "No bills yet.": "ابھی کوئی بل نہیں۔",
    "Walk-in": "عام گاہک", "Paid": "ادا", "Cancel a bill": "بل منسوخ کریں",
    "Items go back into stock. Any udhaar from the bill is cancelled in the credit book.":
        "سامان اسٹاک میں واپس جائے گا۔ اس بل کا ادھار کھاتے میں منسوخ ہو جائے گا۔",
    "Cancel this bill": "یہ بل منسوخ کریں", "Bill cancelled": "بل منسوخ ہو گیا",
    "Add a valid mobile number (03xx xxxxxxx) to send on WhatsApp.":
        "واٹس ایپ پر بھیجنے کے لیے درست موبائل نمبر (03xx xxxxxxx) لکھیں۔",

    # ---- inventory
    "Products": "چیزیں", "{n} services": "{n} سروسز", "Stock value": "اسٹاک کی مالیت", "at cost price": "خرید قیمت پر",
    "Expected profit": "متوقع منافع", "if all stock sells at today's prices": "اگر سارا اسٹاک آج کی قیمت پر بکے",
    "Running low": "ختم ہو رہا ہے", "at or below reorder level": "دوبارہ منگوانے کی حد پر یا کم",
    "📋 Products": "📋 چیزیں", "📥 Stock in": "📥 مال آیا", "🧾 Scan supplier bill": "🧾 سپلائر کا بل اسکین",
    "🔔 Reorder": "🔔 منگوائیں", "🕘 Stock history": "🕘 اسٹاک کی تاریخ",
    "Products and prices": "چیزیں اور قیمتیں",
    "Edit any cell, add rows at the bottom, then press Save. Changing stock here records an adjustment.":
        "کوئی بھی خانہ بدلیں، نیچے نئی لائن ڈالیں، پھر محفوظ کریں۔ یہاں اسٹاک بدلنے سے درستگی درج ہوتی ہے۔",
    "No products yet": "ابھی کوئی چیز نہیں",
    "Add your first product, or start from an example price list.": "پہلی چیز ڈالیں، یا نمونہ ریٹ لسٹ سے شروع کریں۔",
    "Add example price list for my shop type": "میری دکان کے لیے نمونہ ریٹ لسٹ ڈالیں",
    "Search": "تلاش", "Name or category": "نام یا قسم", "Name": "نام", "Category": "قسم", "Unit": "یونٹ", "Kind": "نوعیت",
    "Services (stitching, pressing) have no stock.": "سروسز (سلائی، استری) کا اسٹاک نہیں ہوتا۔",
    "Sale price": "فروخت قیمت", "Cost price": "خرید قیمت", "Stock": "اسٹاک", "Reorder at": "اس پر منگوائیں",
    "Warn me when stock falls to this.": "جب اسٹاک اتنا رہ جائے تو بتائیں۔", "Supplier": "سپلائر",
    "In use": "زیرِ استعمال", "Untick to hide from bills.": "بل سے چھپانے کے لیے نشان ہٹائیں۔",
    "💾 Save changes": "💾 تبدیلیاں محفوظ کریں", "Saved {n} changes": "{n} تبدیلیاں محفوظ ہو گئیں",
    "Margin = sale price − cost price. Keep cost prices up to date for correct profit figures.":
        "منافع = فروخت قیمت − خرید قیمت۔ صحیح منافع کے لیے خرید قیمت تازہ رکھیں۔",
    "Stock history": "اسٹاک کی تاریخ", "Stock in": "مال آیا", "Goods arrived from a supplier, or you counted the shelf.":
        "سپلائر سے مال آیا، یا آپ نے شیلف گنا۔",
    "Add products first.": "پہلے چیزیں ڈالیں۔", "Quantity received": "آئی ہوئی تعداد",
    "Cost per unit (Rs)": "فی یونٹ خرید (روپے)", "Supplier (optional)": "سپلائر (اختیاری)",
    "{amount} will be added to what you owe {name}.": "{amount} {name} کے حساب میں آپ کے ذمے لکھا جائے گا۔",
    "📥 Add to stock": "📥 اسٹاک میں ڈالیں", "{item}: stock is now {n}": "{item}: اب اسٹاک {n} ہے",
    "Scan a supplier bill": "سپلائر کا بل اسکین کریں",
    "Take a photo of the wholesaler's bill. The AI reads the items; you check them, then all stock is added in one go.":
        "ہول سیلر کے بل کی تصویر لیں۔ AI سامان پڑھتا ہے؛ آپ چیک کریں، پھر سارا اسٹاک ایک ساتھ ڈل جاتا ہے۔",
    "Bill photo": "بل کی تصویر", "🔍 Read the bill": "🔍 بل پڑھیں", "Reading the bill…": "بل پڑھا جا رہا ہے…",
    "The AI couldn't read the bill: {err}": "AI بل نہیں پڑھ سکا: {err}",
    "Supplier on the bill: **{name}** · {n} items": "بل پر سپلائر: **{name}** · {n} چیزیں",
    "➕ New product": "➕ نئی چیز", "On the bill": "بل پر", "Your product": "آپ کی چیز",
    "Empty = skip this line.": "خالی = یہ لائن چھوڑ دیں۔", "Cost per unit": "فی یونٹ خرید",
    "Total {amount}. It is added to what you owe the supplier.": "کل {amount}۔ یہ سپلائر کے حساب میں آپ کے ذمے لکھا جائے گا۔",
    "✅ Add all to stock": "✅ سب اسٹاک میں ڈالیں", "Added {n} items to stock": "{n} چیزیں اسٹاک میں ڈال دی گئیں",
    "New products get a sale price 10% above cost. Change it in the product list.":
        "نئی چیزوں کی فروخت قیمت خرید سے 10% زیادہ رکھی گئی ہے۔ چیزوں کی لسٹ میں بدل لیں۔",
    "Send each supplier one WhatsApp order for everything they supply.":
        "ہر سپلائر کو اس کے سارے سامان کا ایک واٹس ایپ آرڈر بھیجیں۔",
    "Stock is fine": "اسٹاک ٹھیک ہے", "Nothing is at or below its reorder level.": "کوئی چیز منگوانے کی حد تک کم نہیں۔",
    "Suggested order": "تجویز کردہ آرڈر",
    "Suggested order fills the shelf to twice the reorder level.": "تجویز کردہ آرڈر سے اسٹاک منگوانے کی حد کا دُگنا ہو جاتا ہے۔",
    "Message language": "پیغام کی زبان", "No supplier set": "سپلائر نہیں لکھا", "Send to": "کس کو بھیجیں",
    "📲 Send order on WhatsApp": "📲 واٹس ایپ پر آرڈر بھیجیں",
    "Every change to stock: sales, stock in, returns and corrections.": "اسٹاک کی ہر تبدیلی: فروخت، مال آیا، واپسی اور درستگی۔",
    "No stock changes yet.": "ابھی اسٹاک میں کوئی تبدیلی نہیں۔", "🧾 Sale": "🧾 فروخت",
    "✏️ Correction": "✏️ درستگی", "↩️ Returned": "↩️ واپس", "Change": "تبدیلی", "Note": "نوٹ",

    # ---- orders
    "{n} in progress": "{n} پر کام جاری", "Due by tomorrow": "کل تک دینے ہیں", "{n} late": "{n} لیٹ",
    "Ready to collect": "لینے کے لیے تیار", "tell the customer": "گاہک کو بتائیں", "Still to collect": "ابھی لینا ہے",
    "on open orders, after advances": "کھلے آرڈروں پر، ایڈوانس کے بعد", "📋 Orders": "📋 آرڈر", "➕ New order": "➕ نیا آرڈر",
    "Order #{n}": "آرڈر #{n}", "Pick or type a name": "نام چنیں یا لکھیں", "Items / services": "چیزیں / کام",
    "Add your services and rates on the Inventory page to pick them here.":
        "یہاں چننے کے لیے اپنے کام اور ریٹ ریٹ لسٹ کے صفحے پر ڈالیں۔",
    "Add an item by hand": "ہاتھ سے چیز لکھیں", "Rate": "ریٹ", "Received": "وصول", "Ready by": "تیار ہونے کی تاریخ",
    "Advance (Rs)": "ایڈوانس (روپے)", "Notes": "نوٹ", "Design, colour, fabric, stains…": "ڈیزائن، رنگ، کپڑا، داغ…",
    "**Total {total}** · advance {adv} · balance **{bal}**": "**کل {total}** · ایڈوانس {adv} · باقی **{bal}**",
    "✅ Save order": "✅ آرڈر محفوظ کریں", "Couldn't save the order: {err}": "آرڈر محفوظ نہیں ہوا: {err}",
    "📏 Measurements (inches)": "📏 ناپ (انچ)", "saved": "محفوظ",
    "Order #{n} saved": "آرڈر #{n} محفوظ ہو گیا",
    "Send the customer a receipt with the order number.": "گاہک کو آرڈر نمبر کے ساتھ رسید بھیجیں۔", "Done": "ہو گیا",
    "Show": "دکھائیں", "Open": "کھلے", "All": "سب", "Name or order number": "نام یا آرڈر نمبر",
    "No orders here": "یہاں کوئی آرڈر نہیں",
    "New orders appear here until they are delivered.": "نئے آرڈر دیے جانے تک یہاں نظر آتے ہیں۔",
    "Showing 40 of {n}. Use search to find others.": "{n} میں سے 40 دکھائے گئے۔ باقی کے لیے تلاش کریں۔",
    "Total {total} · advance {adv} · balance **{bal}**": "کل {total} · ایڈوانس {adv} · باقی **{bal}**",
    "🛠️ Start work": "🛠️ کام شروع کریں", "✅ Mark ready": "✅ تیار ہے",
    "📲 Tell customer it's ready": "📲 گاہک کو بتائیں کہ تیار ہے", "Paid at delivery (Rs)": "دیتے وقت ادا (روپے)",
    "{amount} will go into the udhaar khata.": "{amount} ادھار کھاتے میں جائے گا۔", "📦 Delivered": "📦 دے دیا",
    "Order delivered": "آرڈر دے دیا", "udhaar": "ادھار", "Cancel order": "آرڈر منسوخ کریں",
    "Any advance is not refunded automatically: return it in cash if needed.":
        "ایڈوانس خود واپس نہیں ہوتا: ضرورت ہو تو نقد واپس کریں۔",
    "Yes, cancel": "ہاں، منسوخ کریں", "Delivered on {d}": "{d} کو دے دیا",

    # ---- customers
    "{n} came in the last 30 days": "{n} پچھلے 30 دن میں آئے", "Owe you": "آپ کا دینا ہے", "{n} customers": "{n} گاہک",
    "Best customer": "سب سے اچھا گاہک", "by total spent": "کل خریداری کے لحاظ سے", "With phone number": "فون نمبر والے",
    "can get WhatsApp messages": "واٹس ایپ پیغام بھیج سکتے ہیں", "Customer list": "گاہکوں کی لسٹ",
    "Biggest udhaar first, then biggest spenders.": "پہلے سب سے زیادہ ادھار، پھر سب سے زیادہ خریداری۔",
    "Name or phone": "نام یا فون", "Udhaar": "ادھار", "Spent": "خریداری", "Last visit": "آخری بار آئے",
    "Tap a row to open the customer.": "گاہک کھولنے کے لیے لائن پر ٹیپ کریں۔", "➕ Add a customer": "➕ گاہک ڈالیں",
    "Choose a customer": "گاہک چنیں",
    "Their udhaar, bills, orders and measurements show here.": "ان کا ادھار، بل، آرڈر اور ناپ یہاں نظر آئیں گے۔",
    "Address (optional)": "پتہ (اختیاری)", "Notes (optional)": "نوٹ (اختیاری)", "Add customer": "گاہک ڈالیں",
    "{name} is already in the list.": "{name} پہلے سے لسٹ میں ہے۔", "Customer added": "گاہک ڈال دیا گیا",
    "No phone number": "فون نمبر نہیں", "{n} bills · {m} orders": "{n} بل · {m} آرڈر",
    "📒 Udhaar": "📒 ادھار", "🧾 Bills": "🧾 بل", "✏️ Details": "✏️ تفصیل",
    "Send a polite reminder": "شائستہ یاد دہانی بھیجیں", "No udhaar entries.": "کوئی ادھار نہیں۔",
    "No bills.": "کوئی بل نہیں۔", "Order": "آرڈر", "Status": "حالت", "No orders.": "کوئی آرڈر نہیں۔",
    "💾 Save": "💾 محفوظ کریں", "Saved": "محفوظ ہو گیا", "WhatsApp message": "واٹس ایپ پیغام",
    "Assalam o Alaikum {name}! ": "السلام علیکم {name}! ", "📲 Open WhatsApp": "📲 واٹس ایپ کھولیں",
    "Rename or merge": "نام بدلیں یا ملائیں",
    "Use this when the same person is written two ways (e.g. 'Aslam' and 'Aslam bhai'). Type the other name to merge them; all udhaar, bills and orders move to it.":
        "جب ایک ہی شخص دو طرح لکھا ہو (جیسے 'Aslam' اور 'Aslam bhai')۔ دوسرا نام لکھیں تو دونوں مل جائیں گے؛ سارا ادھار، بل اور آرڈر اسی نام پر آ جائیں گے۔",
    "New name": "نیا نام", "Rename everywhere": "ہر جگہ نام بدلیں", "Updated {n} records": "{n} ریکارڈ بدل دیے",

    # ---- suppliers
    "You owe": "آپ کا دینا ہے", "{n} suppliers": "{n} سپلائر", "Bought this month": "اس مہینے خریدا",
    "Paid this month": "اس مہینے ادا کیا", "Balances": "حساب",
    "Purchases minus payments. Highest first.": "خریداری منفی ادائیگی۔ سب سے زیادہ پہلے۔",
    "No suppliers yet": "ابھی کوئی سپلائر نہیں", "Add one on the right.": "دائیں طرف سے ڈالیں۔",
    "Bought": "خریدا", "Last": "آخری", "History": "تاریخ", "📥 Purchase": "📥 خریداری",
    "Record a purchase or payment": "خریداری یا ادائیگی لکھیں", "Add a supplier first.": "پہلے سپلائر ڈالیں۔",
    "Amount (Rs)": "رقم (روپے)", "Items / note": "سامان / نوٹ",
    "Tip: stock bought on the Inventory page is added here by itself.": "اسٹاک کے صفحے پر خریدا گیا مال یہاں خود لکھا جاتا ہے۔",
    "Message a supplier": "سپلائر کو پیغام", "my balance with you is {amount}.": "آپ کے ساتھ میرا حساب {amount} ہے۔",
    "Add a supplier": "سپلائر ڈالیں", "Company / what they supply": "کمپنی / کیا سپلائی کرتے ہیں", "Add supplier": "سپلائر ڈالیں",

    # ---- expenses
    "shop expenses": "دکان کے خرچے", "Taken home": "گھر لے گئے", "this month, not a shop expense": "اس مہینے، دکان کا خرچہ نہیں",
    "Paid by": "کیسے ادا کیا", "Note (optional)": "نوٹ (اختیاری)", "Add expense": "خرچہ لکھیں",
    "Expense added": "خرچہ لکھ دیا گیا",
    "Money you take home for the family goes under \"Home (owner)\". It is shown apart, not counted as a shop expense.":
        "گھر کے لیے لی گئی رقم \"گھر کا خرچ (مالک)\" میں لکھیں۔ یہ الگ دکھائی جاتی ہے، دکان کا خرچہ نہیں گنی جاتی۔",
    "This month by category": "اس مہینے، قسم کے لحاظ سے", "No expenses this month": "اس مہینے کوئی خرچہ نہیں",
    "Add rent, bills and wages on the left.": "بائیں طرف کرایہ، بل اور تنخواہیں لکھیں۔", "All expenses": "سارے خرچے",
    "Nothing yet.": "ابھی کچھ نہیں۔", "Delete an expense": "خرچہ مٹائیں", "Expense": "خرچہ", "Delete": "مٹائیں",

    # ---- reports
    "Period": "مدت", "{a} to {b}": "{a} سے {b} تک", "{n} bills · {m} orders delivered": "{n} بل · {m} آرڈر دیے",
    "Gross profit": "مجموعی منافع", "{p} margin": "{p} مارجن", "Net profit": "خالص منافع",
    "after {x} expenses": "{x} خرچوں کے بعد", "Cash in hand change": "گلے میں فرق", "in {a} · out {b}": "آیا {a} · گیا {b}",
    "Profit and loss": "نفع نقصان", "Sales count on the bill date; orders when delivered.":
        "فروخت بل کی تاریخ پر گنی جاتی ہے؛ آرڈر دینے کی تاریخ پر۔",
    "Sales (bills)": "فروخت (بل)", "Orders delivered": "دیے گئے آرڈر", "= Total sales": "= کل فروخت",
    "− Cost of goods sold": "− بکے مال کی خرید", "= Gross profit": "= مجموعی منافع", "= Net profit": "= خالص منافع",
    "Taken home by owner (not an expense)": "مالک گھر لے گئے (خرچہ نہیں)", "Line": "مد",
    "Cost prices are missing, so gross profit looks too high. Add them on the Inventory page.":
        "خرید قیمتیں نہیں لکھیں، اس لیے منافع زیادہ لگ رہا ہے۔ اسٹاک کے صفحے پر لکھیں۔",
    "Average bill: {x}": "اوسط بل: {x}", "Cash book (galla)": "گلہ (نقد حساب)",
    "Every rupee in and out in this period.": "اس مدت میں آنے اور جانے والا ہر روپیہ۔",
    "No money in or out in this period.": "اس مدت میں کوئی رقم نہیں آئی یا گئی۔",
    "📒 Udhaar received": "📒 ادھار وصول", "🧵 Advance": "🧵 ایڈوانس", "🧵 Order payment": "🧵 آرڈر کی ادائیگی",
    "💸 Expense": "💸 خرچہ", "🚚 Paid to supplier": "🚚 سپلائر کو ادا", "In": "آیا", "Out": "گیا",
    "Money in by method: {x}": "آنے والی رقم کا طریقہ: {x}", "Every entry": "ہر اندراج", "Detail": "تفصیل",
    "Method": "طریقہ", "Best sellers": "سب سے زیادہ بکنے والی", "By sales in this period": "اس مدت کی فروخت کے لحاظ سے",
    "Most profit: {x}": "سب سے زیادہ منافع: {x}", "No sales in this period": "اس مدت میں کوئی فروخت نہیں",
    "Udhaar in this period": "اس مدت کا ادھار", "Given on credit vs. collected back": "ادھار دیا بمقابلہ واپس وصول",
    "Given": "دیا", "Collected": "وصول", "{p} of given": "دیے گئے کا {p}",
    "More udhaar went out than came back. Send reminders to the oldest balances.":
        "جتنا ادھار واپس آیا اس سے زیادہ گیا۔ سب سے پرانے بقایا والوں کو یاد دہانی بھیجیں۔",
    "Sales per day": "روزانہ فروخت",

    # ---- settings
    "Your shop": "آپ کی دکان", "Choose the kind of shop and the pages you want in the menu.":
        "دکان کی قسم اور مینیو میں جو صفحے چاہییں وہ چنیں۔",
    "Pages": "صفحے", "The udhaar khata pages are always on.": "ادھار کھاتے کے صفحے ہمیشہ رہتے ہیں۔",
    "Also add the example price list for this shop type": "اس دکان کی نمونہ ریٹ لسٹ بھی ڈال دیں",
    "Settings saved": "سیٹنگز محفوظ ہو گئیں",
    "Reset pages to the default for this shop type": "اس دکان کے لیے صفحے پہلے جیسے کر دیں",
    "Data": "ڈیٹا", "Try the app with demo data, or start fresh.": "نمونہ ڈیٹا سے ایپ آزمائیں، یا نئے سرے سے شروع کریں۔",
    "The demo replaces this shop's records with a month of made-up sales, orders, stock, expenses and udhaar.":
        "نمونہ ڈیٹا اس دکان کے ریکارڈ کی جگہ ایک مہینے کی فرضی فروخت، آرڈر، اسٹاک، خرچے اور ادھار ڈال دیتا ہے۔",
    "Load udhaar demo only": "صرف ادھار کا نمونہ", "Load full shop demo": "پوری دکان کا نمونہ",
    "Filling the shop…": "دکان بھری جا رہی ہے…", "Demo shop loaded": "نمونہ دکان تیار",
    "🧹 Clear everything": "🧹 سب کچھ مٹائیں",
    "This deletes this shop's credit book, sales, stock, orders, customers, suppliers and expenses. Download a backup first.":
        "اس سے اس دکان کا ادھار کھاتہ، فروخت، اسٹاک، آرڈر، گاہک، سپلائر اور خرچے مٹ جائیں گے۔ پہلے بیک اپ ڈاؤن لوڈ کریں۔",
    "Yes, delete all": "ہاں، سب مٹا دیں", "Everything cleared": "سب کچھ مٹا دیا گیا", "Backup": "بیک اپ",
    "Keep a copy of all your records. It opens in Excel or Google Sheets.":
        "اپنے سارے ریکارڈ کی کاپی رکھیں۔ یہ ایکسل یا گوگل شیٹس میں کھلتی ہے۔",
    "Prepare backup": "بیک اپ تیار کریں", "Couldn't make the backup: {err}": "بیک اپ نہیں بن سکا: {err}",
    "⬇️ Download backup (Excel)": "⬇️ بیک اپ ڈاؤن لوڈ کریں (ایکسل)",
    "Couldn't load data from the database: {err}": "ڈیٹا بیس سے ڈیٹا نہیں آ سکا: {err}",
    # ---- distributor
    "Sales, stock, udhaar and profit of the shops you supply": "آپ کی سپلائی والی دکانوں کی فروخت، اسٹاک، ادھار اور منافع",
    "When your shops start using Digital Hisaab Kitaab, their sales, stock, udhaar and profit appear here.":
        "جب آپ کی دکانیں ڈیجیٹل حساب کتاب استعمال کریں گی تو ان کی فروخت، اسٹاک، ادھار اور منافع یہاں نظر آئے گا۔",
    "Filling the shops…": "دکانیں بھری جا رہی ہیں…", "Sales, last 30 days": "فروخت، پچھلے 30 دن",
    "{p} on the month before": "پچھلے مہینے کے مقابلے میں {p}", "all shops together": "سب دکانیں ملا کر",
    "{p} older than 60 days": "{p} 60 دن سے پرانا",
    "Who to visit first": "پہلے کہاں جائیں",
    "Shops whose sales, profit or udhaar need attention": "وہ دکانیں جن کی فروخت، منافع یا ادھار پر توجہ چاہیے",
    "All shops look healthy": "سب دکانیں ٹھیک لگ رہی ہیں",
    "Sales are steady and udhaar is being paid back.": "فروخت برقرار ہے اور ادھار واپس آ رہا ہے۔",
    "Healthy: {shops}": "ٹھیک: {shops}",
    "{p} of udhaar is over 60 days old": "{p} ادھار 60 دن سے پرانا ہے",
    "sales down {p} on the month before": "پچھلے مہینے سے فروخت {p} کم",
    "loss of {x} in the last 30 days": "پچھلے 30 دن میں {x} کا نقصان",
    "Sales by shop": "دکان وار فروخت", "Bills and delivered orders, last 30 days": "بل اور دیے گئے آرڈر، پچھلے 30 دن",
    "These shops only use the udhaar khata so far.": "یہ دکانیں ابھی صرف ادھار کھاتہ استعمال کرتی ہیں۔",
    "No udhaar recorded.": "کوئی ادھار درج نہیں۔",
    "Sales (30 days)": "فروخت (30 دن)", "Profit (30 days)": "منافع (30 دن)", "Margin": "مارجن",
    "Items running low": "کم ہوتی چیزیں", "Owes suppliers": "سپلائروں کا دینا",
    "Change compares the last 30 days with the 30 days before. Stock value is at cost price.":
        "تبدیلی میں پچھلے 30 دن کا مقابلہ اس سے پہلے کے 30 دن سے ہے۔ اسٹاک کی مالیت خرید قیمت پر ہے۔",
    "Stock running low": "اسٹاک کم ہو رہا ہے",
    "Items each shop needs soon: a ready order for your sales rep.": "ہر دکان کو جلد کیا چاہیے: آپ کے سیلز مین کے لیے تیار آرڈر۔",
    "No shop is running low on stock.": "کسی دکان کا اسٹاک کم نہیں۔",
    "One shop in detail": "ایک دکان کی تفصیل", "{n} items running low": "{n} چیزیں کم ہو رہی ہیں",
    # ---- 🎤 say any transaction
    "🎤 Say it: any sale, udhaar, expense or stock": "🎤 بول کر لکھیں: کوئی بھی بل، ادھار، خرچہ یا اسٹاک",
    "For example: “Aslam ko 2 cheeni aur 1 atta diya, 500 cash baqi udhaar” or “bijli ka bill 4500 diya”. You check everything before it is saved.":
        "مثلاً: ”اسلم کو 2 چینی اور 1 آٹا دیا، 500 نقد باقی ادھار“ یا ”بجلی کا بل 4500 دیا“۔ محفوظ کرنے سے پہلے آپ سب کچھ چیک کریں گے۔",
    "Nothing to record was understood. Say who, what and how much, e.g. “Bilal ko 3 doodh diye, paise baad mein”.":
        "لکھنے کے لیے کچھ سمجھ نہیں آیا۔ بتائیں کس کو، کیا اور کتنے کا، مثلاً ”بلال کو 3 دودھ دیے، پیسے بعد میں“۔",
    "Couldn't understand the voice note with AI: {err}. Type the sentence instead: simple udhaar, payment and expense sentences work without AI.":
        "AI وائس نوٹ نہیں سمجھ سکا: {err}۔ جملہ لکھ دیں: ادھار، ادائیگی اور خرچے کے سادہ جملے AI کے بغیر بھی چلتے ہیں۔",
    "AI wasn't available, so the built-in rules read your sentence (udhaar, payments and expenses only). Check every line. ({err})":
        "AI دستیاب نہیں تھا، اس لیے ایپ کے اپنے اصولوں نے جملہ پڑھا (صرف ادھار، ادائیگی اور خرچے)۔ ہر لائن چیک کریں۔ ({err})",
    "**{n} to record.** Check each one, fix anything that is wrong, then save.":
        "**{n} اندراج۔** ہر ایک چیک کریں، جو غلط ہو درست کریں، پھر محفوظ کریں۔",
    "What happened": "کیا ہوا", "Remove this one": "یہ ہٹا دیں",
    "Paid to the supplier now (Rs)": "سپلائر کو ابھی دیے (روپے)",
    "{amount} will be owed to {name}.": "{amount} {name} کے دینے ہوں گے۔",
    "{amount} to collect on delivery.": "{amount} ڈیلیوری پر لینے ہیں۔",
    "Not in your product list, so stock won't change for: {items}. Add them on the Inventory page to track their stock.":
        "یہ آپ کی پروڈکٹ لسٹ میں نہیں، اس لیے ان کا اسٹاک نہیں بدلے گا: {items}۔ اسٹاک کا حساب رکھنے کے لیے انہیں اسٹاک والے صفحے پر شامل کریں۔",
    "🔎 The AI wasn't sure about this one. Please check it.": "🔎 AI کو اس پر پورا یقین نہیں تھا۔ براہ کرم چیک کریں۔",
    "✅ Save all ({n})": "✅ سب محفوظ کریں ({n})", "Saved {n}": "{n} محفوظ ہو گئے",
    "Couldn't save: {err}": "محفوظ نہیں ہو سکا: {err}",
    "For a sale, an expense, stock bought or a supplier payment, say it on this page instead":
        "بل، خرچہ، خریدا ہوا اسٹاک یا سپلائر کو ادائیگی؟ وہ اس صفحے پر بول کر لکھیں",
    "🧾 Sale / bill": "🧾 فروخت / بل", "📒 Udhaar given": "📒 ادھار دیا", "💵 Payment received": "💵 پیسے ملے",
    "💸 Expense": "💸 خرچہ", "📥 Stock bought": "📥 اسٹاک خریدا", "🚚 Paid a supplier": "🚚 سپلائر کو ادائیگی",
    "🧵 New order": "🧵 نیا آرڈر",
    "Add at least one item.": "کم از کم ایک چیز شامل کریں۔", "Some items have no price.": "کچھ چیزوں کی قیمت نہیں لکھی۔",
    "Write the amount.": "رقم لکھیں۔", "Write the customer's name.": "گاہک کا نام لکھیں۔",
    "Write the customer's name: part of the bill goes on udhaar.": "گاہک کا نام لکھیں: بل کا کچھ حصہ ادھار میں جائے گا۔",
    "Write the supplier's name.": "سپلائر کا نام لکھیں۔",
    "Listening…": "سن رہے ہیں…", "Reading…": "پڑھ رہے ہیں…",
}
