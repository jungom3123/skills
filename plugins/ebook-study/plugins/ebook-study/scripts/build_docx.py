"""책 폴더의 마크다운을 Word(.docx)로 조립한다.

사용법:
  build_docx.py <book> --draft   → output/<slug>-초안.docx (빠진 그림·절은 자리표시)
  build_docx.py <book> --final   → output/<slug>.docx (문제가 있으면 목록 출력 후 종료코드 1)
  build_docx.py --check          → 의존성·Pretendard 점검 (모두 정상이면 0, 아니면 2)

ebook-workflow의 docx_builder.py를 복사해 단순화했다(각주·번호 인용·bibliography 제거).
"""
import argparse
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

import bookfmt

FONT = "Pretendard"
RESOLVED = ("완료", "건너뜀", "삭제")
GRAY = "808080"
BOX_FILL = "F2F2F2"
# CT_PPrBase 스키마에서 autoSpaceDN 뒤에 오는 요소들
PPR_AFTER_AUTOSPACE = (
    "bidi", "adjustRightInd", "snapToGrid", "spacing", "ind", "contextualSpacing", "mirrorIndents",
    "suppressOverlap", "jc", "textDirection", "textAlignment", "textboxTightWrap", "outlineLvl",
    "divId", "cnfStyle", "rPr", "sectPr", "pPrChange",
)
# CT_Settings 스키마에서 updateFields 뒤에 오는 요소들
SETTINGS_AFTER_UPDATE_FIELDS = (
    "hdrShapeDefaults", "footnotePr", "endnotePr", "compat", "docVars", "rsids", "mathPr",
    "attachedSchema", "themeFontLang", "clrSchemeMapping", "doNotIncludeSubdocsInStats",
    "doNotAutoCompressPictures", "forceUpgrade", "captions", "readModeInkLockDown", "smartTagType",
    "schemaLibrary", "shapeDefaults", "doNotEmbedSmartTags", "decimalSymbol", "listSeparator",
)
# CT_PPrBase 스키마에서 shd 뒤에 오는 요소들
PPR_AFTER_SHD = (
    "w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap", "w:overflowPunct", "w:topLinePunct",
    "w:autoSpaceDE", "w:autoSpaceDN", "w:bidi", "w:adjustRightInd", "w:snapToGrid", "w:spacing", "w:ind",
    "w:contextualSpacing", "w:mirrorIndents", "w:suppressOverlap", "w:jc", "w:textDirection",
    "w:textAlignment", "w:textboxTightWrap", "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr",
    "w:sectPr", "w:pPrChange",
)


# ---------- 점검 ----------

def check_env():
    result = {"python": sys.version.split()[0]}
    for key, module in (("docx", "docx"), ("matplotlib", "matplotlib"), ("PIL", "PIL")):
        try:
            __import__(module)
            result[key] = True
        except ImportError:
            result[key] = False
    fonts = bookfmt.find_pretendard()
    result["pretendard"] = str(fonts[0]) if fonts else False
    ok = all(result[k] for k in ("docx", "matplotlib", "PIL", "pretendard"))
    return (0 if ok else 2), result


# ---------- 입력 해석 ----------

def resolve_image(book, rel):
    """images.md의 파일 칸 → (절대 경로, 오류). 책 폴더 밖 경로·없는 파일은 오류."""
    if not rel:
        return None, "파일 경로가 없습니다"
    path = (book / rel).resolve()
    if not path.is_relative_to(book):
        return None, f"책 폴더 밖 경로라 사용할 수 없습니다: {rel}"
    if not path.is_file():
        return None, f"이미지 파일이 없습니다: {rel}"
    from docx.image.image import Image

    try:
        Image.from_file(str(path))
    except Exception:  # python-docx가 읽지 못하는 형식(webp 등)이나 깨진 파일
        return None, f"Word에 넣을 수 없는 이미지 형식입니다(png·jpg·gif 사용): {rel}"
    return path, None


