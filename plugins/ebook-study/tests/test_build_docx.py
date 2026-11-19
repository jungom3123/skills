import re
import zipfile

import pytest
from docx import Document
from docx.oxml.ns import qn

from conftest import make_png, run_cli, write

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
FONT_ATTRS = ("ascii", "hAnsi", "eastAsia", "cs")


def add_images(book):
    """--final이 통과하도록 그림 파일을 만들고 outline.md의 모든 절을 체크한다."""
    make_png(book / "images" / "01-02-1.png")
    make_png(book / "images" / "02-00-1.png", color=(200, 80, 60))
    outline = book / "outline.md"
    outline.write_text(outline.read_text(encoding="utf-8").replace("- [ ]", "- [x]"), encoding="utf-8")


def build(book, mode):
    code, data = run_cli("build_docx.py", book, mode)
    return code, data


@pytest.fixture
def final_doc(book):
    add_images(book)
    code, data = build(book, "--final")
    assert code == 0, data
    return book, data


@pytest.fixture
def draft_doc(book):
    code, data = build(book, "--draft")
    assert code == 0, data
    return book, data


def headings(doc):
    out = []
    for p in doc.paragraphs:
        if p.style.name.startswith("Heading") or p.style.name in ("Title", "TOC Heading"):
            out.append((p.style.name, p.text))
    return out


def xml_part(path, name):
    with zipfile.ZipFile(path) as z:
        return z.read(name).decode("utf-8")


def body_text_before_appendix(doc):
    texts = []
    for p in doc.paragraphs:
        if p.style.name == "Heading 1" and p.text == "참고자료":
            break
        texts.append(p.text)
    return "\n".join(texts)


# ---------- 경로·기본 ----------

def test_output_paths(book):
    code, data = build(book, "--draft")
    assert code == 0 and data["ok"] is True
    assert data["path"].replace("\\", "/").endswith("sample-book/output/sample-book-초안.docx")
    add_images(book)
    code, data = build(book, "--final")
    assert code == 0 and data["path"].replace("\\", "/").endswith("sample-book/output/sample-book.docx")


def test_all_rfonts_pretendard_no_theme(final_doc):
    book, data = final_doc
    for part in ("word/styles.xml", "word/document.xml"):
        xml = xml_part(data["path"], part)
        fonts = re.findall(r"<w:rFonts\b[^>]*>", xml)
        if part == "word/styles.xml":
            assert fonts
        for tag in fonts:
            assert "Theme" not in tag and "theme" not in tag, tag
            for attr in FONT_ATTRS:
                assert f'w:{attr}="Pretendard"' in tag, (part, tag)


def test_toc_field_and_update_fields(final_doc):
    _, data = final_doc
    doc_xml = xml_part(data["path"], "word/document.xml")
    assert re.search(r'<w:fldSimple w:instr="TOC \\o &quot;1-3&quot; \\h \\z \\u"', doc_xml)
    settings = xml_part(data["path"], "word/settings.xml")
    assert re.search(r'<w:updateFields w:val="true"\s*/>', settings)
    # 스키마 순서: updateFields는 compat보다 앞
    assert settings.index("w:updateFields") < settings.index("<w:compat")


def test_title_and_heading_order(final_doc):
    _, data = final_doc
    doc = Document(data["path"])
    assert headings(doc) == [
        ("Title", "처음 만나는 ETF"),
        ("TOC Heading", "목차"),
        ("Heading 1", "1장. ETF란 무엇인가"),
        ("Heading 2", "펀드와 주식 사이"),
        ("Heading 3", "두 상품의 장점"),
        ("Heading 2", "시장에서 사고파는 펀드"),
        ("Heading 3", "거래 방식 비교"),
        ("Heading 4", "주문하는 순서"),
        ("Heading 2", "ETF의 시작"),
        ("Heading 1", "2장. ETF 고르는 법"),  # 02-00 → Heading 2 없음
        ("Heading 3", "비용"),
        ("Heading 3", "추적오차"),
        ("Heading 1", "참고자료"),
        ("Heading 2", "1장. ETF란 무엇인가"),
        ("Heading 2", "2장. ETF 고르는 법"),
    ]


