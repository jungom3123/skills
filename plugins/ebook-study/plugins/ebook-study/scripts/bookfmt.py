"""ebook-study 책 폴더 공용 파서와 CLI.

사용법 (모든 명령은 책 폴더 경로를 첫 인자로 받는다):
  bookfmt.py next <book>
  bookfmt.py check-section <book> <NN-SS> [--revise]
  bookfmt.py mark <book> <NN-SS>
  bookfmt.py status <book>
  bookfmt.py markers <book> [--chapter N]

출력은 UTF-8 JSON. 종료코드 0 = 정상, 1 = 검증 실패({"ok": false, "errors": [...]}),
2 = 사용법/환경 오류 또는 예상치 못한 오류({"reason": "internal"}).
"""
import argparse
import json
import os
import re
import sys
import traceback
from pathlib import Path

PROGRESS_ITEMS = ["목차 승인", "초안", "질문 반영", "사실 확인", "이미지", "Word"]
MARKER_TYPES = ("chart", "diagram", "flow", "comparison", "timeline", "photo")
DATA_REQUIRED = ("chart", "timeline")
IMAGE_STATUSES = ("완료", "교체요청", "삭제", "건너뜀")

CHAPTER_RE = re.compile(r"^## (\d+)장\. (.+)$")
ITEM_RE = re.compile(r"^- \[( |x)\] (\d{2}-\d{2}) (.+?)(?: — 목표: (.+))?$")
LEAD_RE = re.compile(r"^> 이 장을 읽고 나면:\s*(.+)$")
SECTION_ID_RE = re.compile(r"^\d{2}-\d{2}$")
MARKER_ID_RE = re.compile(r"^(\d{2}-\d{2})-(\d+)$")
MARKER_LINE_RE = re.compile(r"^<!--\s*IMAGE\s+(.*?)\s*-->$")
REF_LINE_RE = re.compile(r"^- (.+?) \| (https?://\S+)$")
HEADING_RE = re.compile(r"^(#+)\s")
ITEM_LIKE_RE = re.compile(r"^\s*[-*+]\s*\[|^\s*[-*+]\s+\d{1,2}-\d{1,2}\b")
# 본문 내 출처 표기(URL, "(출처", 번호 인용 [1], 마크다운 링크)
CITATION_RES = (
    (re.compile(r"https?://"), "URL"),
    (re.compile(r"\(\s*출처"), "(출처"),
    (re.compile(r"\[\d+(?:\s*[,\-–]\s*\d+)*\]"), "번호 인용"),
    (re.compile(r"\]\("), "링크"),
)


class UsageError(Exception):
    """종료코드 2로 끝나는 사용법/환경 오류."""


# ---------- 출력 ----------

def setup_stdout():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def emit(data):
    print(json.dumps(data, ensure_ascii=False))


def internal_error(error):
    """예상치 못한 예외 → traceback은 stderr, JSON 한 줄은 stdout. 종료코드 2."""
    traceback.print_exc(file=sys.stderr)
    emit({"ok": False, "errors": [f"예상치 못한 오류: {type(error).__name__}: {error}"], "reason": "internal"})
    return 2


# ---------- 파일 ----------

def read_text(path):
    return Path(path).read_text(encoding="utf-8-sig")


def book_dir(path):
    p = Path(path).resolve()
    if not p.is_dir():
        raise UsageError(f"책 폴더가 없습니다: {path}")
    return p


def load_outline(book):
    path = Path(book) / "outline.md"
    if not path.is_file():
        raise UsageError(f"outline.md가 없습니다: {path}")
    return parse_outline(read_text(path))


def load_book(book):
    path = Path(book) / "book.md"
    if not path.is_file():
        raise UsageError(f"book.md가 없습니다: {path}")
    return parse_book(read_text(path))


def load_images(book):
    path = Path(book) / "images.md"
    return parse_images_md(read_text(path)) if path.is_file() else {}