def final_problems(book, outline, images):
    """--final을 막는 문제 목록."""
    errors = []
    for ch in outline["chapters"]:
        done_images = 0
        for item in ch["items"]:
            if not item["checked"]:
                errors.append(f"outline.md에서 체크되지 않은 절입니다(초안 미완료): {item['id']}")
            summary = bookfmt.summary_path(book, item["id"])
            if not summary.is_file() or not bookfmt.read_text(summary).strip():
                errors.append(f"요약 파일이 없습니다: summaries/{item['id']}.md")
            text = bookfmt.read_section(book, item["id"])
            if not text or not text.strip():
                errors.append(f"절 파일이 없습니다: sections/{item['id']}.md")
                continue
            markers, marker_errors = bookfmt.find_markers(text)
            errors.extend(f"{item['id']}: {e}" for e in marker_errors)
            for m in markers:
                row = images.get(m["id"])
                status = (row["status"] if row else "") or "없음"
                if status not in RESOLVED:
                    errors.append(f"미해결 이미지 마커 {m['id']} (상태: {status})")
                elif status == "완료":
                    _, problem = resolve_image(book, row["file"])
                    if problem:
                        errors.append(f"이미지 {m['id']}: {problem}")
                    else:
                        done_images += 1
        if done_images == 0:
            errors.append(f"{ch['chapter']}장에 완료된 이미지가 없습니다")
    return errors


def section_blocks(text):
    """절 본문 → 블록 목록. 허용 문법 외의 줄은 일반 문단으로 처리한다."""
    blocks, para = [], []

    def flush():
        if para:
            blocks.append(("para", " ".join(para)))
            para.clear()

    lines = bookfmt.strip_refs(text).splitlines()
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        i += 1
        if not s:
            flush()
        elif bookfmt.is_marker_line(s):
            flush()
            try:
                blocks.append(("marker", bookfmt.parse_marker(s)))
            except ValueError:
                pass
        elif s.startswith("<!--") and s.endswith("-->"):
            flush()
        elif re.match(r"^#{3,4} ", s):
            flush()
            level = len(s) - len(s.lstrip("#"))
            blocks.append(("heading", level, s[level:].strip()))
        elif s.startswith("|"):
            flush()
            rows = [s]
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(lines[i].strip())
                i += 1
            blocks.append(("table", parse_table(rows)))
        elif s.startswith(">"):
            flush()
            inner = s[1:].strip()
            if inner:
                blocks.append(("box", inner))
        elif re.match(r"^- ", s):
            flush()
            blocks.append(("bullet", s[2:].strip()))
        elif re.match(r"^\d+\. ", s):
            flush()
            blocks.append(("number", s.split(". ", 1)[1].strip()))
        else:
            para.append(s)
    flush()
    return blocks


def parse_table(lines):
    rows = []
    for index, line in enumerate(lines):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        # 구분선은 머리글 바로 다음 줄만. 그 밖의 '-'만 있는 행은 데이터로 둔다.
        if index == 1 and all(re.fullmatch(r":?-+:?", c) for c in cells if c) and any(cells):
            continue
        rows.append(cells)
    width = len(rows[0]) if rows else 0
    return [(r + [""] * width)[:width] for r in rows]


def chapter_refs(book, chapter):
    """장 안 모든 절의 refs를 URL 기준으로 중복 제거해 순서대로 돌려준다."""
    seen, out = set(), []
    for item in chapter["items"]:
        text = bookfmt.read_section(book, item["id"])
        if not text:
            continue
        for title, url in bookfmt.parse_refs(text)[0]:
            if url not in seen:
                seen.add(url)
                out.append((title, url))
    return out


def caption_text(row):
    text = row["caption"]
    source = row["source"]
    if source:
        text += " — " + source
        if row["license"] and row["license"] not in source:
            text += ", " + row["license"]
    elif row["license"]:
        text += " — " + row["license"]
    return text


# ---------- docx 생성 ----------

