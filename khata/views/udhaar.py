"""Udhaar khata pages: scan a page, credit book, reminders, add entry, accuracy test."""
from __future__ import annotations

import json
import time

import pandas as pd
import streamlit as st

from .. import insights, llm, metrics, pages, storage, ui, voice
from ..extract import ExtractionUnavailable, extract_page
from ..ledger import ageing_totals, normalize_name
from ..reminders import check_message, make_reminder, problems, to_pk_msisdn, whatsapp_link
from .home import shop_day_extra
from .common import (BUCKETS, MODE_LABELS, SAMPLES, check_and_save, ctx, first_line, ledger_data,
                     link, pdf_count, pdf_page, risk_word, type_label)


def scan() -> None:
    """Photo or PDF of a khata page -> checked lines -> credit book."""
    C = ctx()
    t, today, model = C.t, C.today, C.model
    ui.hero(C.shop, C.t("Snap your khata page: the AI reads every line, you check it"))
    draft = st.session_state.get("draft")
    ui.steps(2 if draft else 1, (t("Photo"), t("Check"), t("Save")))
    left, right = st.columns([5, 6], gap="large")

    with left, st.container(border=True, key="card_1"):
        ui.heading(t("Photo of the page"),
                   t("Handwritten Urdu, English or Roman Urdu. Keep the page flat and well lit."))
        src = st.segmented_control("Source", ["upload", "camera", "sample"], required=True, default="upload",
                                   label_visibility="collapsed",
                                   format_func=lambda k: {"upload": t("📁 Upload"), "camera": t("📸 Camera"),
                                                          "sample": t("🧪 Sample")}[k]) or "upload"
        image_bytes, sample_name, page_label, file_kind = None, None, "", ""
        if src == "camera":
            cam = st.camera_input(t("Take a photo"), label_visibility="collapsed")
            image_bytes = cam.getvalue() if cam else None
            page_label, file_kind = f"camera {time.strftime('%H:%M:%S')}", "camera"
        elif src == "sample":
            sample_name = st.selectbox(t("Sample"), [p.stem for p in sorted(SAMPLES.glob("page*.jpg"))])
            image_bytes = (SAMPLES / f"{sample_name}.jpg").read_bytes()
            page_label, file_kind = sample_name, "sample"
        else:
            up = st.file_uploader(t("Photo or PDF"), type=["jpg", "jpeg", "png", "webp", "pdf"],
                                  label_visibility="collapsed",
                                  help=t("A PDF can have several pages; you read and check one page at a time."))
            if up and pages.is_pdf(up.getvalue(), up.name):
                try:
                    n_pages = pdf_count(up.getvalue())
                    pno = st.selectbox(t("Page (this PDF has {n})", n=n_pages), range(1, n_pages + 1),
                                       format_func=lambda i: t("Page {i} of {n}", i=i, n=n_pages)) \
                        if n_pages > 1 else 1
                    image_bytes = pdf_page(up.getvalue(), pno - 1)
                    page_label, file_kind = f"{up.name} p{pno}", "pdf"
                except pages.PageError as exc:
                    st.error(str(exc))
            elif up:
                image_bytes = up.getvalue()
                page_label, file_kind = up.name, "photo"
        if image_bytes:
            st.image(image_bytes, width="stretch")
        mode = st.segmented_control(
            t("Reading mode"), list(MODE_LABELS), required=True, default="normal", key="read_mode",
            format_func=lambda k: t(MODE_LABELS[k]), width="stretch",
            help=t("Quick: fastest. Normal: a little more care. Careful: slowest, for messy pages. "
                   "Compare them in the Accuracy tab.")) or "normal"
        read = st.button(t("🔍 Read this page"), type="primary", width="stretch", disabled=not image_bytes)

        if read:
            t0 = time.time()
            with st.spinner(t("Reading handwriting…")):
                try:
                    result = extract_page(image_bytes, today=today, model=model, mode=mode)
                    st.session_state.draft = result["entries"]
                    st.session_state.draft_ai = [dict(e) for e in result["entries"]]  # for the accuracy log
                    st.session_state.draft_meta = {
                        "page_label": page_label, "file_kind": file_kind, "model": llm.last_model_used,
                        "mode": mode, "seconds": round(time.time() - t0, 1),
                        "page_language": result.get("page_language", "")}
                    st.session_state.draft_notes = result.get("notes", "")
                    st.session_state.draft_lang = result.get("page_language", "")
                    st.session_state.read_time = (round(time.time() - t0, 1), llm.last_model_used,
                                                  mode, list(llm.last_attempts))
                except ExtractionUnavailable as exc:
                    for k in ("draft", "draft_ai", "read_time"):
                        st.session_state.pop(k, None)
                    st.error(t("Couldn't read with AI: {err}", err=exc))
                    if sample_name:
                        data = json.loads((SAMPLES / f"{sample_name}.json").read_text())
                        st.session_state.draft = data["entries"]
                        st.session_state.draft_notes = t("Offline demo: showing the pre-read version of this sample.")
                        st.session_state.draft_lang = "roman_urdu"
            st.rerun()

    with right, st.container(border=True, key="card_2"):
        if not st.session_state.get("draft"):
            ui.empty("🧾", t("Nothing read yet"),
                     t("Add a photo on the left and press Read this page. The lines will appear here for you to check."))
        else:
            ui.heading(t("Check and correct"), t("Fix anything the AI misread, then save. You can add or delete rows."))
            rt = st.session_state.get("read_time")
            meta = []
            if rt:
                secs, used, rmode, attempts = rt
                meta.append(f"⏱️ {secs} s · {used} · {t(MODE_LABELS.get(rmode, rmode))}")
            if st.session_state.get("draft_lang"):
                meta.append(f"🌐 {st.session_state.draft_lang.replace('_', ' ')}")
            if meta:
                st.caption("  ·  ".join(meta))
            if rt and len(rt[3]) > 1:
                with st.expander(t("Why did it take this long?")):
                    st.dataframe(rt[3], hide_index=True)
            if st.session_state.get("draft_notes"):
                st.info(st.session_state.draft_notes, icon="📝")
            check_and_save("draft", "draft_ai", "draft_meta", "editor", "photo")