def section_path(book, sid):
    return Path(book) / "sections" / f"{sid}.md"


def summary_path(book, sid):
    return Path(book) / "summaries" / f"{sid}.md"


def read_section(book, sid):
    path = section_path(book, sid)
    return read_text(path) if path.is_file() else None


# ---------- 파서 ----------

def is_whole_chapter(sid):
    return sid.endswith("-00")


def parse_outline(text):
    """outline.md → {"title", "chapters": [{"chapter","title","lead","items":[...]}]}."""
    title, chapters = None, []
    for raw in text.splitlines():
        line = raw.rstrip()
        if title is None and line.startswith("# "):
            title = line[2:].strip()
            continue
        m = CHAPTER_RE.match(line)
        if m:
            chapters.append({"chapter": int(m.group(1)), "title": m.group(2).strip(), "lead": None, "items": []})
            continue
        if not chapters:
            continue
        m = LEAD_RE.match(line)
        if m:
            chapters[-1]["lead"] = m.group(1).strip()
            continue
        m = ITEM_RE.match(line)
        if m:
            chapters[-1]["items"].append({
                "id": m.group(2),
                "chapter": chapters[-1]["chapter"],
                "title": m.group(3).strip(),
                "goal": m.group(4).strip() if m.group(4) else None,
                "checked": m.group(1) == "x",
            })
    return {"title": title, "chapters": chapters}


def outline_errors(text):
    """outline.md 형식 문제 목록: 파싱되지 않는 항목 줄, 목표 없음, 장 번호 불일치, 중복 ID, 항목 없는 장."""
    errors, seen, chapter, counts = [], set(), None, []
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        m = CHAPTER_RE.match(line)
        if m:
            chapter = int(m.group(1))
            counts.append([chapter, 0])
            continue
        if not ITEM_LIKE_RE.match(line):
            continue
        m = ITEM_RE.match(line)
        if not m:
            errors.append(f"{n}번째 줄: 항목 형식 오류('- [ ] NN-SS 제목 — 목표: …'): {line.strip()}")
            continue
        sid = m.group(2)
        if chapter is None:
            errors.append(f"{n}번째 줄: {sid} 항목이 '## N장.' 줄보다 앞에 있습니다")
            continue
        counts[-1][1] += 1
        if not m.group(4):
            errors.append(f"{n}번째 줄: {sid} 항목에 ' — 목표: '가 없습니다")
        if int(sid[:2]) != chapter:
            errors.append(f"{n}번째 줄: {sid} 항목이 {chapter}장 아래에 있습니다(장 번호 불일치)")
        if sid in seen:
            errors.append(f"{n}번째 줄: 항목 ID가 중복됩니다: {sid}")
        seen.add(sid)
    errors.extend(f"{ch}장에 항목이 없습니다" for ch, count in counts if count == 0)
    return errors


def all_items(outline):
    return [item for ch in outline["chapters"] for item in ch["items"]]


def parse_book(text):
    """book.md → {"title","fields","progress","target"}. target = 절당 목표 글자 수(없으면 None)."""
    title, fields, progress = None, {}, {name: False for name in PROGRESS_ITEMS}
    in_progress = False
    for raw in text.splitlines():
        line = raw.strip()
        if title is None and line.startswith("# "):
            title = line[2:].strip()
        elif line.startswith("## "):
            in_progress = line[3:].strip() == "진행"
        elif in_progress:
            m = re.match(r"^- \[( |x)\] (.+)$", line)
            if m and m.group(2).strip() in progress:
                progress[m.group(2).strip()] = m.group(1) == "x"
        else:
            m = re.match(r"^- ([^:]+):\s*(.*)$", line)
            if m:
                fields[m.group(1).strip()] = m.group(2).strip()
    target = None
    m = re.search(r"\d+(?:,\d{3})*", fields.get("절당 목표 글자 수", ""))
    if m:
        target = int(m.group(0).replace(",", ""))
    return {"title": title, "fields": fields, "progress": progress, "target": target}