def test_chapter_page_breaks(final_doc):
    _, data = final_doc
    doc = Document(data["path"])
    h1 = {p.text: p for p in doc.paragraphs if p.style.name == "Heading 1"}
    assert h1["2장. ETF 고르는 법"].paragraph_format.page_break_before is True
    assert h1["1장. ETF란 무엇인가"].paragraph_format.page_break_before is True  # 목차 뒤 새 페이지
    assert h1["참고자료"].paragraph_format.page_break_before is True


def test_chapter_lead_line(final_doc):
    _, data = final_doc
    doc = Document(data["path"])
    assert any(p.text == "이 장을 읽고 나면: ETF가 펀드·주식과 어떻게 다른지 설명할 수 있다." for p in doc.paragraphs)


def test_book_md_meta_not_in_output(final_doc):
    _, data = final_doc
    text = "\n".join(p.text for p in Document(data["path"]).paragraphs)
    for word in ("목차 승인", "## 진행", "독자:", "절당 목표", "<!--", "IMAGE", "-->"):
        assert word not in text


def test_table(final_doc):
    _, data = final_doc
    doc = Document(data["path"])
    assert len(doc.tables) == 1
    t = doc.tables[0]
    assert len(t.rows) == 3 and len(t.columns) == 3
    assert [c.text for c in t.rows[0].cells] == ["구분", "일반 펀드", "ETF"]
    assert [c.text for c in t.rows[2].cells] == ["거래 장소", "판매 회사", "증권 계좌"]
    assert t.style.name == "Table Grid"
    assert t.rows[0]._tr.find(f"{W}trPr/{W}tblHeader") is not None
    # 머리글 행이 페이지 끝에 홀로 남지 않게 다음 행과 붙인다.
    assert all(p.paragraph_format.keep_with_next for c in t.rows[0].cells for p in c.paragraphs)


def test_lists_and_bold(final_doc):
    _, data = final_doc
    doc = Document(data["path"])
    bullets = [p.text for p in doc.paragraphs if p.style.name == "List Bullet"]
    numbers = [p.text for p in doc.paragraphs if p.style.name == "List Number"]
    assert bullets == [
        "분산 투자: 한 번만 사도 수십 개 회사에 나누어 투자하는 효과가 있습니다.",
        "쉬운 거래: 주식처럼 증권 계좌에서 바로 사고팔 수 있습니다.",
    ]
    assert numbers == ["증권 앱에서 ETF 이름을 검색합니다.", "사고 싶은 수량과 가격을 입력합니다."]
    p = next(p for p in doc.paragraphs if p.style.name == "List Bullet")
    assert [(r.text, bool(r.bold)) for r in p.runs][:2] == [("분산 투자", True), (": 한 번만 사도 수십 개 회사에 나누어 투자하는 효과가 있습니다.", False)]


def test_box_paragraph(final_doc):
    _, data = final_doc
    doc = Document(data["path"])
    p = next(p for p in doc.paragraphs if "궁금증" in p.text)
    assert p.text == "궁금증: ETF도 원금을 잃을 수 있나요? 네, 따라가는 지수가 떨어지면 ETF 가격도 함께 떨어집니다."
    assert p.runs[0].bold and p.runs[0].text == "궁금증: ETF도 원금을 잃을 수 있나요?"
    ppr = p._p.pPr
    assert ppr.find(f"{W}shd") is not None
    assert p.paragraph_format.left_indent and p.paragraph_format.left_indent > 0


def test_images_and_captions(final_doc):
    _, data = final_doc
    doc = Document(data["path"])
    assert len(doc.inline_shapes) == 2
    descrs = [s._inline.docPr.get("descr") for s in doc.inline_shapes]
    assert descrs == ["연도별 국내 ETF 순자산 추이", "비용과 추적오차의 관계"]
    assert all(abs(s.width.inches - 5.5) < 0.01 for s in doc.inline_shapes)
    paras = doc.paragraphs
    pic_idx = [i for i, p in enumerate(paras) if p._p.xpath(".//pic:pic")]
    assert len(pic_idx) == 2
    for i in pic_idx:
        assert paras[i].paragraph_format.keep_with_next is True
    assert paras[pic_idx[0] + 1].text == "연도별 국내 ETF 순자산 추이 — 자체 제작"
    assert paras[pic_idx[1] + 1].text == "비용과 추적오차의 관계 — 자체 제작"


