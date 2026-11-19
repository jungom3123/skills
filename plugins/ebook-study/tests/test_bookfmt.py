import pytest

import bookfmt
from conftest import run_cli, write

OUTLINE = """# 테스트 책
## 1장. 첫 장
> 이 장을 읽고 나면: 첫 장을 안다.
- [x] 01-01 첫 절 — 목표: 첫 목표
- [ ] 01-02 둘째 절
## 2장. 짧은 장
- [ ] 02-00 장 전체 — 목표: 한 번에 쓴다
"""


# ---------- 파서 ----------

def test_parse_outline_chapters_and_items():
    o = bookfmt.parse_outline(OUTLINE)
    assert o["title"] == "테스트 책"
    assert [c["chapter"] for c in o["chapters"]] == [1, 2]
    ch1 = o["chapters"][0]
    assert ch1["title"] == "첫 장"
    assert ch1["lead"] == "첫 장을 안다."
    assert [i["id"] for i in ch1["items"]] == ["01-01", "01-02"]
    first, second = ch1["items"]
    assert first == {"id": "01-01", "chapter": 1, "title": "첫 절", "goal": "첫 목표", "checked": True}
    assert second["title"] == "둘째 절" and second["goal"] is None and second["checked"] is False


def test_parse_outline_whole_chapter_item():
    o = bookfmt.parse_outline(OUTLINE)
    item = o["chapters"][1]["items"][0]
    assert item["id"] == "02-00" and item["title"] == "장 전체"
    assert bookfmt.is_whole_chapter("02-00") and not bookfmt.is_whole_chapter("01-01")


def test_parse_book_fields_progress_target(book):
    b = bookfmt.parse_book((book / "book.md").read_text(encoding="utf-8"))
    assert b["title"] == "처음 만나는 ETF"
    assert b["fields"]["독자"] == "투자가 처음인 직장인"
    assert b["target"] == 250
    assert list(b["progress"]) == ["목차 승인", "초안", "질문 반영", "사실 확인", "이미지", "Word"]
    assert b["progress"]["목차 승인"] is True and b["progress"]["초안"] is False


def test_parse_book_without_target():
    b = bookfmt.parse_book("# 책\n- 주제: x\n")
    assert b["target"] is None


def test_parse_marker_ok():
    m = bookfmt.parse_marker("<!-- IMAGE 01-02-1 | chart | 의도: 순자산 추이 | 데이터: 2002~2024, 한국거래소 -->")
    assert m == {"id": "01-02-1", "type": "chart", "intent": "순자산 추이", "data": "2002~2024, 한국거래소"}


def test_parse_marker_without_data():
    m = bookfmt.parse_marker("<!-- IMAGE 01-03-1 | photo | 의도: 거래소 모습 -->")
    assert m["data"] is None and m["type"] == "photo"


@pytest.mark.parametrize(
    "line",
    [
        "<!-- IMAGE 01-02-1 | chart | 의도: 데이터 없음 -->",  # chart는 데이터 필수
        "<!-- IMAGE 01-02-1 | painting | 의도: 잘못된 유형 -->",
        "<!-- IMAGE 1-2-1 | diagram | 의도: 잘못된 ID -->",
        "<!-- IMAGE 01-02-1 | diagram -->",  # 의도 없음
        "<!-- IMAGE 01-02-1 | timeline | 의도: 연표 -->",  # timeline도 데이터 필수
    ],
)
def test_parse_marker_errors(line):
    with pytest.raises(ValueError):
        bookfmt.parse_marker(line)


def test_find_markers_reports_malformed_line():
    text = "본문\n<!-- IMAGE 01-01-1 | diagram | 의도: 구조 -->\n<!-- IMAGE 깨진 마커\n"
    markers, errors = bookfmt.find_markers(text)
    assert [m["id"] for m in markers] == ["01-01-1"]
    assert len(errors) == 1


def test_parse_refs_ok_and_errors():
    text = "본문\n\n<!-- refs\n- 제목 하나 | https://a.example/x\n- 제목 둘 | http://b.example\n-->\n"
    refs, errors = bookfmt.parse_refs(text)
    assert refs == [("제목 하나", "https://a.example/x"), ("제목 둘", "http://b.example")]
    assert errors == []
    _, errors = bookfmt.parse_refs("<!-- refs\n- 제목 | ftp://x\n-->\n")
    assert errors
    _, errors = bookfmt.parse_refs("<!-- refs\n- 제목만 있음\n-->\n")
    assert errors
    _, errors = bookfmt.parse_refs("<!-- refs\n- 제목 | https://x\n")  # 닫히지 않음
    assert errors
    _, errors = bookfmt.parse_refs("<!-- refs\n- 제목 | https://x\n-->\n뒤에 본문\n")  # 파일 끝이 아님
    assert errors


