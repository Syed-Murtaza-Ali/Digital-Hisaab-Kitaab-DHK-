from khata import metrics, pages


def e(name, amount, kind="credit", d="2026-11-01"):
    return {"customer_name": name, "amount": amount, "entry_type": kind, "date": d}


def test_perfect_read():
    truth = [e("Aslam bhai", 500), e("Nasreen", 200, "payment")]
    c = metrics.compare([dict(x) for x in truth], truth)
    assert c["lines_found"] == 2 and c["lines_perfect"] == 2 and c["lines_missed"] == 0


def test_misread_amount_is_amount_error_not_missed_line():
    truth = [e("Aslam", 500), e("Bilal", 900)]
    pred = [e("Aslam", 800), e("Bilal", 900)]
    c = metrics.compare(pred, truth)
    assert c["lines_found"] == 2 and c["amount_ok"] == 1 and c["name_ok"] == 2
    assert c["lines_perfect"] == 1


def test_missed_and_invented_lines():
    truth = [e("Aslam", 500), e("Bilal", 900)]
    pred = [e("Aslam", 500), e("Zubair", 50)]
    c = metrics.compare(pred, truth)
    assert c["lines_missed"] == 1 and c["lines_extra"] == 1
    r = metrics.rates(c)
    assert r["line_recall"] == 0.5 and r["line_precision"] == 0.5


def test_same_customer_twice_pairs_by_amount():
    truth = [e("Aslam", 500), e("Aslam", 300, "payment")]
    pred = [e("Aslam", 300, "payment"), e("Aslam", 500)]
    c = metrics.compare(pred, truth)
    assert c["lines_perfect"] == 2


def test_urdu_name_with_transliteration_matches_edit():
    truth = [e("Aslam", 500)]
    pred = [e("اسلم (Aslam)", 500)]
    assert metrics.compare(pred, truth)["name_ok"] == 1


def test_nan_and_missing_dates():
    truth = [{"customer_name": "A", "amount": 10, "entry_type": "credit", "date": None}]
    pred = [{"customer_name": "A", "amount": 10.0, "entry_type": "credit", "date": float("nan")}]
    assert metrics.compare(pred, truth)["date_ok"] == 1


def test_pdf_pages(tmp_path):
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument.new()
    for _ in range(3):
        doc.new_page(300, 400)
    path = tmp_path / "x.pdf"
    doc.save(str(path))
    data = path.read_bytes()
    assert pages.is_pdf(data) and pages.pdf_page_count(data) == 3
    imgs = pages.load_pages(data, "x.pdf")
    assert len(imgs) == 3 and imgs[0][:2] == b"\xff\xd8"  # JPEG
    assert pages.load_pages(b"\xff\xd8abc", "photo.jpg") == [b"\xff\xd8abc"]