def credit_book() -> None:
    """Who owes what, ageing, alerts."""
    C = ctx()
    t, DARK = C.t, C.dark
    ui.hero(C.shop, C.t("Who owes what, for how long, and who to remind first"))
    entries, summary, owing = ledger_data()
    BUCKET_NAMES = {b: t(b) for b in BUCKETS}
    if summary.empty:
        with st.container(border=True, key="card_3"):
            ui.empty("📒", t("Your credit book is empty"),
                     t("Scan a khata page, add an entry, or load the demo from the sidebar (🗂️ Data)."))
    else:
        overdue = float(summary[BUCKETS[2:]].sum().sum())
        n_high = int((owing.risk == "High").sum())
        ui.kpis([
            (t("Total udhaar outstanding"), f"Rs {owing.outstanding.sum():,.0f}",
             t("across {n} customers", n=len(owing))),
            (t("Customers owing"), f"{len(owing)}", t("of {n} in the book", n=len(summary))),
            (t("High-risk customers"), f"{n_high}", t("need a reminder soon") if n_high else t("none right now")),
            (t("Overdue 60+ days"), f"Rs {overdue:,.0f}",
             t("{p} of all udhaar", p=f"{overdue / owing.outstanding.sum():.0%}") if len(owing) else "—"),
        ])

        left, right = st.columns([6, 5], gap="large")
        with left, st.container(border=True, key="card_4"):
            ui.heading(t("How old is the udhaar?"), t("Outstanding amount by age of the unpaid entries"))
            totals = {BUCKET_NAMES[k]: v for k, v in ageing_totals(summary).items()}
            counts = {BUCKET_NAMES[b]: int((summary[b] > 0).sum()) for b in BUCKETS}
            st.altair_chart(ui.ageing_chart(totals, counts, DARK, {
                "age": t("Age"), "outstanding": t("Outstanding"), "customers": t("Customers")}), width="stretch")
        with right, st.container(border=True, key="card_5"):
            alerts = owing[owing.risk != "Low"].head(5)
            ui.heading(t("Needs attention"), t("Highest risk first"))
            if alerts.empty:
                ui.empty("🎉", t("All good"), t("No one is overdue right now."))
            for r in alerts.itertuples():
                ui.alert(r.customer, r.outstanding, t.why(r.why), r.risk, t(f"{r.risk} risk"))

        with st.container(border=True, key="card_6"):
            ui.heading(t("Who owes what"), t("Sorted by risk. Click a column title to sort."))
            show = pd.DataFrame({
                t("Customer"): summary.customer,
                t("Phone"): summary.phone.fillna("—"),
                t("Outstanding"): summary.outstanding,
                t("Risk"): summary.risk.map(risk_word),
                t("Score"): summary.risk_score,
                t("Oldest unpaid (days)"): summary.oldest_unpaid_days,
                t("Last payment"): summary.last_payment.map(
                    lambda d: d.strftime("%d %b %Y") if pd.notna(d) and d else t("never")),
                t("Why"): summary.why.map(t.why),
            })
            st.dataframe(show, width="stretch", hide_index=True, column_config={
                t("Outstanding"): st.column_config.NumberColumn(format="Rs %d"),
                t("Score"): st.column_config.ProgressColumn(min_value=0, max_value=100, format="%d"),
                t("Why"): st.column_config.TextColumn(width="large"),
            })
            c1, c2 = st.columns([1, 1])
            with c1.popover(t("📂 Customer history"), width="stretch"):
                who = st.selectbox(t("Customer"), summary.customer, key="hist_who")
                hist = pd.DataFrame(entries)
                hist = hist[hist.customer_name.map(normalize_name) == normalize_name(who)]
                st.dataframe(pd.DataFrame({t("Date"): hist.date, t("Type"): hist.entry_type.map(type_label),
                                           t("Amount"): hist.amount, t("Items"): hist["items"]}),
                             hide_index=True, width="stretch",
                             column_config={t("Amount"): st.column_config.NumberColumn(format="Rs %d")})
            c2.download_button(t("⬇️ Download ledger (CSV)"),
                               pd.DataFrame(entries).to_csv(index=False).encode("utf-8-sig"),
                               "khata_ledger.csv", "text/csv", width="stretch")
            with st.expander(t("Ageing breakdown per customer")):
                money = ["total_credit", "total_paid", "outstanding", *BUCKETS]
                st.dataframe(summary[["customer", *money]].rename(columns={
                    "customer": t("Customer"), "total_credit": t("Udhaar given"), "total_paid": t("Paid back"),
                    "outstanding": t("Outstanding"), **BUCKET_NAMES}),
                    hide_index=True, width="stretch",
                    column_config={c: st.column_config.NumberColumn(format="Rs %d")
                                   for c in [t("Udhaar given"), t("Paid back"), t("Outstanding"),
                                             *BUCKET_NAMES.values()]})