def test_parse_images_md(book):
    rows = bookfmt.parse_images_md((book / "images.md").read_text(encoding="utf-8"))
    assert set(rows) == {"01-02-1", "01-03-1", "02-00-1"}
    r = rows["01-02-1"]
    assert r["file"] == "images/01-02-1.png" and r["caption"] == "연도별 국내 ETF 순자산 추이"
    assert r["source"] == "자체 제작" and r["license"] == "" and r["status"] == "완료"
    assert rows["01-03-1"]["file"] == "" and rows["01-03-1"]["status"] == "건너뜀"


def test_parse_summary():
    s = bookfmt.parse_summary("요약: 두 줄 요약.\n설명한 개념: 괴리율, 추적오차\n")
    assert s == {"요약": "두 줄 요약.", "설명한 개념": "괴리율, 추적오차"}


def test_count_chars_ignores_markers_refs_and_syntax():
    text = (
        "### 제목\n\n- **굵게** 항목\n\n| a | b |\n|---|---|\n| c | d |\n\n> 박스\n\n"
        "<!-- IMAGE 01-01-1 | diagram | 의도: 그림 -->\n\n<!-- refs\n- 긴 참고자료 제목 | https://x.example\n-->\n"
    )
    # "제목"(2) + "굵게 항목"(5) + "a  b"(4) + "c  d"(4) + "박스"(2)
    assert bookfmt.count_chars(text) == 2 + 5 + 4 + 4 + 2


# ---------- CLI ----------

def test_cli_next(book):
    code, data = run_cli("bookfmt.py", "next", book)
    assert code == 0
    assert data == {
        "section": "01-03",
        "chapter": 1,
        "chapter_title": "ETF란 무엇인가",
        "title": "ETF의 시작",
        "goal": "ETF가 처음 등장한 배경",
        "prev": "01-02",
        "is_last_in_chapter": True,
        "image_markers_in_chapter": 1,  # 01-02-1 (현재 절 01-03 자신은 제외)
        "done": 2,
        "total": 4,
    }


def test_cli_next_first_section_and_whole_chapter(book):
    outline = book / "outline.md"
    text = outline.read_text(encoding="utf-8")
    outline.write_text(text.replace("- [x]", "- [ ]"), encoding="utf-8")
    code, data = run_cli("bookfmt.py", "next", book)
    assert code == 0 and data["section"] == "01-01" and data["prev"] is None and data["done"] == 0
    assert data["is_last_in_chapter"] is False
    # 1장 전부 체크 → 다음은 02-00 (장 전체 항목)
    outline.write_text(text.replace("- [ ] 01-03", "- [x] 01-03"), encoding="utf-8")
    code, data = run_cli("bookfmt.py", "next", book)
    assert data["section"] == "02-00" and data["prev"] == "01-03" and data["is_last_in_chapter"] is True
    assert data["chapter"] == 2 and data["image_markers_in_chapter"] == 0


def test_cli_next_all_done(book):
    outline = book / "outline.md"
    outline.write_text(outline.read_text(encoding="utf-8").replace("- [ ]", "- [x]"), encoding="utf-8")
    code, data = run_cli("bookfmt.py", "next", book)
    assert code == 0 and data == {"section": None, "done": 4, "total": 4}


def test_cli_check_section_ok(book):
    code, data = run_cli("bookfmt.py", "check-section", book, "01-02")
    assert code == 0, data
    assert data["ok"] is True and data["target"] == 250
    assert 125 <= data["chars"] <= 375


def test_cli_check_all_fixture_sections_pass(book):
    for sid in ["01-01", "01-02", "01-03", "02-00"]:
        code, data = run_cli("bookfmt.py", "check-section", book, sid)
        assert code == 0, (sid, data)


def test_cli_check_section_empty_file(book):
    write(book / "sections" / "01-01.md", "  \n")
    code, data = run_cli("bookfmt.py", "check-section", book, "01-01")
    assert code == 1 and data["ok"] is False and data["errors"]


def test_cli_check_section_missing_file(book):
    (book / "sections" / "01-01.md").unlink()
    code, data = run_cli("bookfmt.py", "check-section", book, "01-01")
    assert code == 1 and data["errors"]