class Builder:
    def __init__(self, book, final):
        from docx import Document
        from docx.enum.style import WD_STYLE_TYPE
        from docx.shared import Pt

        self.book, self.final = book, final
        self.doc = doc = Document()
        doc.styles["Normal"].font.size = Pt(11)
        for level in range(1, 4):
            name = f"TOC {level}"
            if name not in doc.styles:
                doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH).base_style = doc.styles["Normal"]
        self._apply_font()
        self._disable_autospace()
        self._update_fields_on_open()

    def _disable_autospace(self):
        # 한글과 영문·숫자 사이 자동 간격을 끈다("ETF란"이 "ETF 란"처럼 보이지 않게).
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn

        defaults = self.doc.styles.element.find(qn("w:docDefaults"))
        ppr_default = defaults.find(qn("w:pPrDefault"))
        if ppr_default is None:
            ppr_default = OxmlElement("w:pPrDefault")
            defaults.append(ppr_default)
        ppr = ppr_default.find(qn("w:pPr"))
        if ppr is None:
            ppr = OxmlElement("w:pPr")
            ppr_default.append(ppr)
        successors = {qn("w:" + name) for name in PPR_AFTER_AUTOSPACE}
        anchor = next((child for child in ppr if child.tag in successors), None)
        for name in ("autoSpaceDE", "autoSpaceDN"):
            node = OxmlElement("w:" + name)
            node.set(qn("w:val"), "0")
            if anchor is None:
                ppr.append(node)
            else:
                anchor.addprevious(node)

    def _apply_font(self):
        from docx.oxml.ns import qn

        for style in self.doc.styles:
            style.element.get_or_add_rPr().get_or_add_rFonts()
        for element in self.doc.styles.element.xpath(".//w:rFonts"):
            for attribute in list(element.attrib):
                if "theme" in attribute.lower():
                    del element.attrib[attribute]
            for script in ("ascii", "hAnsi", "eastAsia", "cs"):
                element.set(qn("w:" + script), FONT)

    def _update_fields_on_open(self):
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn

        settings = self.doc.settings.element
        node = OxmlElement("w:updateFields")
        node.set(qn("w:val"), "true")
        successors = {qn("w:" + name) for name in SETTINGS_AFTER_UPDATE_FIELDS}
        for child in settings:
            if child.tag in successors:
                child.addprevious(node)
                break
        else:
            settings.append(node)

    # --- 문단 도우미 ---
    def runs(self, paragraph, text):
        for index, part in enumerate(re.split(r"\*\*(.+?)\*\*", text)):
            if part:
                run = paragraph.add_run(part)
                if index % 2:
                    run.bold = True
        return paragraph

    def gray(self, text):
        from docx.shared import RGBColor

        run = self.doc.add_paragraph().add_run(text)
        run.font.color.rgb = RGBColor.from_string(GRAY)
        run.italic = True

    def box(self, text):
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        from docx.shared import Inches

        paragraph = self.runs(self.doc.add_paragraph(), text)
        paragraph.paragraph_format.left_indent = Inches(0.3)
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), BOX_FILL)
        paragraph._p.get_or_add_pPr().insert_element_before(shd, *PPR_AFTER_SHD)

    def hyperlink(self, paragraph, text, url):
        from docx.opc.constants import RELATIONSHIP_TYPE as RT
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn

        if urlparse(url).scheme not in ("http", "https"):
            paragraph.add_run(text)
            return
        rid = self.doc.part.relate_to(url, RT.HYPERLINK, is_external=True)
        link = OxmlElement("w:hyperlink")
        link.set(qn("r:id"), rid)
        run = OxmlElement("w:r")
        rpr = OxmlElement("w:rPr")
        color = OxmlElement("w:color")
        color.set(qn("w:val"), "0563C1")
        underline = OxmlElement("w:u")
        underline.set(qn("w:val"), "single")
        rpr.append(color)
        rpr.append(underline)
        node = OxmlElement("w:t")
        node.set(qn("xml:space"), "preserve")
        node.text = text
        run.append(rpr)
        run.append(node)
        link.append(run)
        paragraph._p.append(link)

    def table(self, rows):
        from docx.oxml import OxmlElement

        if not rows or not rows[0]:
            return
        table = self.doc.add_table(rows=0, cols=len(rows[0]))
        table.style = "Table Grid"
        for row in rows:
            cells = table.add_row().cells
            for index, value in enumerate(row):
                self.runs(cells[index].paragraphs[0], value)
        table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
        # 머리글 행이 페이지 끝에 홀로 남지 않게 다음 행과 붙인다.
        for cell in table.rows[0].cells:
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.keep_with_next = True

    def image(self, marker, images):
        from docx.shared import Inches

        row = images.get(marker["id"])
        status = row["status"] if row else ""
        if status in ("건너뜀", "삭제"):
            return
        path = resolve_image(self.book, row["file"])[0] if status == "완료" else None
        if path is None:
            self.gray(f"[그림 예정: {marker['intent']}]")
            return
        caption = caption_text(row)
        shape = self.doc.add_picture(str(path), width=Inches(5.5))
        shape._inline.docPr.set("descr", row["caption"])
        self.doc.paragraphs[-1].paragraph_format.keep_with_next = True
        self.doc.add_paragraph(caption, style="Caption")

    # --- 조립 ---
    def build(self, title, outline, images):
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn

        doc = self.doc
        doc.core_properties.title = title or ""
        doc.add_paragraph(title or "", style="Title")
        toc_heading = doc.add_paragraph("목차", style="TOC Heading")
        toc_heading.paragraph_format.page_break_before = True
        field = OxmlElement("w:fldSimple")
        field.set(qn("w:instr"), 'TOC \\o "1-3" \\h \\z \\u')
        doc.add_paragraph()._p.append(field)

        for ch in outline["chapters"]:
            heading = doc.add_heading(f"{ch['chapter']}장. {ch['title']}", level=1)
            heading.paragraph_format.page_break_before = True
            if ch["lead"]:
                self.box(f"이 장을 읽고 나면: {ch['lead']}")
            for item in ch["items"]:
                if not bookfmt.is_whole_chapter(item["id"]):
                    doc.add_heading(item["title"], level=2)
                text = bookfmt.read_section(self.book, item["id"])
                if not text or not text.strip():
                    self.gray("[미작성]")
                    continue
                self.section(text, images)

        groups = [(ch, chapter_refs(self.book, ch)) for ch in outline["chapters"]]
        groups = [(ch, refs) for ch, refs in groups if refs]
        if groups:
            heading = doc.add_heading("참고자료", level=1)
            heading.paragraph_format.page_break_before = True
            for ch, refs in groups:
                doc.add_heading(f"{ch['chapter']}장. {ch['title']}", level=2)
                for ref_title, url in refs:
                    paragraph = doc.add_paragraph()
                    paragraph.add_run(f"{ref_title} — ")
                    self.hyperlink(paragraph, url, url)

    def section(self, text, images):
        doc = self.doc
        for block in section_blocks(text):
            kind = block[0]
            if kind == "para":
                self.runs(doc.add_paragraph(), block[1])
            elif kind == "heading":
                doc.add_heading(block[2], level=block[1])
            elif kind == "bullet":
                self.runs(doc.add_paragraph(style="List Bullet"), block[1])
            elif kind == "number":
                self.runs(doc.add_paragraph(style="List Number"), block[1])
            elif kind == "box":
                self.box(block[1])
            elif kind == "table":
                self.table(block[1])
            elif kind == "marker":
                self.image(block[1], images)