def reminders() -> None:
    """Checked WhatsApp reminders and the daily summary."""
    C = ctx()
    t, shop_id, shop, today, model, use_ai, LANG = C.t, C.shop_id, C.shop, C.today, C.model, C.use_ai, C.lang
    ui.hero(C.shop, C.t("Polite, checked WhatsApp reminders and your daily summary"))
    entries, summary, owing = ledger_data()
    kind = st.segmented_control("msg", ["customer", "daily"], required=True, default="customer", key="msg_kind",
                                label_visibility="collapsed",
                                format_func=lambda k: t("👤 Reminder to a customer") if k == "customer"
                                else t("📅 My daily summary")) or "customer"

    if kind == "daily":
        left, right = st.columns([5, 6], gap="large")
        with left, st.container(border=True, key="card_12"):
            ui.heading(t("Today's summary on your WhatsApp"),
                       t("At closing time, send yourself today's udhaar, payments and who to remind tomorrow."))
            try:
                saved_phone = storage.get_setting(shop_id, "owner_phone", "") or ""
            except Exception:  # noqa: BLE001
                saved_phone = ""
            owner_phone = st.text_input(t("Your WhatsApp number"), value=saved_phone, placeholder="03xx-xxxxxxx")
            if owner_phone != saved_phone:
                if to_pk_msisdn(owner_phone):
                    try:
                        storage.set_setting(shop_id, "owner_phone", owner_phone)
                        st.toast(t("Number saved"), icon="✅")
                    except Exception as exc:  # noqa: BLE001
                        st.warning(first_line(exc))
                elif owner_phone:
                    st.warning(t("That doesn't look like a Pakistani mobile number (03xx-xxxxxxx)."))
            msg_lang = st.segmented_control(t("Message language"), ["ur", "en"], required=True, default=LANG, key="sum_lang",
                                            format_func=lambda k: "اردو" if k == "ur" else "English") or "ur"
            st.caption(t("🔒 WhatsApp opens with the summary ready; you press Send. Sending it automatically "
                         "every evening needs the paid WhatsApp Business API: a later step."))
        with right, st.container(border=True, key="card_13"):
            ui.heading(t("Preview"))
            text = insights.daily_summary(entries, summary, today, shop, msg_lang, extra=shop_day_extra())
            ui.whatsapp_preview(t("You"), text, t("WhatsApp preview"))
            st.write("")
            st.link_button(t("📲 Send to my WhatsApp"), whatsapp_link(owner_phone, text), type="primary",
                           width="stretch", disabled=not to_pk_msisdn(owner_phone))
            if not to_pk_msisdn(owner_phone):
                st.caption(t("Add your number on the left to enable the button."))

    elif owing.empty:
        with st.container(border=True, key="card_7"):
            ui.empty("🤝", t("Nobody owes anything"), t("Reminders appear here when a customer has udhaar."))
    else:
        idx = owing.set_index("customer")
        rem = st.session_state.get("reminder")
        left, right = st.columns([5, 6], gap="large")
        with left, st.container(border=True, key="card_8"):
            ui.heading(t("Choose a customer"), t("Highest risk first"))
            pick = st.selectbox(t("Customer"), owing.customer, label_visibility="collapsed",
                                format_func=lambda c: f"{c}  ·  Rs {idx.outstanding[c]:,.0f}  ·  "
                                                      f"{t(idx.risk[c] + ' risk')}")
            row = idx.loc[pick]
            st.markdown(
                f"<div style='display:flex;gap:.6rem;align-items:center;margin:.3rem 0 .6rem'>"
                f"{ui.badge(row.risk, t(row.risk + ' risk'))}<span style='opacity:.75'>Rs {row.outstanding:,.0f} · "
                f"{t('oldest unpaid {d} days', d=int(row.oldest_unpaid_days))}</span></div>",
                unsafe_allow_html=True)
            st.caption(f"📌 {t.why(row.why)}")
            if st.button(t("✨ Write reminder"), type="primary", width="stretch"):
                with st.spinner(t("Writing a polite message…")):
                    hist = [e for e in entries if normalize_name(e["customer_name"]) == normalize_name(pick)
                            and e["entry_type"] == "credit" and e.get("items")]
                    items = hist[-1]["items"] if hist else None
                    msg, how, why_not = make_reminder(pick, row.outstanding, row.risk,
                                                      int(row.oldest_unpaid_days), shop, items, use_ai, model)
                st.session_state.reminder = (pick, msg, how, why_not)
                st.session_state.pop("rem_edit", None)
                st.rerun()
            st.caption(t("🔒 Nothing is sent automatically. WhatsApp opens with the message ready; you press Send."))

        with right, st.container(border=True, key="card_9"):
            if not rem or rem[0] != pick:
                ui.steps(1, (t("Write"), t("Check"), t("Send")))
                ui.empty("💬", t("No message yet"), t("Press Write reminder to draft a polite Urdu message."))
            else:
                _, msg, how, why_not = rem
                if how == "ai":
                    st.caption(t("✨ Written by AI, then checked below."))
                elif use_ai and why_not:
                    st.warning(t("AI couldn't write this one, so the saved template was used and checked below. "
                                 "Reason: {why}", why=why_not), icon="ℹ️")
                else:
                    st.caption(t("📄 Saved template, checked below."))
                with st.expander(t("✏️ Edit message")):
                    msg = st.text_area(t("Message"), msg, height=170, label_visibility="collapsed", key="rem_edit")
                phone = row.phone if isinstance(row.phone, str) else None
                if not phone:
                    phone = st.text_input(t("Customer's WhatsApp number"), placeholder="03xx-xxxxxxx")
                checks = check_message(msg, pick, float(row.outstanding), phone)
                bad = problems(checks)
                ui.steps(2 if bad else 3, (t("Write"), t("Check"), t("Send")))
                ui.whatsapp_preview(pick, msg, t("WhatsApp preview"))
                ui.heading(t("Checks before sending"))
                ui.checklist([("ok" if c["ok"] else "bad" if c["critical"] else "warn", t.check(c))
                              for c in checks])
                override = False
                if bad:
                    st.error(t("Fix the message (✏️ Edit message) or write it again before sending."), icon="⛔")
                    override = st.checkbox(t("I have read the message and want to send it anyway"))
                st.link_button(t("📲 Open in WhatsApp"), whatsapp_link(phone, msg), type="primary",
                               width="stretch", disabled=bool(bad) and not override)