def test_cli_check_section_missing_summary(book):
    (book / "summaries" / "01-01.md").unlink()
    code, data = run_cli("bookfmt.py", "check-section", book, "01-01")
    assert code == 1 and any("요약" in e for e in data["errors"])


def test_cli_check_section_summary_missing_line(book):
    write(book / "summaries" / "01-01.md", "요약: 한 줄만 있음\n")
    code, data = run_cli("bookfmt.py", "check-section", book, "01-01")
    assert code == 1 and any("설명한 개념" in e for e in data["errors"])


@pytest.mark.parametrize("chars", [100, 500])
def test_cli_check_section_length_out_of_range(book, chars):
    write(book / "sections" / "01-01.md", "가" * chars + "\n")
    code, data = run_cli("bookfmt.py", "check-section", book, "01-01")
    assert code == 1 and data["chars"] == chars and any("분량" in e for e in data["errors"])


def test_cli_check_section_length_skipped_without_target(book):
    bm = book / "book.md"
    bm.write_text(bm.read_text(encoding="utf-8").replace("- 절당 목표 글자 수: 250\n", ""), encoding="utf-8")
    write(book / "sections" / "01-01.md", "가" * 10 + "\n")
    code, data = run_cli("bookfmt.py", "check-section", book, "01-01")
    assert code == 0 and data["target"] is None


def test_cli_check_section_rejects_h1_h2(book):
    p = book / "sections" / "01-01.md"
    p.write_text("## 제목 줄\n" + p.read_text(encoding="utf-8"), encoding="utf-8")
    code, data = run_cli("bookfmt.py", "check-section", book, "01-01")
    assert code == 1 and any("제목" in e for e in data["errors"])


def test_cli_check_section_marker_prefix_mismatch(book):
    p = book / "sections" / "01-01.md"
    p.write_text(p.read_text(encoding="utf-8").replace(
        "### 두 상품의 장점", "### 두 상품의 장점\n\n<!-- IMAGE 01-02-9 | diagram | 의도: 구조 -->"), encoding="utf-8")
    code, data = run_cli("bookfmt.py", "check-section", book, "01-01")
    assert code == 1 and any("01-02-9" in e for e in data["errors"])


def test_cli_check_section_bad_refs(book):
    p = book / "sections" / "01-01.md"
    p.write_text(p.read_text(encoding="utf-8").replace("https://example.org/kofia-fund", "주소 없음"), encoding="utf-8")
    code, data = run_cli("bookfmt.py", "check-section", book, "01-01")
    assert code == 1 and any("refs" in e for e in data["errors"])


def test_cli_check_section_last_in_chapter_needs_marker(book):
    p = book / "sections" / "02-00.md"
    text = p.read_text(encoding="utf-8")
    p.write_text(text.replace("<!-- IMAGE 02-00-1 | diagram | 의도: 비용과 추적오차가 수익률에 미치는 관계 -->", ""), encoding="utf-8")
    code, data = run_cli("bookfmt.py", "check-section", book, "02-00")
    assert code == 1 and any("이미지 마커" in e for e in data["errors"])


def test_cli_check_section_unknown_id(book):
    code, data = run_cli("bookfmt.py", "check-section", book, "09-09")
    assert code == 1 and data["errors"]


def test_cli_mark_is_idempotent(book):
    code, data = run_cli("bookfmt.py", "mark", book, "01-03")
    assert code == 0 and data == {"ok": True}
    code, _ = run_cli("bookfmt.py", "mark", book, "01-03")
    assert code == 0
    text = (book / "outline.md").read_text(encoding="utf-8")
    assert "- [x] 01-03 ETF의 시작 — 목표: ETF가 처음 등장한 배경" in text
    assert "- [ ] 02-00" in text
    _, nxt = run_cli("bookfmt.py", "next", book)
    assert nxt["section"] == "02-00"


def test_cli_mark_unknown_id(book):
    code, data = run_cli("bookfmt.py", "mark", book, "05-01")
    assert code == 1 and data["errors"]


def test_cli_status(book):
    code, data = run_cli("bookfmt.py", "status", book)
    assert code == 0
    assert data["title"] == "처음 만나는 ETF"
    assert data["progress"] == {"목차 승인": True, "초안": False, "질문 반영": False,
                                "사실 확인": False, "이미지": False, "Word": False}
    assert data["sections"] == {"done": 2, "total": 4}
    assert data["chapters"] == [
        {"chapter": 1, "title": "ETF란 무엇인가", "sections": ["01-01", "01-02", "01-03"], "image_markers": 2},
        {"chapter": 2, "title": "ETF 고르는 법", "sections": ["02-00"], "image_markers": 1},
    ]


