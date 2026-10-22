"""Wikimedia Commons 이미지 검색·다운로드 (stdlib만 사용).

사용법:
  fetch_commons.py search <query> [--limit 10]
  fetch_commons.py get <book> "File:..." --id <NN-SS-n>

라이선스 판정은 Commons API extmetadata의 LicenseShortName(없으면 License)만 신뢰한다.
실패 출력은 {"ok": false, "reason": ..., "errors": [...]}, 종료코드:
  3 = reason "license": 허용 목록(Public domain/PD-*, CC0, CC BY x.x, CC BY-SA x.x) 밖이거나
      CC BY·CC BY-SA인데 작성자가 없어 출처 표시를 할 수 없음 (파일을 만들지 않음)
  2 = reason "network"(API·다운로드 실패), "usage"(사용법), "internal"(예상치 못한 오류)
  1 = reason "not_found", "format"(Word에 못 넣는 형식), "host"(upload/thumb.wikimedia.org가 아닌 주소,
      리디렉션 포함), "size"(MAX_BYTES 초과)
"""
import argparse
import html
import http.client
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import bookfmt

API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "ebook-study/0.1 (local plugin)"
TIMEOUT = 30
THUMB_WIDTH = "1600"
# Wikimedia 미디어 호스트만 허용(원본 upload, 섬네일 thumb). 리디렉션 뒤 최종 주소도 확인한다.
DOWNLOAD_HOSTS = ("upload.wikimedia.org", "thumb.wikimedia.org")
MAX_BYTES = 20 * 1024 * 1024
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".gif")
ALLOWED_SHORT = [
    re.compile(r"^public domain( mark)?( 1\.0)?$"),
    re.compile(r"^pd(-[a-z0-9.-]+)?$"),
    re.compile(r"^cc0( 1\.0)?$"),
    re.compile(r"^cc by(-sa)? \d\.\d( [a-z]{2,3})?$"),
]
ALLOWED_CODE = [
    re.compile(r"^pd$"),
    re.compile(r"^cc0$"),
    re.compile(r"^cc-by(-sa)?-\d\.\d(-[a-z]{2,3})?$"),
]


class Rejected(Exception):
    """종료코드 1로 끝나는 다운로드 거부(reason, 메시지)."""

    def __init__(self, reason, message):
        super().__init__(message)
        self.reason = reason


def failure(code, reason, message, **extra):
    return code, {"ok": False, "reason": reason, "errors": [message], **extra}


def needs_attribution(license_name):
    """CC BY·CC BY-SA 계열이면 True(작성자 표시가 필요함)."""
    return bool(re.match(r"^cc[ -]by", (license_name or "").strip().lower()))


def license_allowed(short_name, code=None):
    """허용 라이선스면 True. LicenseShortName이 있으면 그것만, 없을 때만 License 코드로 판정."""
    short = re.sub(r"\s+", " ", (short_name or "").strip()).lower()
    if short:
        return any(p.match(short) for p in ALLOWED_SHORT)
    code = (code or "").strip().lower()
    return bool(code) and any(p.match(code) for p in ALLOWED_CODE)