def parse_marker(line):
    """IMAGE 마커 한 줄 → {"id","type","intent","data"}. 형식 오류면 ValueError(한국어 메시지)."""
    m = MARKER_LINE_RE.match(line.strip())
    if not m:
        raise ValueError(f"이미지 마커 형식 오류: {line.strip()}")
    parts = [p.strip() for p in m.group(1).split("|")]
    if len(parts) < 2:
        raise ValueError(f"이미지 마커에 ID와 유형이 필요합니다: {line.strip()}")
    mid, mtype = parts[0], parts[1]
    if not MARKER_ID_RE.match(mid):
        raise ValueError(f"이미지 마커 ID 형식 오류(NN-SS-n): {mid}")
    if mtype not in MARKER_TYPES:
        raise ValueError(f"이미지 마커 {mid}의 유형이 잘못되었습니다: {mtype} (허용: {', '.join(MARKER_TYPES)})")
    values = {}
    for part in parts[2:]:
        key, sep, value = part.partition(":")
        if sep:
            values[key.strip()] = value.strip()
    intent, data = values.get("의도") or None, values.get("데이터") or None
    if not intent:
        raise ValueError(f"이미지 마커 {mid}에 '의도:'가 없습니다")
    if mtype in DATA_REQUIRED and not data:
        raise ValueError(f"이미지 마커 {mid}({mtype})에는 '데이터:'가 필요합니다")
    return {"id": mid, "type": mtype, "intent": intent, "data": data}


def is_marker_line(line):
    return line.strip().startswith("<!--") and "IMAGE" in line


def find_markers(text):
    """본문에서 마커 목록과 형식 오류 목록을 돌려준다(refs 블록 안은 무시)."""
    markers, errors = [], []
    for line in strip_refs(text).splitlines():
        if is_marker_line(line):
            try:
                markers.append(parse_marker(line))
            except ValueError as e:
                errors.append(str(e))
    return markers, errors