def add_entry() -> None:
    """Voice / sentence / quick form entry."""
    C = ctx()
    t, shop_id, today, model = C.t, C.shop_id, C.today, C.model
    ui.hero(C.shop, C.t("Speak, type a sentence or fill the form"))
    if "sales" in C.modules or "orders" in C.modules:
        link("sales" if "sales" in C.modules else "orders",
             t("For a sale, an expense, stock bought or a supplier payment, say it on this page instead"), "🎤")
    entries, summary, owing = ledger_data()
    left, right = st.columns([6, 5], gap="large")
    with left, st.container(border=True, key="card_14"):
        ui.heading(t("🎤 Say it or type it"),
                   t("For example: “Aslam ko 500 ka udhaar, Bilal ne 300 diye”. You check the lines before saving."))
        audio = st.audio_input(t("Record a voice note"), key="voice_audio")
        sentence = st.text_input(t("…or type a sentence"), key="voice_text",
                                 placeholder="Aslam ko 500 ka udhaar, Bilal ne 300 diye")
        if st.button(t("🧠 Understand"), type="primary", width="stretch", disabled=not (audio or sentence.strip())):
            t0 = time.time()
            with st.spinner(t("Listening…") if audio else t("Reading…")):
                res, how, err = None, "", ""
                try:
                    res = voice.from_audio(audio.getvalue(), "audio/wav", today, model) if audio \
                        else voice.from_text_ai(sentence, today, model)
                    how = "ai"
                except llm.LLMUnavailable as exc:
                    err = str(exc)
                    if not audio:  # typed sentence: the offline rules still work
                        res, how = {"transcript": sentence, "entries": voice.parse_rules(sentence, today)}, "rules"
                if res is not None:
                    st.session_state.voice_draft = res["entries"] or [
                        {"customer_name": "", "entry_type": "credit", "amount": None, "date": today.isoformat()}]
                    st.session_state.voice_meta = {
                        "page_label": t("voice note") if audio else sentence[:60], "file_kind":
                        "voice" if audio else "sentence", "model": llm.last_model_used if how == "ai" else "rules",
                        "mode": "quick" if how == "ai" else "rules", "seconds": round(time.time() - t0, 1),
                        "page_language": "speech" if audio else "text"}
                    st.session_state.voice_transcript = res.get("transcript", "")
                    st.session_state.voice_how = (how, err)
                    if how == "ai":
                        st.session_state.voice_ai = [dict(e) for e in res["entries"]]
                    else:
                        st.session_state.pop("voice_ai", None)
                else:
                    st.error(t("Couldn't understand the voice note with AI: {err}. Type the sentence instead: "
                               "that works even without AI.", err=err))

        if st.session_state.get("voice_draft"):
            how, err = st.session_state.get("voice_how", ("", ""))
            if st.session_state.get("voice_transcript"):
                st.caption(t("Heard: “{text}”", text=st.session_state.voice_transcript))
            if how == "rules":
                st.warning(t("AI wasn't available, so the built-in rules read your sentence. Check every line. ({err})",
                             err=err), icon="ℹ️")
            check_and_save("voice_draft", "voice_ai", "voice_meta", "voice_editor", "voice")

    with right, st.container(border=True, key="card_10"):
        ui.heading(t("Quick entry"), t("For a single sale or payment at the counter"))
        with st.form("add", clear_on_submit=True, border=False):
            kind_ = st.segmented_control(t("Type"), ["credit", "payment"], required=True, default="credit",
                                         format_func=lambda k: t("🧾 Udhaar diya") if k == "credit"
                                         else t("💵 Paise mile"))
            name = st.text_input(t("Customer name"), placeholder="e.g. Aslam bhai")
            c1, c2 = st.columns(2)
            amt = c1.number_input(t("Amount (Rs)"), min_value=0, step=50)
            d = c2.date_input(t("Date"), value=today)
            c3, c4 = st.columns(2)
            phone = c3.text_input(t("Phone (optional)"), placeholder="03xx-xxxxxxx")
            items = c4.text_input(t("Items (optional)"), placeholder="aata, cheeni…")
            if st.form_submit_button(t("Add to credit book"), type="primary", width="stretch"):
                if not name or amt <= 0:
                    st.error(t("Enter a name and an amount."))
                else:
                    storage.add_entries([dict(customer_name=name, entry_type=kind_ or "credit", amount=amt,
                                              date=d.isoformat(), phone=phone or None,
                                              items=items or None, raw_text="", confidence=1.0,
                                              source="manual")], shop_id)
                    st.toast(t("Added for {name}", name=name), icon="✅")
                    st.rerun()

    with st.container(border=True, key="card_11"):
        ui.heading(t("Recent entries"))
        if not entries:
            ui.empty("🗒️", t("No entries yet"), t("Your latest entries will show here."))
        else:
            recent = pd.DataFrame(entries).sort_values("id", ascending=False).head(8)
            src_names = {"photo": t("📷 Photo"), "manual": t("✍️ Manual"), "demo": t("🧪 Demo"),
                         "voice": t("🎤 Voice")}
            st.dataframe(pd.DataFrame({
                t("Date"): recent.date, t("Customer"): recent.customer_name,
                t("Type"): recent.entry_type.map(type_label), t("Amount"): recent.amount,
                t("Source"): recent.source.map(src_names).fillna(recent.source)}),
                hide_index=True, width="stretch",
                column_config={t("Amount"): st.column_config.NumberColumn(format="Rs %d")})