def test_cli_markers(book):
    code, data = run_cli("bookfmt.py", "markers", book)
    assert code == 0
    assert [m["id"] for m in data] == ["01-02-1", "01-03-1", "02-00-1"]
    m = data[0]
    assert m == {"id": "01-02-1", "type": "chart", "intent": "연도별 국내 ETF 순자산 추이",
                 "data": "2002~2024 연말 순자산(예시 값), 한국거래소", "section": "01-02",
                 "chapter": 1, "status": "완료"}
    assert data[1]["status"] == "건너뜀"


def test_cli_markers_chapter_filter_and_missing_row(book):
    rows = (book / "images.md").read_text(encoding="utf-8").splitlines()
    (book / "images.md").write_text("\n".join(r for r in rows if "02-00-1" not in r) + "\n", encoding="utf-8")
    code, data = run_cli("bookfmt.py", "markers", book, "--chapter", "2")
    assert code == 0 and [m["id"] for m in data] == ["02-00-1"] and data[0]["status"] == "없음"


def test_cli_usage_errors(tmp_path):
    code, _ = run_cli("bookfmt.py", "next", tmp_path / "없는-폴더")
    assert code == 2
    code, _ = run_cli("bookfmt.py", "bogus", tmp_path)
    assert code == 2


def test_parse_images_md_accepts_annotated_status_header():
    text = (
        "| ID | 파일 | 캡션 | 출처 | 라이선스 | 상태(완료/교체요청/삭제/건너뜀) |\n"
        "|---|---|---|---|---|---|\n"
        "| 01-02-1 | images/01-02-1.png | 순자산 추이 | 자체 제작 | - | 완료 |\n"
    )
    rows = bookfmt.parse_images_md(text)
    assert rows["01-02-1"]["status"] == "완료"
    assert rows["01-02-1"]["license"] == ""


# ---------- 본문 내 출처·주석 금지 (I1) ----------

def append_to_body(book, sid, line):
    """refs 블록 앞(본문 끝)에 줄을 넣는다."""
    p = book / "sections" / f"{sid}.md"
    text = p.read_text(encoding="utf-8")
    if "<!-- refs" in text:
        text = text.replace("<!-- refs", line + "\n\n<!-- refs", 1)
    else:
        text = text.rstrip("\n") + "\n\n" + line + "\n"
    p.write_text(text, encoding="utf-8")


@pytest.mark.parametrize("line", [
    "<!-- 메모: 나중에 고칠 것 -->",
    "<!-- refs -->",
    "<!--refs",
    "<!--",
])
def test_cli_check_section_rejects_other_html_comments(book, line):
    append_to_body(book, "01-01", line)
    code, data = run_cli("bookfmt.py", "check-section", book, "01-01")
    assert code == 1 and any("주석" in e for e in data["errors"]), data


@pytest.mark.parametrize("line", [
    "자세한 내용은 https://example.org/x 를 보세요.",
    "자세한 내용은 http://example.org/x 를 보세요.",
    "순자산은 170조 원입니다(출처: 한국거래소).",
    "순자산은 170조 원입니다 (출처 한국거래소).",
    "순자산은 170조 원입니다[1].",
    "[한국거래소](https://example.org) 자료입니다.",
    "[한국거래소](자료) 표기.",
])
def test_cli_check_section_rejects_in_text_citations(book, line):
    append_to_body(book, "01-01", line)
    code, data = run_cli("bookfmt.py", "check-section", book, "01-01")
    assert code == 1 and any("출처" in e for e in data["errors"]), data


def test_cli_check_section_urls_in_refs_are_fine(book):
    # 픽스처 절에는 refs 블록에 URL이 있지만 통과해야 한다
    code, data = run_cli("bookfmt.py", "check-section", book, "01-02")
    assert code == 0, data


# ---------- revise 분량 (I2) ----------

def test_cli_check_section_revise_skips_upper_bound(book):
    write(book / "sections" / "01-01.md", "가" * 500 + "\n")
    code, data = run_cli("bookfmt.py", "check-section", book, "01-01", "--revise")
    assert code == 0, data
    assert data["chars"] == 500