def split_refs(text):
    """(본문, refs 블록 줄 목록 또는 None, 닫힘 여부, 블록 뒤 내용) 반환."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.strip() == "<!-- refs":
            body = "\n".join(lines[:i])
            for j in range(i + 1, len(lines)):
                if lines[j].strip() == "-->":
                    after = "\n".join(lines[j + 1:])
                    return body, lines[i + 1:j], True, after
            return body, lines[i + 1:], False, ""
    return text, None, True, ""


def strip_refs(text):
    return split_refs(text)[0]


def parse_refs(text):
    """refs 블록 → ([(제목, URL)], 오류 목록)."""
    _, block, closed, after = split_refs(text)
    refs, errors = [], []
    if block is None:
        return refs, errors
    if not closed:
        errors.append("refs 블록이 '-->'로 닫히지 않았습니다")
    if after.strip():
        errors.append("refs 블록은 파일 끝에 있어야 합니다")
    for line in block:
        s = line.strip()
        if not s:
            continue
        m = REF_LINE_RE.match(s)
        if m:
            refs.append((m.group(1).strip(), m.group(2)))
        else:
            errors.append(f"refs 줄 형식 오류('- 제목 | http(s)://...'): {s}")
    return refs, errors


def parse_images_md(text):
    """images.md 표 → {ID: {"id","file","caption","source","license","status"}}. '-'는 빈 값."""
    keys = {"ID": "id", "파일": "file", "캡션": "caption", "출처": "source", "라이선스": "license", "상태": "status"}
    header, rows = None, {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if header is None:
            if "ID" in cells:
                # "상태(완료/교체요청/…)"처럼 괄호 설명이 붙은 머리글도 같은 열로 본다.
                header = [keys.get(re.sub(r"\(.*\)$", "", c).strip(), c) for c in cells]
            continue
        if all(re.fullmatch(r":?-+:?", c) for c in cells if c):
            continue
        row = {name: "" for name in keys.values()}
        for name, value in zip(header, cells):
            row[name] = "" if value == "-" else value
        if row["id"]:
            rows[row["id"]] = row
    return rows


def parse_summary(text):
    out = {}
    for raw in text.splitlines():
        for key in ("요약", "설명한 개념"):
            if raw.strip().startswith(key + ":"):
                out[key] = raw.strip()[len(key) + 1:].strip()
    return out


def count_chars(text):
    """분량 검사용 글자 수.

    정의: refs 블록과 HTML 주석(이미지 마커 포함) 줄, 표 구분선 줄을 지우고, 줄마다
    마크다운 기호(앞쪽 '#', '> ', '- ', '1. ', 모든 '**'와 '|')를 없앤 뒤 앞뒤 공백을
    잘라 남은 글자 수(줄 안의 공백 포함, 줄바꿈 제외)를 더한다.
    """
    total = 0
    for raw in strip_refs(text).splitlines():
        line = raw.strip()
        if line.startswith("<!--") and line.endswith("-->"):
            continue
        if line.startswith("|") and re.fullmatch(r"[\s|:\-]+", line):
            continue
        line = re.sub(r"^#{1,6}\s+", "", line)
        line = re.sub(r"^>\s?", "", line)
        line = re.sub(r"^(?:-|\d+\.)\s+", "", line)
        line = line.replace("**", "").replace("|", "")
        total += len(line.strip())
    return total


def chapter_of(outline, sid):
    for ch in outline["chapters"]:
        for item in ch["items"]:
            if item["id"] == sid:
                return ch, item
    return None, None


def chapter_markers(book, chapter, exclude=None):
    """장 안의 기존 절 파일에 있는 정상 마커 목록."""
    out = []
    for item in chapter["items"]:
        if item["id"] == exclude:
            continue
        text = read_section(book, item["id"])
        if text:
            out.extend(dict(m, section=item["id"]) for m in find_markers(text)[0])
    return out


def pretendard_files():
    """설치된 Pretendard 폰트 파일 목록(Regular 우선). 시스템·사용자 폰트 폴더를 모두 본다."""
    dirs = []
    windir = os.environ.get("WINDIR") or os.environ.get("SystemRoot")
    if windir:
        dirs.append(Path(windir) / "Fonts")
    local = os.environ.get("LOCALAPPDATA")
    if local:
        dirs.append(Path(local) / "Microsoft" / "Windows" / "Fonts")
    home = Path.home()
    dirs += [home / ".fonts", home / ".local" / "share" / "fonts", home / "Library" / "Fonts",
             Path("/Library/Fonts"), Path("/usr/share/fonts"), Path("/usr/local/share/fonts")]
    found = []
    for d in dirs:
        if d.is_dir():
            for pattern in ("Pretendard*.ttf", "Pretendard*.otf"):
                found.extend(sorted(d.rglob(pattern)))
    found.sort(key=lambda p: (0 if p.stem.lower() == "pretendard-regular" else 1, str(p)))
    seen, unique = set(), []
    for p in found:
        if p.name.lower() not in seen:
            seen.add(p.name.lower())
            unique.append(p)
    return unique


def find_pretendard():
    """matplotlib가 family "Pretendard"로 찾는 폰트가 있으면 [그 파일, 나머지 Pretendard 파일...], 없으면 [].

    가변 폰트(Pretendard Variable)나 JP 폰트(Pretendard JP)만 있으면 family가 맞지 않아 []를 돌려준다.
    matplotlib가 없으면 확인하지 못하므로 찾은 파일 목록을 그대로 돌려준다.
    """
    files = pretendard_files()
    if not files:
        return []
    try:
        from matplotlib import font_manager
    except ImportError:
        return files
    manager = font_manager.fontManager
    for path in files:
        try:
            manager.addfont(str(path))
        except (OSError, RuntimeError, ValueError):
            continue
    try:
        resolved = Path(manager.findfont(font_manager.FontProperties(family="Pretendard"),
                                         fallback_to_default=False)).resolve()
    except ValueError:
        return []
    return [resolved] + [p for p in files if p.resolve() != resolved]


# ---------- 명령 ----------

def cmd_next(book):
    outline = load_outline(book)
    items = all_items(outline)
    done = sum(1 for i in items if i["checked"])
    prev = None
    for item in items:
        if not item["checked"]:
            ch, _ = chapter_of(outline, item["id"])
            return 0, {
                "section": item["id"],
                "chapter": ch["chapter"],
                "chapter_title": ch["title"],
                "title": item["title"],
                "goal": item["goal"],
                "prev": prev,
                "is_last_in_chapter": ch["items"][-1]["id"] == item["id"],
                "image_markers_in_chapter": len(chapter_markers(book, ch, exclude=item["id"])),
                "done": done,
                "total": len(items),
            }
        prev = item["id"]
    return 0, {"section": None, "done": done, "total": len(items)}


def check_section(book, sid, revise=False):
    """절 검증 → (결과 dict, 오류 목록). revise면 분량 상한을 보지 않는다(하한은 유지)."""
    outline = load_outline(book)
    target = load_book(book)["target"]
    errors = []
    ch, item = chapter_of(outline, sid)
    if item is None:
        return {"chars": 0, "target": target}, [f"outline.md에 {sid} 항목이 없습니다"]
    text = read_section(book, sid)
    if text is None:
        return {"chars": 0, "target": target}, [f"절 파일이 없습니다: sections/{sid}.md"]
    chars = count_chars(text)
    if not text.strip():
        errors.append(f"절 파일이 비어 있습니다: sections/{sid}.md")

    in_refs = False
    for raw in text.splitlines():
        if raw.strip() == "<!-- refs":
            in_refs = True
        if in_refs:
            if raw.strip() == "-->":
                in_refs = False
            continue
        m = HEADING_RE.match(raw)
        if m and len(m.group(1)) not in (3, 4):
            errors.append(f"절 본문에는 ###/#### 소제목만 쓸 수 있습니다(제목 줄 금지): {raw.strip()}")
        if raw.strip().startswith("<!--"):
            if not is_marker_line(raw):
                errors.append(f"HTML 주석은 이미지 마커와 파일 끝 '<!-- refs' 블록만 쓸 수 있습니다: {raw.strip()}")
            continue
        for pattern, kind in CITATION_RES:
            if pattern.search(raw):
                errors.append(f"본문에 출처 표기({kind})를 쓸 수 없습니다. 출처 URL은 refs 블록에만 넣습니다: {raw.strip()}")
                break

    spath = summary_path(book, sid)
    if not spath.is_file():
        errors.append(f"요약 파일이 없습니다: summaries/{sid}.md")
    else:
        summary = parse_summary(read_text(spath))
        for key in ("요약", "설명한 개념"):
            if not summary.get(key):
                errors.append(f"요약 파일에 '{key}:' 줄이 없습니다: summaries/{sid}.md")

    if target and text.strip():
        if revise and chars < target * 0.5:
            errors.append(f"분량이 목표의 50%보다 적습니다: {chars}자 (목표 {target}자, 최소 {int(target * 0.5)}자)")
        elif not revise and not (target * 0.5 <= chars <= target * 1.5):
            errors.append(f"분량이 목표의 ±50% 밖입니다: {chars}자 (목표 {target}자, 허용 {int(target * 0.5)}~{int(target * 1.5)}자)")

    markers, marker_errors = find_markers(text)
    errors.extend(marker_errors)
    seen = set()
    for m in markers:
        if not m["id"].startswith(sid + "-"):
            errors.append(f"이미지 마커 ID {m['id']}가 절 ID {sid}로 시작하지 않습니다")
        if m["id"] in seen:
            errors.append(f"이미지 마커 ID가 중복됩니다: {m['id']}")
        seen.add(m["id"])

    errors.extend(parse_refs(text)[1])

    if ch["items"][-1]["id"] == sid:
        if len(markers) + len(chapter_markers(book, ch, exclude=sid)) == 0:
            errors.append(f"{ch['chapter']}장의 마지막 절입니다. 장 전체에 이미지 마커가 1개 이상 있어야 합니다")
    return {"chars": chars, "target": target}, errors


def cmd_check_section(book, sid, revise=False):
    result, errors = check_section(book, sid, revise)
    if errors:
        return 1, {"ok": False, "errors": errors, **result}
    return 0, {"ok": True, **result}


def cmd_mark(book, sid):
    path = Path(book) / "outline.md"
    outline = load_outline(book)
    if chapter_of(outline, sid)[1] is None:
        return 1, {"ok": False, "errors": [f"outline.md에 {sid} 항목이 없습니다"]}
    with open(path, encoding="utf-8-sig", newline="") as f:
        text = f.read()
    pattern = re.compile(r"^- \[ \] (" + re.escape(sid) + r" )", re.M)
    new = pattern.sub(r"- [x] \1", text, count=1)
    if new != text:
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(new)
    return 0, {"ok": True}


def cmd_status(book):
    outline = load_outline(book)
    meta = load_book(book)
    items = all_items(outline)
    chapters = [{
        "chapter": ch["chapter"],
        "title": ch["title"],
        "sections": [i["id"] for i in ch["items"]],
        "image_markers": len(chapter_markers(book, ch)),
    } for ch in outline["chapters"]]
    return 0, {
        "title": meta["title"] or outline["title"],
        "progress": meta["progress"],
        "sections": {"done": sum(1 for i in items if i["checked"]), "total": len(items)},
        "chapters": chapters,
        "outline_errors": outline_errors(read_text(Path(book) / "outline.md")),
    }


def cmd_markers(book, chapter=None):
    outline = load_outline(book)
    images = load_images(book)
    out = []
    for ch in outline["chapters"]:
        if chapter is not None and ch["chapter"] != chapter:
            continue
        for m in chapter_markers(book, ch):
            row = images.get(m["id"])
            out.append({"id": m["id"], "type": m["type"], "intent": m["intent"], "data": m["data"],
                        "section": m["section"], "chapter": ch["chapter"],
                        "status": (row["status"] or "없음") if row else "없음"})
    return 0, out


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise UsageError(message)


def main(argv=None):
    setup_stdout()
    parser = _Parser(prog="bookfmt.py")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("next").add_argument("book")
    for name in ("check-section", "mark"):
        p = sub.add_parser(name)
        p.add_argument("book")
        p.add_argument("id")
        if name == "check-section":
            p.add_argument("--revise", action="store_true")
    sub.add_parser("status").add_argument("book")
    p = sub.add_parser("markers")
    p.add_argument("book")
    p.add_argument("--chapter", type=int)
    try:
        args = parser.parse_args(argv)
        book = book_dir(args.book)
        if getattr(args, "id", None) is not None and not SECTION_ID_RE.match(args.id):
            raise UsageError(f"절 ID 형식 오류(NN-SS): {args.id}")
        if args.cmd == "next":
            code, data = cmd_next(book)
        elif args.cmd == "check-section":
            code, data = cmd_check_section(book, args.id, args.revise)
        elif args.cmd == "mark":
            code, data = cmd_mark(book, args.id)
        elif args.cmd == "status":
            code, data = cmd_status(book)
        else:
            code, data = cmd_markers(book, args.chapter)
    except UsageError as e:
        emit({"ok": False, "errors": [str(e)]})
        return 2
    except Exception as e:
        return internal_error(e)
    emit(data)
    return code


if __name__ == "__main__":
    sys.exit(main())