def accuracy() -> None:
    """Reading-accuracy test results."""
    C = ctx()
    t, shop_id = C.t, C.shop_id
    ui.hero(C.shop, C.t("How well does the AI read your pages?"))
    with st.expander(t("How to run the accuracy test (Testing Report, Stage 6)"), expanded=False):
        st.markdown(t("ACCURACY_HELP"))
    try:
        reads = pd.DataFrame(storage.all_reads(shop_id))
    except Exception as exc:  # noqa: BLE001
        st.error(t("Couldn't load the test log: {err}", err=first_line(exc)), icon="🔴")
        reads = pd.DataFrame()

    if reads.empty:
        with st.container(border=True, key="card_t0"):
            ui.empty("🧪", t("No tested pages yet"),
                     t("Read a page, correct it carefully and save it with the accuracy box ticked. "
                       "Results appear here."))
    else:
        count_cols = ["truth_lines", "ai_lines", "lines_found", "lines_missed", "lines_extra",
                      "lines_perfect", "name_ok", "amount_ok", "type_ok", "date_ok"]
        reads[count_cols] = reads[count_cols].apply(pd.to_numeric, errors="coerce").fillna(0)
        reads["seconds"] = pd.to_numeric(reads["seconds"], errors="coerce")
        r = metrics.rates(reads[count_cols].sum())
        pct = lambda v: "—" if v is None else f"{v:.0%}"  # noqa: E731
        ui.kpis([
            (t("Pages tested"), f"{len(reads)}", t("{n} true lines", n=int(reads.truth_lines.sum()))),
            (t("Lines found"), pct(r["line_recall"]),
             t("{m} missed · {x} invented", m=int(reads.lines_missed.sum()), x=int(reads.lines_extra.sum()))),
            (t("Amounts right"), pct(r["amount_accuracy"]), t("names right: {p}", p=pct(r["name_accuracy"]))),
            (t("Lines with no fix needed"), pct(r["perfect_lines"]),
             t("avg {s} s per page", s=f"{reads.seconds.mean():.1f}") if reads.seconds.notna().any() else ""),
        ])

        with st.container(border=True, key="card_t1"):
            ui.heading(t("Compare"), t("Which model and mode is fastest and most accurate, and which kinds of "
                                       "page are hardest."))
            by = st.segmented_control(t("Group by"), ["mm", "lang", "src"], required=True, default="mm", key="acc_by",
                                      format_func=lambda k: {"mm": t("Model & mode"), "lang": t("Page language"),
                                                             "src": t("Source")}[k]) or "mm"
            keys = {"mm": ["model", "mode"], "lang": ["page_language"], "src": ["file_kind"]}[by]
            label = {"model": t("Model"), "mode": t("Mode"), "page_language": t("Language"),
                     "file_kind": t("Source")}
            groups = []
            for vals, g in reads.groupby([reads[k].fillna("?").replace("", "?") for k in keys]):
                vals = vals if isinstance(vals, tuple) else (vals,)
                gr = metrics.rates(g[count_cols].sum())
                groups.append({**{label[k]: v for k, v in zip(keys, vals)}, t("Pages"): len(g),
                               t("Avg seconds"): round(g.seconds.mean(), 1),
                               t("Slowest (s)"): round(g.seconds.max(), 1),
                               t("Lines found"): gr["line_recall"], t("No invented lines"): gr["line_precision"],
                               t("Names"): gr["name_accuracy"], t("Amounts"): gr["amount_accuracy"],
                               t("Udhaar/payment"): gr["type_accuracy"], t("Dates"): gr["date_accuracy"],
                               t("No fix needed"): gr["perfect_lines"]})
            pct_cols = [t(k) for k in ["Lines found", "No invented lines", "Names", "Amounts", "Udhaar/payment",
                                       "Dates", "No fix needed"]]
            gdf = pd.DataFrame(groups)
            gdf[pct_cols] = gdf[pct_cols].apply(pd.to_numeric, errors="coerce") * 100
            st.dataframe(gdf, hide_index=True, width="stretch", column_config={
                k: st.column_config.NumberColumn(k, format="%.0f%%") for k in pct_cols})
            st.caption(t("Field accuracy is out of all true lines: a missed line counts as wrong for every field. "
                         "Mode 'fast' in older rows is today's Normal."))

        with st.container(border=True, key="card_t2"):
            ui.heading(t("Every tested page"))
            per_page = reads[["created_at", "page_label", "file_kind", "model", "mode", "seconds",
                              "page_language", *count_cols]].copy()
            st.dataframe(per_page, hide_index=True, width="stretch", column_config={
                "created_at": t("When"), "page_label": t("Page"), "file_kind": t("Source"),
                "model": t("Model"), "mode": t("Mode"),
                "seconds": st.column_config.NumberColumn(t("Seconds"), format="%.1f"),
                "page_language": t("Language"), "truth_lines": t("True lines"), "ai_lines": t("AI lines"),
                "lines_found": t("Found"), "lines_missed": t("Missed"), "lines_extra": t("Invented"),
                "lines_perfect": t("Perfect"), "name_ok": t("Names"), "amount_ok": t("Amounts"),
                "type_ok": t("Udhaar/payment"), "date_ok": t("Dates")})
            c1, c2, c3 = st.columns([2, 2, 1])
            c1.download_button(t("⬇️ Results (CSV, for the report)"), per_page.to_csv(index=False),
                               "hisaab_kitaab_accuracy.csv", "text/csv", width="stretch")
            c2.download_button(t("⬇️ Full log with AI vs. saved lines (CSV)"), reads.to_csv(index=False),
                               "hisaab_kitaab_accuracy_full.csv", "text/csv", width="stretch",
                               help=t("Contains customer names: don't put it in the report as it is."))
            with c3.popover(t("🧹 Clear"), width="stretch"):
                st.write(t("Delete the whole test log? The credit book is not touched."))
                if st.button(t("Yes, clear test log"), type="primary"):
                    storage.clear_reads(shop_id)
                    st.rerun()