def test_caption_appends_license(book):
    add_images(book)
    p = book / "images.md"
    p.write_text(p.read_text(encoding="utf-8").replace(
        "| 02-00-1 | images/02-00-1.png | 비용과 추적오차의 관계 | 자체 제작 | - | 완료 |",
        "| 02-00-1 | images/02-00-1.png | 비용과 추적오차의 관계 | 홍길동, Wikimedia Commons | CC BY-SA 4.0 | 완료 |"), encoding="utf-8")
    code, data = build(book, "--final")
    assert code == 0, data
    texts = [x.text for x in Document(data["path"]).paragraphs]
    assert "비용과 추적오차의 관계 — 홍길동, Wikimedia Commons, CC BY-SA 4.0" in texts


def test_refs_only_in_appendix_grouped_and_deduped(final_doc):
    _, data = final_doc
    doc = Document(data["path"])
    body = body_text_before_appendix(doc)
    assert "example.org" not in body and "refs" not in body
    paras = doc.paragraphs
    start = next(i for i, p in enumerate(paras) if p.style.name == "Heading 1" and p.text == "참고자료")
    groups, current = {}, None
    for p in paras[start + 1:]:
        if p.style.name == "Heading 2":
            current = p.text
            groups[current] = []
        elif p.text.strip():
            groups[current].append(p.text)
    assert groups == {
        "1장. ETF란 무엇인가": [
            "한국거래소 ETF 시장 개요 — https://example.org/krx-etf",
            "금융투자협회 펀드 기초 — https://example.org/kofia-fund",
            "ETF 거래 안내 — https://example.org/etf-trading",
        ],
        "2장. ETF 고르는 법": [
            "한국거래소 ETF 시장 개요 — https://example.org/krx-etf",
            "추적오차 설명 — https://example.org/tracking-error",
        ],
    }
    rels = xml_part(data["path"], "word/_rels/document.xml.rels")
    assert 'Target="https://example.org/tracking-error" TargetMode="External"' in rels
    doc_xml = xml_part(data["path"], "word/document.xml")
    assert doc_xml.count("<w:hyperlink ") == 5


# ---------- --draft ----------

def test_draft_placeholders(draft_doc):
    _, data = draft_doc
    doc = Document(data["path"])
    assert len(doc.inline_shapes) == 0
    placeholders = [p for p in doc.paragraphs if p.text.startswith("[그림 예정")]
    assert [p.text for p in placeholders] == [
        "[그림 예정: 연도별 국내 ETF 순자산 추이]",
        "[그림 예정: 비용과 추적오차가 수익률에 미치는 관계]",
    ]  # 01-03-1(건너뜀)은 자리표시도 없음
    run = placeholders[0].runs[0]
    assert str(run.font.color.rgb) == "808080"


def test_draft_uses_completed_image_when_present(book):
    make_png(book / "images" / "01-02-1.png")
    code, data = build(book, "--draft")
    assert code == 0
    doc = Document(data["path"])
    assert len(doc.inline_shapes) == 1
    assert [p.text for p in doc.paragraphs if p.text.startswith("[그림 예정")] == [
        "[그림 예정: 비용과 추적오차가 수익률에 미치는 관계]"]


def test_draft_missing_section(book):
    (book / "sections" / "01-03.md").unlink()
    code, data = build(book, "--draft")
    assert code == 0
    doc = Document(data["path"])
    texts = [p.text for p in doc.paragraphs]
    i = texts.index("ETF의 시작")
    assert texts[i + 1] == "[미작성]"


# ---------- --final 실패 ----------

