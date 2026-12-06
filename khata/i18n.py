"""English / Urdu interface text.

Usage:  t = Translator("ur");  t("Customer")  ->  "گاہک"
English text is the key, so a missing translation falls back to English, never to a blank.
Placeholders use {name}:  t("Saved {n} entries to the credit book", n=3)
"""
from __future__ import annotations

import re

EN_LONG = {
    "ACCURACY_HELP": (
        "1. **Scan a page** → upload a real khata photo or PDF → *Read this page*.\n"
        "2. Check **every line against the paper** and fix the table: names, amounts, udhaar/payment, "
        "dates. Add lines the AI missed, delete lines it invented.\n"
        "3. Keep *🧪 Count this in the accuracy test* ticked and press **Save**.\n"
        "4. Repeat for 15–20 pages. To compare settings, read some pages again with another "
        "**reading mode** (Quick / Normal / Careful) or another **model** (sidebar → 🤖 AI settings).\n\n"
        "The app compares what the AI read with what you saved. Your corrected table is the "
        "\"ground truth\", so the numbers are only as good as your checking. Voice notes and typed "
        "sentences are tested the same way (Add entry tab)."),
}

UR = {
    # ---- general / header / sidebar
    "Snap your khata · know who owes what · send a polite reminder":
        "کھاتے کی تصویر لیں · جانیں کس پر کتنا ادھار ہے · نرمی سے یاد دہانی بھیجیں",
    "Snap your khata. Know who owes what. Send a polite reminder.":
        "کھاتے کی تصویر لیں۔ جانیں کس پر کتنا ادھار ہے۔ نرمی سے یاد دہانی بھیجیں۔",
    "📅 Today's date": "📅 آج کی تاریخ",
    "Move this forward to see how balances age and risk changes.":
        "تاریخ آگے کریں تو دیکھیں ادھار کیسے پرانا ہوتا ہے اور خطرہ کیسے بڑھتا ہے۔",
    "Sign out": "سائن آؤٹ",
    "signed in as": "سائن ان:",
    "View as": "دیکھیں بطور",
    "🏪 Shop": "🏪 دکان",
    "🚚 Distributor": "🚚 ڈسٹری بیوٹر",
    "🏪 Shop name": "🏪 دکان کا نام",
    "🌓 Auto": "🌓 خودکار", "Theme": "تھیم", "Auto follows your phone or computer.": "🌓 خودکار: فون یا کمپیوٹر کی سیٹنگ کے مطابق",
    "☀️ Light": "☀️ روشن",
    "🌙 Dark": "🌙 تاریک",
    "🤖 AI settings": "🤖 اے آئی سیٹنگز",
    "Write reminders with AI": "یاد دہانی اے آئی سے لکھوائیں",
    "Off = built-in Urdu templates (instant, works offline).":
        "بند = محفوظ اردو پیغامات (فوری، انٹرنیٹ کے بغیر بھی)۔",
    "AI is not set up for this app yet. The app owner adds GEMINI_API_KEY in Streamlit Cloud → Settings → Secrets.":
        "اس ایپ میں ابھی اے آئی سیٹ نہیں۔ ایپ کے مالک Streamlit Cloud → Settings → Secrets میں GEMINI_API_KEY ڈالیں۔",
    "Get a free key at **aistudio.google.com/apikey** and paste it here.":
        "**aistudio.google.com/apikey** سے مفت کی (key) لیں اور یہاں لگائیں۔",
    "Gemini API key": "Gemini کی (API key)",
    "Remember on this computer": "اس کمپیوٹر پر یاد رکھیں",
    "Saves the key in a .env file in the app folder. Don't share or submit that file.":
        "کی ایپ کے فولڈر میں ‎.env فائل میں محفوظ ہو گی۔ یہ فائل کسی کو نہ دیں۔",
    "Connect": "جوڑیں",
    "Offline demo mode until a key is connected.": "کی جوڑنے تک آف لائن ڈیمو۔",
    "Model": "ماڈل",
    "'lite' models are faster; switch if one is busy or out of free quota.":
        "'lite' ماڈل تیز ہیں؛ اگر کوئی مصروف ہو یا مفت حد ختم ہو جائے تو بدل لیں۔",
    "AI connected": "اے آئی جڑ گیا",
    "🔑 Key provided by the app's settings.": "🔑 کی ایپ کی سیٹنگز سے آ رہی ہے۔",
    "Change / remove key": "کی بدلیں / ہٹائیں",
    "🗂️ Data": "🗂️ ڈیٹا",
    "Storage": "اسٹوریج",
    "Load demo": "ڈیمو لوڈ کریں",
    "Clear all": "سب مٹائیں",
    "Demo ledger loaded": "ڈیمو کھاتہ لوڈ ہو گیا",
    "Ledger cleared": "کھاتہ صاف ہو گیا",
    # ---- sign in
    "Sign in to your shop or distributor account": "اپنی دکان یا ڈسٹری بیوٹر اکاؤنٹ میں سائن ان کریں",
    "Account ID": "اکاؤنٹ آئی ڈی",
    "Password": "پاس ورڈ",
    "Sign in": "سائن ان",
    "Account ID or password is wrong.": "آئی ڈی یا پاس ورڈ غلط ہے۔",
    # ---- tabs
    "📷  Scan a page": "📷  صفحہ اسکین",
    "📊  Credit book": "📊  کھاتہ",
    "💬  Reminders": "💬  یاد دہانی",
    "✍️  Add entry": "✍️  اندراج",
    "🧪  Accuracy": "🧪  درستگی",
    # ---- table columns / common words
    "Customer": "گاہک", "Customers": "گاہک", "Phone": "فون", "Date": "تاریخ", "Type": "قسم",
    "Amount": "رقم", "Items": "سامان", "Sure?": "یقین؟", "Outstanding": "بقایا", "Risk": "خطرہ",
    "Score": "اسکور", "Why": "وجہ", "Age": "عمر", "Shop": "دکان", "Shops": "دکانیں", "Health": "حالت",
    "Source": "ذریعہ", "Mode": "طریقہ", "Language": "زبان", "Page": "صفحہ", "Pages": "صفحات",
    "When": "کب", "Seconds": "سیکنڈ", "never": "کبھی نہیں", "Preview": "پیش نظارہ", "You": "آپ",
    "Message": "پیغام", "Write": "لکھیں", "Check": "جانچ", "Send": "بھیجیں", "Save": "محفوظ",
    "Photo": "تصویر", "Sample": "نمونہ",
    "🧾 Udhaar": "🧾 ادھار", "💵 Payment": "💵 وصولی",
    "🔴 High": "🔴 زیادہ", "🟡 Medium": "🟡 درمیانہ", "🟢 Low": "🟢 کم",
    "High risk": "زیادہ خطرہ", "Medium risk": "درمیانہ خطرہ", "Low risk": "کم خطرہ",
    "0-30 days": "0 تا 30 دن", "31-60 days": "31 تا 60 دن", "61-90 days": "61 تا 90 دن", "90+ days": "90+ دن",
    "credit = udhaar given · payment = money received": "credit = ادھار دیا · payment = پیسے ملے",
    # ---- scan
    "Photo of the page": "صفحے کی تصویر",
    "Handwritten Urdu, English or Roman Urdu. Keep the page flat and well lit.":
        "ہاتھ سے لکھی اردو، انگریزی یا رومن اردو۔ صفحہ سیدھا اور روشنی میں رکھیں۔",
    "📁 Upload": "📁 اپ لوڈ", "📸 Camera": "📸 کیمرہ", "🧪 Sample": "🧪 نمونہ",
    "Take a photo": "تصویر لیں",
    "Photo or PDF": "تصویر یا PDF",
    "A PDF can have several pages; you read and check one page at a time.":
        "PDF میں کئی صفحے ہو سکتے ہیں؛ ایک وقت میں ایک صفحہ پڑھیں اور جانچیں۔",
    "Page (this PDF has {n})": "صفحہ (اس PDF میں {n} صفحے ہیں)",
    "Page {i} of {n}": "صفحہ {i} از {n}",
    "Reading mode": "پڑھنے کا طریقہ",
    "⚡ Quick": "⚡ تیز", "⚖️ Normal": "⚖️ عام", "🧠 Careful": "🧠 احتیاط سے",
    "Quick: fastest. Normal: a little more care. Careful: slowest, for messy pages. Compare them in the Accuracy tab.":
        "تیز: سب سے جلدی۔ عام: تھوڑی زیادہ توجہ۔ احتیاط سے: سب سے آہستہ، گندے صفحوں کے لیے۔ درستگی ٹیب میں موازنہ کریں۔",
    "🔍 Read this page": "🔍 یہ صفحہ پڑھیں",
    "Reading handwriting…": "لکھائی پڑھی جا رہی ہے…",
    "Couldn't read with AI: {err}": "اے آئی سے نہیں پڑھا جا سکا: {err}",
    "Offline demo: showing the pre-read version of this sample.": "آف لائن ڈیمو: اس نمونے کا پہلے سے پڑھا ہوا ورژن۔",
    "Nothing read yet": "ابھی کچھ نہیں پڑھا",
    "Add a photo on the left and press Read this page. The lines will appear here for you to check.":
        "بائیں طرف تصویر لگائیں اور ”یہ صفحہ پڑھیں“ دبائیں۔ اندراجات جانچ کے لیے یہاں آئیں گے۔",
    "Check and correct": "جانچیں اور درست کریں",
    "Fix anything the AI misread, then save. You can add or delete rows.":
        "اے آئی کی غلطی ٹھیک کریں، پھر محفوظ کریں۔ قطاریں شامل یا حذف کر سکتے ہیں۔",
    "Why did it take this long?": "اتنی دیر کیوں لگی؟",
    "{n} line(s) were hard to read. Please check them.": "{n} اندراج پڑھنے میں مشکل تھے۔ براہ کرم جانچ لیں۔",
    "**{n} lines** · udhaar **Rs {c}** · payments **Rs {p}**":
        "**{n} اندراج** · ادھار **Rs {c}** · وصولی **Rs {p}**",
    "🧪 Count this in the accuracy test": "🧪 اسے درستگی کے ٹیسٹ میں شامل کریں",
    "Compares what the AI read with the table you save. Only useful if you have checked every line. See the Accuracy tab.":
        "اے آئی نے جو پڑھا اور آپ نے جو محفوظ کیا، دونوں کا موازنہ۔ تب ہی فائدہ مند ہے جب آپ نے ہر اندراج جانچا ہو۔",
    "✅ Save to credit book": "✅ کھاتے میں محفوظ کریں",
    "Discard": "رد کریں",
    "Saved {n} entries to the credit book": "{n} اندراج کھاتے میں محفوظ ہو گئے",
    "Saved, but the accuracy log failed: {err}": "محفوظ ہو گیا، مگر درستگی کا ریکارڈ نہیں بنا: {err}",
    "Couldn't load the credit book from the database: {err}": "ڈیٹا بیس سے کھاتہ نہیں کھل سکا: {err}",
    # ---- credit book
    "Your credit book is empty": "آپ کا کھاتہ خالی ہے",
    "Scan a khata page, add an entry, or load the demo from the sidebar (🗂️ Data).":
        "کھاتے کا صفحہ اسکین کریں، اندراج کریں، یا سائیڈ بار (🗂️ ڈیٹا) سے ڈیمو لوڈ کریں۔",
    "Total udhaar outstanding": "کل بقایا ادھار",
    "across {n} customers": "{n} گاہکوں پر",
    "Customers owing": "ادھار والے گاہک",
    "of {n} in the book": "کھاتے کے {n} میں سے",
    "High-risk customers": "زیادہ خطرے والے گاہک",
    "need a reminder soon": "جلد یاد دہانی چاہیے",
    "none right now": "ابھی کوئی نہیں",
    "Overdue 60+ days": "60 دن سے زیادہ پرانا",
    "{p} of all udhaar": "کل ادھار کا {p}",
    "How old is the udhaar?": "ادھار کتنا پرانا ہے؟",
    "Outstanding amount by age of the unpaid entries": "غیر ادا شدہ اندراجات کی عمر کے لحاظ سے بقایا",
    "Needs attention": "توجہ طلب",
    "Highest risk first": "سب سے زیادہ خطرہ پہلے",
    "All good": "سب ٹھیک ہے",
    "No one is overdue right now.": "ابھی کسی کا ادھار پرانا نہیں۔",
    "Who owes what": "کس پر کتنا ادھار",
    "Sorted by risk. Click a column title to sort.": "خطرے کے لحاظ سے ترتیب۔ ترتیب بدلنے کے لیے کالم کے عنوان پر کلک کریں۔",
    "Oldest unpaid (days)": "سب سے پرانا بقایا (دن)",
    "Last payment": "آخری ادائیگی",
    "📂 Customer history": "📂 گاہک کی تاریخ",
    "⬇️ Download ledger (CSV)": "⬇️ کھاتہ ڈاؤن لوڈ (CSV)",
    "Ageing breakdown per customer": "ہر گاہک کے ادھار کی عمر",
    "Udhaar given": "ادھار دیا", "Paid back": "واپس ملا",
    # ---- reminders
    "👤 Reminder to a customer": "👤 گاہک کو یاد دہانی",
    "📅 My daily summary": "📅 میرا روزانہ خلاصہ",
    "Nobody owes anything": "کسی پر ادھار نہیں",
    "Reminders appear here when a customer has udhaar.": "جب کسی گاہک پر ادھار ہو گا تو یاد دہانی یہاں آئے گی۔",
    "Choose a customer": "گاہک چنیں",
    "oldest unpaid {d} days": "سب سے پرانا بقایا {d} دن",
    "✨ Write reminder": "✨ یاد دہانی لکھیں",
    "Writing a polite message…": "نرم پیغام لکھا جا رہا ہے…",
    "🔒 Nothing is sent automatically. WhatsApp opens with the message ready; you press Send.":
        "🔒 کچھ خود بخود نہیں جاتا۔ واٹس ایپ پیغام کے ساتھ کھلتا ہے؛ بھیجیں آپ دباتے ہیں۔",
    "No message yet": "ابھی کوئی پیغام نہیں",
    "Press Write reminder to draft a polite Urdu message.": "نرم اردو پیغام کے لیے ”یاد دہانی لکھیں“ دبائیں۔",
    "✨ Written by AI, then checked below.": "✨ اے آئی نے لکھا، نیچے جانچ کی گئی ہے۔",
    "AI couldn't write this one, so the saved template was used and checked below. Reason: {why}":
        "اے آئی یہ پیغام نہیں لکھ سکا، اس لیے محفوظ پیغام استعمال ہوا اور نیچے جانچا گیا۔ وجہ: {why}",
    "📄 Saved template, checked below.": "📄 محفوظ پیغام، نیچے جانچا گیا۔",
    "✏️ Edit message": "✏️ پیغام میں ترمیم",
    "Customer's WhatsApp number": "گاہک کا واٹس ایپ نمبر",
    "WhatsApp preview": "واٹس ایپ پیش نظارہ",
    "Checks before sending": "بھیجنے سے پہلے جانچ",
    "Fix the message (✏️ Edit message) or write it again before sending.":
        "بھیجنے سے پہلے پیغام ٹھیک کریں (✏️ ترمیم) یا دوبارہ لکھوائیں۔",
    "I have read the message and want to send it anyway": "میں نے پیغام پڑھ لیا ہے اور پھر بھی بھیجنا چاہتا ہوں",
    "📲 Open in WhatsApp": "📲 واٹس ایپ میں کھولیں",
    "Today's summary on your WhatsApp": "آج کا خلاصہ آپ کے واٹس ایپ پر",
    "At closing time, send yourself today's udhaar, payments and who to remind tomorrow.":
        "دکان بند کرتے وقت آج کا ادھار، وصولی اور کل کس کو یاد دلانا ہے، خود کو بھیجیں۔",
    "Your WhatsApp number": "آپ کا واٹس ایپ نمبر",
    "Number saved": "نمبر محفوظ ہو گیا",
    "That doesn't look like a Pakistani mobile number (03xx-xxxxxxx).": "یہ پاکستانی موبائل نمبر نہیں لگتا (03xx-xxxxxxx)۔",
    "Message language": "پیغام کی زبان",
    "🔒 WhatsApp opens with the summary ready; you press Send. Sending it automatically every evening needs the paid WhatsApp Business API: a later step.":
        "🔒 واٹس ایپ خلاصے کے ساتھ کھلتا ہے؛ بھیجیں آپ دباتے ہیں۔ ہر شام خود بخود بھیجنے کے لیے واٹس ایپ بزنس API (ادائیگی والی) چاہیے: یہ اگلا قدم ہے۔",
    "📲 Send to my WhatsApp": "📲 میرے واٹس ایپ پر بھیجیں",
    "Add your number on the left to enable the button.": "بٹن چلانے کے لیے بائیں طرف اپنا نمبر لکھیں۔",
    # ---- add entry / voice
    "🎤 Say it or type it": "🎤 بول کر یا لکھ کر",
    "For example: “Aslam ko 500 ka udhaar, Bilal ne 300 diye”. You check the lines before saving.":
        "مثال: ”اسلم کو 500 کا ادھار، بلال نے 300 دیے“۔ محفوظ کرنے سے پہلے آپ جانچ لیں گے۔",
    "Record a voice note": "وائس نوٹ ریکارڈ کریں",
    "…or type a sentence": "…یا ایک جملہ لکھیں",
    "🧠 Understand": "🧠 سمجھیں",
    "Listening…": "سن رہا ہے…",
    "Reading…": "پڑھ رہا ہے…",
    "Heard: “{text}”": "سنا: ”{text}“",
    "voice note": "وائس نوٹ",
    "AI wasn't available, so the built-in rules read your sentence. Check every line. ({err})":
        "اے آئی دستیاب نہیں تھا، اس لیے ایپ کے اپنے اصولوں نے جملہ پڑھا۔ ہر اندراج جانچ لیں۔ ({err})",
    "Couldn't understand the voice note with AI: {err}. Type the sentence instead: that works even without AI.":
        "اے آئی وائس نوٹ نہیں سمجھ سکا: {err}۔ جملہ لکھ دیں: یہ اے آئی کے بغیر بھی چلتا ہے۔",
    "Quick entry": "فوری اندراج",
    "For a single sale or payment at the counter": "کاؤنٹر پر ایک ادھار یا وصولی کے لیے",
    "🧾 Udhaar diya": "🧾 ادھار دیا", "💵 Paise mile": "💵 پیسے ملے",
    "Customer name": "گاہک کا نام",
    "Amount (Rs)": "رقم (روپے)",
    "Phone (optional)": "فون (اختیاری)",
    "Items (optional)": "سامان (اختیاری)",
    "Add to credit book": "کھاتے میں شامل کریں",
    "Enter a name and an amount.": "نام اور رقم لکھیں۔",
    "Added for {name}": "{name} کا اندراج ہو گیا",
    "Recent entries": "حالیہ اندراجات",
    "No entries yet": "ابھی کوئی اندراج نہیں",
    "Your latest entries will show here.": "آپ کے تازہ اندراجات یہاں نظر آئیں گے۔",
    "📷 Photo": "📷 تصویر", "✍️ Manual": "✍️ ہاتھ سے", "🧪 Demo": "🧪 ڈیمو", "🎤 Voice": "🎤 آواز",
    # ---- accuracy
    "How to run the accuracy test (Testing Report, Stage 6)": "درستگی کا ٹیسٹ کیسے کریں (ٹیسٹنگ رپورٹ، مرحلہ 6)",
    "Couldn't load the test log: {err}": "ٹیسٹ کا ریکارڈ نہیں کھل سکا: {err}",
    "No tested pages yet": "ابھی کوئی صفحہ ٹیسٹ نہیں ہوا",
    "Read a page, correct it carefully and save it with the accuracy box ticked. Results appear here.":
        "صفحہ پڑھیں، احتیاط سے درست کریں اور درستگی والا خانہ لگا کر محفوظ کریں۔ نتائج یہاں آئیں گے۔",
    "Pages tested": "ٹیسٹ شدہ صفحات",
    "{n} true lines": "{n} اصل اندراج",
    "Lines found": "اندراج ملے",
    "{m} missed · {x} invented": "{m} چھوٹے · {x} اضافی",
    "Amounts right": "رقمیں درست",
    "names right: {p}": "نام درست: {p}",
    "Lines with no fix needed": "بغیر ترمیم درست اندراج",
    "avg {s} s per page": "اوسط {s} سیکنڈ فی صفحہ",
    "Compare": "موازنہ",
    "Which model and mode is fastest and most accurate, and which kinds of page are hardest.":
        "کون سا ماڈل اور طریقہ سب سے تیز اور درست ہے، اور کون سے صفحے سب سے مشکل ہیں۔",
    "Group by": "گروپ بندی",
    "Model & mode": "ماڈل اور طریقہ",
    "Page language": "صفحے کی زبان",
    "Avg seconds": "اوسط سیکنڈ", "Slowest (s)": "سب سے سست (سیکنڈ)",
    "No invented lines": "اضافی اندراج نہیں", "Names": "نام", "Amounts": "رقمیں",
    "Udhaar/payment": "ادھار/وصولی", "Dates": "تاریخیں", "No fix needed": "ترمیم کی ضرورت نہیں",
    "Field accuracy is out of all true lines: a missed line counts as wrong for every field. Mode 'fast' in older rows is today's Normal.":
        "درستگی تمام اصل اندراجات پر ہے: چھوٹا ہوا اندراج ہر خانے میں غلط گنا جاتا ہے۔ پرانی قطاروں میں 'fast' آج کا ”عام“ ہے۔",
    "Every tested page": "ہر ٹیسٹ شدہ صفحہ",
    "True lines": "اصل اندراج", "AI lines": "اے آئی اندراج", "Found": "ملے", "Missed": "چھوٹے",
    "Invented": "اضافی", "Perfect": "بالکل درست",
    "⬇️ Results (CSV, for the report)": "⬇️ نتائج (CSV، رپورٹ کے لیے)",
    "⬇️ Full log with AI vs. saved lines (CSV)": "⬇️ مکمل ریکارڈ (CSV)",
    "Contains customer names: don't put it in the report as it is.": "اس میں گاہکوں کے نام ہیں: رپورٹ میں ایسے ہی نہ لگائیں۔",
    "🧹 Clear": "🧹 صاف کریں",
    "Delete the whole test log? The credit book is not touched.": "پورا ٹیسٹ ریکارڈ مٹا دیں؟ کھاتے پر اثر نہیں ہو گا۔",
    "Yes, clear test log": "ہاں، ریکارڈ مٹا دیں",
    "ACCURACY_HELP": (
        "1. **صفحہ اسکین** → کھاتے کی اصل تصویر یا PDF لگائیں → *یہ صفحہ پڑھیں*۔\n"
        "2. **ہر اندراج کو کاغذ سے ملائیں** اور جدول درست کریں: نام، رقم، ادھار/وصولی، تاریخ۔ "
        "جو اندراج اے آئی سے چھوٹ گئے وہ شامل کریں، جو اضافی ہیں وہ حذف کریں۔\n"
        "3. *🧪 اسے درستگی کے ٹیسٹ میں شامل کریں* لگا رہنے دیں اور **محفوظ** کریں۔\n"
        "4. 15 سے 20 صفحات کے لیے دہرائیں۔ موازنے کے لیے کچھ صفحات دوسرے **طریقے** "
        "(تیز / عام / احتیاط سے) یا دوسرے **ماڈل** سے دوبارہ پڑھیں۔\n\n"
        "ایپ اے آئی کی پڑھائی کا آپ کے محفوظ کردہ جدول سے موازنہ کرتی ہے۔ نتائج اتنے ہی درست ہیں جتنی آپ کی جانچ۔"),
    # ---- distributor
    "Distributor view (demo)": "ڈسٹری بیوٹر کا منظر (ڈیمو)",
    "Credit health of the shops you supply": "آپ کی دکانوں کے ادھار کی صحت",
    "Couldn't load the shops' data: {err}": "دکانوں کا ڈیٹا نہیں کھل سکا: {err}",
    "Load demo network (5 shops)": "ڈیمو نیٹ ورک لوڈ کریں (5 دکانیں)",
    "Remove demo shops": "ڈیمو دکانیں ہٹائیں",
    "No shop data yet": "ابھی دکانوں کا ڈیٹا نہیں",
    "When your shops start using Digital Hisaab Kitaab, their credit health appears here.":
        "جب آپ کی دکانیں ڈیجیٹل حساب کتاب استعمال کریں گی تو ان کے ادھار کی صحت یہاں نظر آئے گی۔",
    "Load the demo network to see how this view works.": "یہ منظر دیکھنے کے لیے ڈیمو نیٹ ورک لوڈ کریں۔",
    "{n} need a visit": "{n} کا دورہ ضروری",
    "Udhaar in the market": "مارکیٹ میں ادھار",
    "{n} customers owing": "{n} گاہکوں پر ادھار",
    "Older than 60 days": "60 دن سے پرانا",
    "across all shops": "تمام دکانوں میں",
    "Outstanding udhaar by shop": "ہر دکان کا بقایا ادھار",
    "Split by how old it is. Shops with the most old udhaar are at the top.":
        "عمر کے لحاظ سے تقسیم۔ جن دکانوں میں پرانا ادھار زیادہ ہے وہ اوپر ہیں۔",
    "Only totals are shown: customer names stay with each shop.": "صرف کل رقمیں دکھائی جاتی ہیں: گاہکوں کے نام دکان کے پاس رہتے ہیں۔",
    "🔴 Visit soon": "🔴 جلد دورہ کریں", "🟡 Watch": "🟡 نظر رکھیں", "🟢 Healthy": "🟢 ٹھیک",
    "Last entry": "آخری اندراج",
    "Entries (30 days)": "اندراجات (30 دن)",
    "Visit first: {shops}. More than a third of their udhaar is over 60 days old, so they may struggle to pay you on time.":
        "پہلے یہاں جائیں: {shops}۔ ان کا ایک تہائی سے زیادہ ادھار 60 دن سے پرانا ہے، اس لیے وہ آپ کو وقت پر ادائیگی میں مشکل محسوس کر سکتے ہیں۔",
    "⬇️ Download (CSV)": "⬇️ ڈاؤن لوڈ (CSV)",
}