def test_cli_check_section_revise_keeps_lower_bound(book):
    write(book / "sections" / "01-01.md", "가" * 100 + "\n")
    code, data = run_cli("bookfmt.py", "check-section", book, "01-01", "--revise")
    assert code == 1 and any("분량" in e for e in data["errors"])


# ---------- book.md 목표 글자 수 (M4) ----------

@pytest.mark.parametrize("value,target", [
    ("2500자 (±50%)", 2500), ("2500", 2500), ("약 2,500자", 2500), ("1200자(보통 60000자 ÷ 50)", 1200),
])
def test_parse_book_target_first_number(value, target):
    b = bookfmt.parse_book(f"# 책\n- 절당 목표 글자 수: {value}\n")
    assert b["target"] == target


# ---------- outline 검증 (M5) ----------

def test_cli_status_fixture_outline_has_no_errors(book):
    code, data = run_cli("bookfmt.py", "status", book)
    assert code == 0 and data["outline_errors"] == []


@pytest.mark.parametrize("bad,needle", [
    ("- [X] 01-03 대문자 체크 — 목표: 형식 오류", "01-03"),
    ("- [ ] 01-03 목표 없는 절", "목표"),
    ("- [ ] 1-3 짧은 ID — 목표: 형식 오류", "1-3"),
    ("-[ ] 01-03 띄어쓰기 없음 — 목표: 형식 오류", "01-03"),
])
def test_cli_status_reports_unparsed_item_lines(book, bad, needle):
    p = book / "outline.md"
    p.write_text(p.read_text(encoding="utf-8").replace(
        "- [ ] 01-03 ETF의 시작 — 목표: ETF가 처음 등장한 배경", bad), encoding="utf-8")
    code, data = run_cli("bookfmt.py", "status", book)
    assert code == 0
    assert any(needle in e for e in data["outline_errors"]), data["outline_errors"]


def test_cli_status_reports_chapter_mismatch_duplicates_and_empty_chapter(book):
    write(book / "outline.md", (
        "# 처음 만나는 ETF\n"
        "## 1장. 첫 장\n"
        "- [ ] 01-01 첫 절 — 목표: a\n"
        "- [ ] 02-02 장 번호가 다름 — 목표: b\n"
        "- [ ] 01-01 중복 — 목표: c\n"
        "## 2장. 빈 장\n"
        "## 3장. 셋째 장\n"
        "- [ ] 03-01 셋째 — 목표: d\n"
    ))
    code, data = run_cli("bookfmt.py", "status", book)
    errors = data["outline_errors"]
    assert code == 0
    assert any("02-02" in e and "1장" in e for e in errors), errors
    assert any("01-01" in e and "중복" in e for e in errors), errors
    assert any("2장" in e and "항목" in e for e in errors), errors
    assert not any("03-01" in e for e in errors), errors


def test_cli_status_reports_item_before_first_chapter(book):
    p = book / "outline.md"
    text = p.read_text(encoding="utf-8")
    p.write_text(text.replace("## 1장.", "- [ ] 00-01 장보다 앞 — 목표: x\n## 1장.", 1), encoding="utf-8")
    code, data = run_cli("bookfmt.py", "status", book)
    assert any("00-01" in e for e in data["outline_errors"]), data["outline_errors"]


def test_crlf_outline_status_and_mark(book):
    p = book / "outline.md"
    text = p.read_text(encoding="utf-8").replace("\n", "\r\n")
    p.write_bytes(text.encode("utf-8"))
    code, data = run_cli("bookfmt.py", "status", book)
    assert code == 0 and data["outline_errors"] == [] and data["sections"] == {"done": 2, "total": 4}
    code, _ = run_cli("bookfmt.py", "mark", book, "01-03")
    assert code == 0
    raw = p.read_bytes().decode("utf-8")
    assert "- [x] 01-03 ETF의 시작 — 목표: ETF가 처음 등장한 배경\r\n" in raw
    assert "\n" not in raw.replace("\r\n", "")
    _, nxt = run_cli("bookfmt.py", "next", book)
    assert nxt["section"] == "02-00"


# ---------- 예상치 못한 오류 (M7) ----------

def test_cli_unexpected_error_is_json_exit_2(book):
    (book / "outline.md").write_bytes(b"\xff\xfe\x00\x81 broken")
    code, data = run_cli("bookfmt.py", "next", book)
    assert code == 2
    assert data["ok"] is False and data["reason"] == "internal"
    assert data["errors"][0].startswith("예상치 못한 오류")