def test_final_fails_on_missing_image_file(book):
    code, data = build(book, "--final")
    assert code == 1 and data["ok"] is False
    assert any("01-02-1" in e for e in data["errors"])
    assert not (book / "output" / "sample-book.docx").exists()


def test_final_fails_on_unresolved_marker(book):
    add_images(book)
    p = book / "images.md"
    p.write_text(p.read_text(encoding="utf-8").replace("| 건너뜀 |", "| 교체요청 |"), encoding="utf-8")
    code, data = build(book, "--final")
    assert code == 1 and any("01-03-1" in e for e in data["errors"])


def test_final_fails_on_marker_without_row(book):
    add_images(book)
    p = book / "sections" / "01-01.md"
    p.write_text(p.read_text(encoding="utf-8").replace(
        "### 두 상품의 장점", "<!-- IMAGE 01-01-1 | diagram | 의도: 구조 -->\n\n### 두 상품의 장점"), encoding="utf-8")
    code, data = build(book, "--final")
    assert code == 1 and any("01-01-1" in e for e in data["errors"])


def test_final_fails_on_chapter_without_images(book):
    add_images(book)
    p = book / "images.md"
    p.write_text(p.read_text(encoding="utf-8").replace(
        "| 비용과 추적오차의 관계 | 자체 제작 | - | 완료 |", "| 비용과 추적오차의 관계 | 자체 제작 | - | 삭제 |"), encoding="utf-8")
    code, data = build(book, "--final")
    assert code == 1 and any("2장" in e for e in data["errors"])
    assert not any("1장" in e for e in data["errors"])


def test_final_fails_on_missing_section(book):
    add_images(book)
    (book / "sections" / "01-01.md").unlink()
    code, data = build(book, "--final")
    assert code == 1 and any("01-01" in e for e in data["errors"])


def test_final_rejects_image_outside_book(book, tmp_path):
    add_images(book)
    make_png(tmp_path / "outside.png")
    p = book / "images.md"
    p.write_text(p.read_text(encoding="utf-8").replace("images/01-02-1.png", "../outside.png"), encoding="utf-8")
    code, data = build(book, "--final")
    assert code == 1 and any("01-02-1" in e and "밖" in e for e in data["errors"])


# ---------- --check / 사용법 ----------

def test_check():
    code, data = run_cli("build_docx.py", "--check")
    assert set(data) == {"python", "docx", "matplotlib", "PIL", "pretendard"}
    assert data["docx"] is True and data["matplotlib"] is True and data["PIL"] is True
    if data["pretendard"]:
        assert code == 0 and "Pretendard" in data["pretendard"]
    else:
        assert code == 2


def test_usage_errors(tmp_path):
    code, _ = run_cli("build_docx.py", tmp_path / "없음", "--draft")
    assert code == 2
    code, _ = run_cli("build_docx.py", tmp_path)  # 모드 없음
    assert code == 2


def test_hangul_latin_autospace_disabled(final_doc):
    # Word의 한글·영문/숫자 자동 간격이 "ETF란"을 "ETF 란"처럼 보이게 하므로 기본값에서 끈다.
    _, data = final_doc
    styles = xml_part(data["path"], "word/styles.xml")
    defaults = styles[styles.index("<w:pPrDefault"):styles.index("</w:pPrDefault>")]
    assert re.search(r'<w:autoSpaceDE w:val="0"\s*/>', defaults)
    assert re.search(r'<w:autoSpaceDN w:val="0"\s*/>', defaults)
    assert defaults.index("w:autoSpaceDN") < defaults.index("<w:spacing") if "<w:spacing" in defaults else True


# ---------- 표 구분선 (M3) ----------

def test_table_keeps_all_dash_data_row(book):
    add_images(book)
    p = book / "sections" / "01-02.md"
    p.write_text(p.read_text(encoding="utf-8").replace(
        "| 거래 장소 | 판매 회사 | 증권 계좌 |", "| 거래 장소 | 판매 회사 | 증권 계좌 |\n| - | - | - |"), encoding="utf-8")
    code, data = build(book, "--final")
    assert code == 0, data
    t = Document(data["path"]).tables[0]
    assert len(t.rows) == 4
    assert [c.text for c in t.rows[3].cells] == ["-", "-", "-"]