def strip_html(value):
    text = re.sub(r"<[^>]+>", " ", value or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def api_get(params):
    query = urllib.parse.urlencode({"action": "query", "format": "json", "formatversion": "2", **params})
    request = urllib.request.Request(f"{API}?{query}", headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return json.loads(response.read().decode("utf-8"))


def download(url):
    """이미지 바이트. 리디렉션 뒤 주소가 DOWNLOAD_HOSTS가 아니거나 MAX_BYTES를 넘으면 Rejected."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        final = urllib.parse.urlparse(response.geturl())
        if final.scheme != "https" or final.hostname not in DOWNLOAD_HOSTS:
            raise Rejected("host", f"리디렉션된 이미지 주소가 Wikimedia 미디어 서버가 아닙니다: {response.geturl()}")
        length = response.headers.get("Content-Length")
        if length and length.isdigit() and int(length) > MAX_BYTES:
            raise Rejected("size", f"이미지가 너무 큽니다({int(length)}바이트, 최대 {MAX_BYTES}바이트)")
        data = response.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise Rejected("size", f"이미지가 너무 큽니다(최대 {MAX_BYTES}바이트)")
        return data


def entry(page):
    info = (page.get("imageinfo") or [{}])[0]
    meta = info.get("extmetadata") or {}
    short = (meta.get("LicenseShortName") or {}).get("value", "")
    code = (meta.get("License") or {}).get("value")
    return {
        "title": page.get("title", ""),
        "license": strip_html(short) or (code or ""),
        "author": strip_html((meta.get("Artist") or {}).get("value", "")),
        "url": info.get("thumburl") or info.get("url", ""),
        "descriptionurl": info.get("descriptionurl", ""),
        "allowed": license_allowed(strip_html(short), code),
    }


def entries(response):
    pages = (response.get("query") or {}).get("pages") or []
    pages = [p for p in pages if p.get("imageinfo")]
    pages.sort(key=lambda p: p.get("index", 0))
    return [entry(p) for p in pages]


def image_params():
    return {"prop": "imageinfo", "iiprop": "url|extmetadata", "iiurlwidth": THUMB_WIDTH}


def cmd_search(query, limit):
    params = {"generator": "search", "gsrsearch": query, "gsrnamespace": "6", "gsrlimit": str(limit),
              **image_params()}
    return 0, entries(api_get(params))


def cmd_get(book, title, image_id):
    if not bookfmt.MARKER_ID_RE.match(image_id):
        raise bookfmt.UsageError(f"이미지 ID 형식 오류(NN-SS-n): {image_id}")
    if not title.startswith("File:"):
        raise bookfmt.UsageError(f"파일 제목은 'File:'로 시작해야 합니다: {title}")
    found = entries(api_get({"titles": title, **image_params()}))
    if not found:
        return failure(1, "not_found", f"Commons에서 파일을 찾을 수 없습니다: {title}")
    item = found[0]
    if not item["allowed"]:
        return failure(3, "license", f"허용되지 않는 라이선스라 사용할 수 없습니다: {item['license'] or '(없음)'}",
                       license=item["license"])
    if needs_attribution(item["license"]) and not item["author"]:
        return failure(3, "license", f"{item['license']}은 작성자 표시가 필요한데 작성자 정보가 없습니다: {title}",
                       license=item["license"])
    url = urllib.parse.urlparse(item["url"])
    if url.scheme != "https" or url.hostname not in DOWNLOAD_HOSTS:
        return failure(1, "host", f"예상하지 못한 이미지 주소입니다: {item['url']}")
    ext = Path(urllib.parse.unquote(url.path)).suffix.lower()
    if ext not in IMAGE_EXTS:
        return failure(1, "format", f"Word에 넣을 수 없는 형식입니다({ext or '확장자 없음'}): {title}")
    try:
        data = download(item["url"])
    except Rejected as e:
        return failure(1, e.reason, str(e))
    images = book / "images"
    images.mkdir(parents=True, exist_ok=True)
    dest = images / f"{image_id}{ext}"
    tmp = dest.with_name(dest.name + ".part")
    tmp.write_bytes(data)
    tmp.replace(dest)
    return 0, {"path": f"images/{dest.name}", "license": item["license"], "author": item["author"],
               "source_url": item["descriptionurl"]}


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise bookfmt.UsageError(message)


def main(argv=None):
    bookfmt.setup_stdout()
    parser = _Parser(prog="fetch_commons.py")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("search")
    p.add_argument("query")
    p.add_argument("--limit", type=int, default=10)
    p = sub.add_parser("get")
    p.add_argument("book")
    p.add_argument("title")
    p.add_argument("--id", required=True)
    try:
        args = parser.parse_args(argv)
        if args.cmd == "search":
            code, data = cmd_search(args.query, max(1, min(args.limit, 50)))
        else:
            code, data = cmd_get(bookfmt.book_dir(args.book), args.title, args.id)
    except bookfmt.UsageError as e:
        bookfmt.emit({"ok": False, "reason": "usage", "errors": [str(e)]})
        return 2
    except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException,
            json.JSONDecodeError) as e:
        bookfmt.emit({"ok": False, "reason": "network", "errors": [f"Commons API 호출 실패: {e}"]})
        return 2
    except Exception as e:
        return bookfmt.internal_error(e)
    bookfmt.emit(data)
    return code


if __name__ == "__main__":
    sys.exit(main())