# Shop pages (sales, stock, orders, …) live in their own file; existing entries above win.
from .i18n_shop import UR_SHOP  # noqa: E402

for _k, _v in UR_SHOP.items():
    UR.setdefault(_k, _v)

# Risk reasons from ledger.py ("why" column), translated by pattern.
_WHY = [
    (r"Oldest unpaid udhaar is (\d+) days old", "سب سے پرانا ادھار {0} دن کا ہے"),
    (r"Has never made a payment", "کبھی ادائیگی نہیں کی"),
    (r"No payment for (\d+) days", "{0} دن سے کوئی ادائیگی نہیں"),
    (r"Has repaid only (\d+)% of total udhaar", "کل ادھار کا صرف {0}% واپس کیا"),
    (r"Balance is ([\d.]+)x a typical customer's", "بقایا عام گاہک سے {0} گنا ہے"),
    (r"Paying regularly", "باقاعدگی سے ادا کر رہے ہیں"),
    (r"No balance due", "کوئی بقایا نہیں"),
]

# Reminder checks (reminders.check_message labels), translated by pattern.
_CHECKS = [
    (r"Amount Rs ([\d,]+) is in the message", "رقم Rs {0} پیغام میں موجود ہے"),
    (r"Message says Rs ([\d,]+), but the balance is Rs ([\d,]+)", "پیغام میں Rs {0} لکھا ہے، مگر بقایا Rs {1} ہے"),
    (r"Amount Rs ([\d,]+) is missing", "رقم Rs {0} پیغام میں نہیں"),
    (r"Addressed to (.+)", "مخاطب: {0}"),
    (r"Starts politely \(Salam\)", "سلام سے شروع ہوتا ہے"),
    (r"No threats, interest or penalties", "کوئی دھمکی، سود یا جرمانہ نہیں"),
    (r"No blanks or placeholders left", "کوئی خالی جگہ باقی نہیں"),
    (r"Short enough for WhatsApp", "واٹس ایپ کے لیے مناسب لمبائی"),
    (r"WhatsApp number is valid", "واٹس ایپ نمبر درست ہے"),
    (r"No valid WhatsApp number yet", "ابھی درست واٹس ایپ نمبر نہیں"),
]


def _by_pattern(text: str, table) -> str:
    for pat, ur in table:
        m = re.fullmatch(pat, text.strip())
        if m:
            return ur.format(*m.groups())
    return text


class Translator:
    def __init__(self, lang: str = "en"):
        self.lang = lang if lang in ("en", "ur") else "en"

    def __call__(self, text: str, /, **kw) -> str:
        out = UR.get(text, EN_LONG.get(text, text)) if self.lang == "ur" else EN_LONG.get(text, text)
        return out.format(**kw) if kw else out

    def why(self, text: str) -> str:
        """Translate a '; '-joined list of risk reasons."""
        if self.lang != "ur" or not isinstance(text, str):
            return text
        return "؛ ".join(_by_pattern(p, _WHY) for p in text.split("; "))

    def check(self, c: dict) -> str:
        return _by_pattern(c["label"], _CHECKS) if self.lang == "ur" else c["label"]