def build(book, final):
    """책 폴더 → (종료코드, 결과 JSON)."""
    outline = bookfmt.load_outline(book)
    meta = bookfmt.load_book(book)
    images = bookfmt.load_images(book)
    if final:
        problems = final_problems(book, outline, images)
        if problems:
            return 1, {"ok": False, "errors": problems}
    builder = Builder(book, final)
    builder.build(meta["title"] or outline["title"], outline, images)
    slug = book.name
    dest = book / "output" / (f"{slug}.docx" if final else f"{slug}-초안.docx")
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        builder.doc.save(dest)
    except PermissionError:
        raise bookfmt.UsageError(f"파일을 쓸 수 없습니다(Word에서 열려 있는지 확인): {dest}")
    return 0, {"ok": True, "path": str(dest)}


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise bookfmt.UsageError(message)


def main(argv=None):
    bookfmt.setup_stdout()
    parser = _Parser(prog="build_docx.py")
    parser.add_argument("book", nargs="?")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--draft", action="store_true")
    mode.add_argument("--final", action="store_true")
    mode.add_argument("--check", action="store_true")
    try:
        args = parser.parse_args(argv)
        if args.check:
            code, data = check_env()
        else:
            if not args.book:
                raise bookfmt.UsageError("책 폴더 경로가 필요합니다")
            code, data = build(bookfmt.book_dir(args.book), args.final)
    except bookfmt.UsageError as e:
        bookfmt.emit({"ok": False, "errors": [str(e)]})
        return 2
    except Exception as e:
        return bookfmt.internal_error(e)
    bookfmt.emit(data)
    return code


if __name__ == "__main__":
    sys.exit(main())