# ---------- --final 추가 검사 (M6) ----------

def test_final_fails_on_missing_summary(book):
    add_images(book)
    (book / "summaries" / "01-02.md").unlink()
    code, data = build(book, "--final")
    assert code == 1 and any("요약 파일이 없습니다: summaries/01-02.md" in e for e in data["errors"]), data


def test_final_fails_on_unchecked_outline_item(book):
    add_images(book)
    outline = book / "outline.md"
    text = outline.read_text(encoding="utf-8")
    outline.write_text(text.replace("- [x] 01-03", "- [ ] 01-03").replace("- [x] 02-00", "- [ ] 02-00"), encoding="utf-8")
    code, data = build(book, "--final")
    assert code == 1
    assert any("01-03" in e and "체크" in e for e in data["errors"]), data
    assert any("02-00" in e and "체크" in e for e in data["errors"]), data
    assert not any("01-01" in e and "체크" in e for e in data["errors"])


# ---------- 지원하지 않는 그림 형식 (M7) ----------

def webp_row(book):
    from PIL import Image

    Image.new("RGB", (16, 16), (1, 2, 3)).save(book / "images" / "01-02-1.webp", "WEBP")
    p = book / "images.md"
    p.write_text(p.read_text(encoding="utf-8").replace("images/01-02-1.png", "images/01-02-1.webp"), encoding="utf-8")


def test_final_rejects_unsupported_image_format(book):
    add_images(book)
    webp_row(book)
    code, data = build(book, "--final")
    assert code == 1 and any("01-02-1" in e and "형식" in e for e in data["errors"]), data


def test_draft_unsupported_image_format_is_placeholder(book):
    add_images(book)
    webp_row(book)
    code, data = build(book, "--draft")
    assert code == 0, data
    doc = Document(data["path"])
    assert "[그림 예정: 연도별 국내 ETF 순자산 추이]" in [p.text for p in doc.paragraphs]


def test_unexpected_error_is_json_exit_2(book):
    (book / "outline.md").write_bytes(b"\xff\xfe\x00\x81 broken")
    code, data = build(book, "--draft")
    assert code == 2 and data["reason"] == "internal" and data["errors"][0].startswith("예상치 못한 오류")


# ---------- Pretendard family 확인 (M8) ----------

def isolated_font_manager(monkeypatch):
    """시스템 폰트를 모르는 빈 matplotlib FontManager로 바꾼다."""
    import copy

    from matplotlib import font_manager

    fm = copy.copy(font_manager.fontManager)
    fm.ttflist, fm.afmlist = [], []
    monkeypatch.setattr(font_manager, "fontManager", fm)
    return fm


def test_find_pretendard_requires_family_resolution(tmp_path, monkeypatch):
    import shutil

    import bookfmt
    from matplotlib import font_manager

    # 가족 이름이 "Pretendard"가 아닌 폰트(DejaVu Sans)를 Pretendard 가변 폰트처럼 둔다
    fake = tmp_path / "PretendardVariable.ttf"
    shutil.copy(font_manager.findfont("DejaVu Sans"), fake)
    isolated_font_manager(monkeypatch)
    monkeypatch.setattr(bookfmt, "pretendard_files", lambda: [fake])
    assert bookfmt.find_pretendard() == []


def test_find_pretendard_prefers_resolved_static_font(monkeypatch):
    import bookfmt

    files = bookfmt.pretendard_files()
    if not any(p.stem.lower() == "pretendard-regular" for p in files):
        pytest.skip("Pretendard-Regular가 설치되어 있지 않음")
    isolated_font_manager(monkeypatch)
    found = bookfmt.find_pretendard()
    assert found and found[0].stem.lower() == "pretendard-regular"


def test_check_reports_false_when_family_unresolved(monkeypatch):
    import bookfmt
    import build_docx

    monkeypatch.setattr(bookfmt, "find_pretendard", lambda: [])
    code, result = build_docx.check_env()
    assert code == 2 and result["pretendard"] is False
