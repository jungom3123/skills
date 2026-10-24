#!/usr/bin/env python3
"""Pre-launch website checklist: static checks over built HTML files or a live URL.

Usage:
  python launch_check.py <built-site-dir>          # e.g. dist/, out/, build/, public/
  python launch_check.py https://example.com [--max-pages 40]

Prints a Markdown report. Items that need a real browser (above-the-fold CTA,
sticky mobile CTA, real load speed) are reported as MANUAL with static hints.
Stdlib only.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from html.parser import HTMLParser

UA = "Mozilla/5.0 (launch-check)"
SKIP_DIRS = {"node_modules", ".git", ".next", ".svelte-kit", ".nuxt", "coverage", "__pycache__"}
RASTER = re.compile(r"\.(jpe?g|png|gif|bmp)(\?|#|$)", re.I)
MODERN = re.compile(r"\.(webp|avif)(\?|#|$)", re.I)
CTA_WORDS = re.compile(r"문의|상담|신청|시작|무료|체험|구매|예약|가입|다운로드|견적|contact|get started|start|sign ?up|try|book|demo|buy|quote", re.I)
TESTIMONIAL = re.compile(r"고객\s*후기|이용\s*후기|후기|고객\s*사례|활용\s*사례|도입\s*사례|성공\s*사례|testimonial|case stud|customer stor|what our customers|reviews?", re.I)
FAQ_WORDS = re.compile(r"자주\s*묻는|FAQ|frequently asked", re.I)
RESPONSE_TIME = re.compile(
    r"(\d+\s*(시간|영업일|일|분)\s*(이내|안에|내|안으로)[^.。\n]{0,30}(답변|회신|연락|응답|안내))"
    r"|((답변|회신|연락|응답)[^.。\n]{0,30}\d+\s*(시간|영업일|일|분)\s*(이내|안에|내))"
    r"|(within\s+\d+\s*(hours?|business days?|days?|minutes?))"
    r"|(당일\s*(답변|회신|연락))", re.I)
THANKS_PATH = re.compile(r"thank|thanks|감사|complete|success|submitted|done", re.I)
PRIVACY = re.compile(r"개인정보|privacy", re.I)
CONSENT = re.compile(r"개인정보|동의|privacy|consent", re.I)
HONEYPOT = re.compile(r"(?:^|[^a-z])(hp|honeypot|bot-?field|gotcha|website)(?:[^a-z]|$)", re.I)
CAPTCHA = re.compile(r"recaptcha|turnstile|hcaptcha|h-captcha", re.I)
CSS_HTTP = re.compile(r"(?:url\(\s*['\"]?|@import\s+['\"])(http://[^)'\"\s]+)", re.I)
SEARCH_NAMES = {"q", "s", "query", "keyword", "search"}
TWO_PART_TLD = {"co.kr", "or.kr", "ne.kr", "co.uk", "com.au", "co.jp", "co.nz", "com.br"}


def hdrs(h):
    """Lowercased header dict; repeated headers are joined (e.g. several X-Robots-Tag lines)."""
    d = {}
    for k, v in h.items():
        d[k.lower()] = d.get(k.lower(), "") + (", " if k.lower() in d else "") + v
    return d
BAD_ALT = re.compile(r"^(image|img|photo|picture|이미지|사진|그림|logo|untitled|banner|icon)\d*$|\.(jpe?g|png|gif|webp|svg)$|^(img|dsc|image)[_-]?\d+", re.I)


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = None
        self._in = None  # "title" | "script-ld" | "style" | "script" | "summary"
        self._buf = []
        self.meta = {}
        self.links = []          # (href, text)
        self._a = None
        self.imgs = []           # dict(src, alt, loading, in_picture_webp)
        self._picture_webp = 0
        self._in_picture = 0
        self.jsonld_raw = []
        self.icons = []
        self.stylesheets = []
        self.inline_css = []
        self.forms = []          # action
        self.hidden_redirects = []
        self.details = 0
        self.breadcrumb_markup = False
        self.text = []
        self.has_nav = False
        self.classes = []
        self.lang = None
        self.canonical = None
        self.form_info = []      # dict(consent_box, required, honeypot, text) per <form>
        self._form = None
        self.captcha = False
        self.err_ui = False      # role=alert / aria-live / aria-describedby
        self.mixed = []          # http:// subresource URLs
        self.headers = {}        # lowercased response headers (URL mode)

    def _mixed(self, tag, a):
        rel = a.get("rel", "").lower()
        urls = []
        if tag in ("img", "script", "iframe", "source", "video", "audio", "embed"):
            urls.append(a.get("src", ""))
        if tag in ("img", "source"):
            urls += [x.split()[0] for x in a.get("srcset", "").split(",") if x.strip()]
        if tag == "video":
            urls.append(a.get("poster", ""))
        if tag == "link" and re.search(r"stylesheet|icon|preload", rel):
            urls.append(a.get("href", ""))
        if tag == "form":
            urls.append(a.get("action", ""))
        if tag == "object":
            urls.append(a.get("data", ""))
        if tag == "track" or (tag == "input" and a.get("type", "").lower() == "image"):
            urls.append(a.get("src", ""))
        if tag == "image":  # svg <image>
            urls += [a.get("href", ""), a.get("xlink:href", "")]
        urls += CSS_HTTP.findall(a.get("style", ""))
        self.mixed += [u for u in urls if u.lower().startswith("http://")]

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if a.get("class"):
            self.classes.append(a["class"])
        self._mixed(tag, a)
        if tag == "html":
            self.lang = a.get("lang", "")
        if CAPTCHA.search(a.get("class", "")) or (tag == "script" and CAPTCHA.search(a.get("src", ""))):
            self.captcha = True
        if a.get("role", "").lower() == "alert" or "aria-live" in a or "aria-describedby" in a:
            self.err_ui = True
        f = self._form
        if f is not None and tag in ("input", "textarea", "select"):
            ty = a.get("type", "").lower()
            if ty not in ("hidden", "submit", "button", "checkbox", "radio", "image", "reset", "file"):
                f["text_inputs"].append((ty, a.get("name", "").lower()))
            f["consent_box"] |= ty == "checkbox"
            f["required"] |= "required" in a or a.get("aria-required", "").lower() == "true"
            f["honeypot"] |= bool(HONEYPOT.search(a.get("name", "") + " " + a.get("id", "")))
        cls_label = (a.get("class", "") + " " + a.get("aria-label", "") + " " + a.get("id", "")).lower()
        if "breadcrumb" in cls_label or "빵부스러기" in cls_label or a.get("typeof", "").lower() == "breadcrumblist":
            self.breadcrumb_markup = True
        if tag == "title":
            self._in, self._buf = "title", []
        elif tag == "meta":
            key = (a.get("property") or a.get("name") or "").lower()
            if key:
                self.meta[key] = a.get("content", "")
        elif tag == "link":
            rel = a.get("rel", "").lower()
            if "icon" in rel:
                self.icons.append(a.get("href", ""))
            if "stylesheet" in rel:
                self.stylesheets.append(a.get("href", ""))
            if "canonical" in rel:
                self.canonical = a.get("href", "")
        elif tag == "a":
            self._a = [a.get("href", ""), []]
        elif tag == "picture":
            self._in_picture += 1
        elif tag == "source" and self._in_picture:
            if "webp" in a.get("type", "") or "avif" in a.get("type", "") or MODERN.search(a.get("srcset", "")):
                self._picture_webp += 1
        elif tag == "img":
            self.imgs.append({
                "src": a.get("src") or a.get("data-src", ""),
                "alt": a.get("alt"),
                "has_alt": "alt" in a,
                "loading": a.get("loading", "").lower(),
                "modern": bool(self._picture_webp) or bool(MODERN.search(a.get("src", "") + a.get("srcset", ""))),
            })
        elif tag == "script" and "ld+json" in a.get("type", "").lower():
            self._in, self._buf = "script-ld", []
        elif tag in ("script", "noscript"):
            self._in = "script"
        elif tag == "style":
            self._in, self._buf = "style", []
        elif tag == "form":
            self.forms.append(a.get("action", ""))
            self._form = {"search": a.get("role", "").lower() == "search" or a.get("method", "").lower() == "get", "text_inputs": [],
                          "consent_box": False, "required": False, "text": [],
                          "honeypot": "netlify-honeypot" in a or "data-netlify-honeypot" in a}
            self.form_info.append(self._form)
        elif tag == "input" and a.get("type", "").lower() == "hidden" and re.search(r"next|redirect|return|success", a.get("name", ""), re.I):
            self.hidden_redirects.append(a.get("value", ""))
        elif tag == "details":
            self.details += 1
        elif tag == "nav":
            self.has_nav = True

    def handle_endtag(self, tag):
        if tag == "title" and self._in == "title":
            self.title = "".join(self._buf).strip()
            self._in = None
        elif tag == "script" and self._in in ("script-ld", "script"):
            if self._in == "script-ld":
                self.jsonld_raw.append("".join(self._buf))
            self._in = None
        elif tag == "noscript" and self._in == "script":
            self._in = None
        elif tag == "style" and self._in == "style":
            self.inline_css.append("".join(self._buf))
            self._in = None
        elif tag == "a" and self._a:
            self.links.append((self._a[0], " ".join(self._a[1]).strip()))
            self._a = None
        elif tag == "form":
            self._form = None
        elif tag == "picture" and self._in_picture:
            self._in_picture -= 1
            self._picture_webp = 0

    def handle_data(self, data):
        if self._in in ("title", "script-ld", "style"):
            self._buf.append(data)
            return
        if self._in == "script":
            return
        if self._a is not None:
            self._a[1].append(data.strip())
        if data.strip():
            self.text.append(data.strip())
            if self._form is not None:
                self._form["text"].append(data.strip())


def parse(html):
    p = Page()
    try:
        p.feed(html)
    except Exception:
        pass
    p.body_text = " ".join(p.text)
    p.mixed += [u for c in p.inline_css for u in CSS_HTTP.findall(c)]
    p.jsonld, p.jsonld_errors = [], 0
    for raw in p.jsonld_raw:
        try:
            p.jsonld.append(json.loads(raw))
        except ValueError:
            p.jsonld_errors += 1
    return p


def ld_nodes(obj):
    """Yield every dict node in a JSON-LD tree (handles @graph and lists)."""
    if isinstance(obj, list):
        for x in obj:
            yield from ld_nodes(x)
    elif isinstance(obj, dict):
        yield obj
        for v in obj.values():
            if isinstance(v, (list, dict)):
                yield from ld_nodes(v)


def ld_types(p):
    types = []
    for n in ld_nodes(p.jsonld):
        t = n.get("@type")
        types += t if isinstance(t, list) else ([t] if t else [])
    return types


# ---------- site loaders ----------

class LocalSite:
    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.pages = {}
        for d, dirs, files in os.walk(self.root):
            dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
            for f in files:
                if f.lower().endswith((".html", ".htm")):
                    full = os.path.join(d, f)
                    with open(full, encoding="utf-8", errors="replace") as fh:
                        self.pages[self.url_of(full)] = parse(fh.read())
        self.css = ""
        for d, dirs, files in os.walk(self.root):
            dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
            for f in files:
                if f.lower().endswith(".css"):
                    with open(os.path.join(d, f), encoding="utf-8", errors="replace") as fh:
                        self.css += fh.read() + "\n"

    def url_of(self, full):
        rel = "/" + os.path.relpath(full, self.root).replace(os.sep, "/")
        return self.norm(rel)

    def file(self, name):
        path = os.path.join(self.root, name.lstrip("/"))
        if os.path.isfile(path):
            with open(path, encoding="utf-8", errors="replace") as fh:
                return fh.read()
        return None

    def resolve(self, page_url, href):
        """Return internal path for href, or None if external/anchor/mailto."""
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")) or re.match(r"^[a-z]+://|^//", href, re.I):
            return None
        path = urllib.parse.urljoin(page_url, href.split("#")[0].split("?")[0])
        return path

    def exists(self, path):
        p = path.lstrip("/")
        cands = [p, p + ".html", os.path.join(p, "index.html")] if p else ["index.html"]
        return any(os.path.isfile(os.path.join(self.root, c)) for c in cands)

    def norm(self, path):
        return re.sub(r"(index)?\.html?$", "", path)

    def image_size(self, page_url, src):
        if not src or re.match(r"^[a-z]+:|^//", src, re.I):
            return None
        path = os.path.join(self.root, urllib.parse.urljoin(page_url, src).lstrip("/"))
        return os.path.getsize(path) if os.path.isfile(path) else None

    def not_found_check(self):
        for c in ("404.html", "404/index.html", "not-found.html"):
            body = self.file(c)
            if body is not None:
                p = parse(body)
                styled = bool(p.stylesheets or p.inline_css)
                return ("PASS" if styled and (p.has_nav or p.links) else "WARN",
                        f"`{c}` 있음 — 스타일시트 {'O' if styled else 'X'}, 홈/내비 링크 {'O' if (p.has_nav or p.links) else 'X'}")
        return ("FAIL", "404.html 없음 (프레임워크라면 app/not-found.* 또는 pages/404.* 를 소스에서 확인)")


class RemoteSite:
    def __init__(self, start, max_pages):
        self.base = start if start.endswith("/") or urllib.parse.urlparse(start).path else start + "/"
        self.origin = "{0.scheme}://{0.netloc}".format(urllib.parse.urlparse(start))
        self.pages, self.css = {}, ""
        self._status = {}
        self.last_headers = {}
        queue, seen = [self.base], {self.norm(self.base)}
        while queue and len(self.pages) < max_pages:
            url = queue.pop(0)
            status, body, ctype = self.fetch(url)
            if status != 200 or "html" not in ctype:
                if url == self.base:
                    self.error = f"{url} -> HTTP {status} {body[:200] if status == 0 else ''}"
                continue
            p = parse(body)
            p.headers = self.last_headers
            self.pages[self.norm(url)] = p
            for href in [h for h, _ in p.links] + p.hidden_redirects:  # thank-you pages are often only a form redirect target
                r = self.resolve(url, href)
                if r and self.norm(r) not in seen and not re.search(r"\.(pdf|zip|png|jpe?g|webp|svg|gif|mp4)$", r, re.I):
                    seen.add(self.norm(r))
                    queue.append(r)
        for p in list(self.pages.values())[:5]:
            for href in p.stylesheets:
                r = urllib.parse.urljoin(self.base, href)
                s, body, _ = self.fetch(r)
                if s == 200:
                    self.css += body + "\n"

    def fetch(self, url, method="GET"):
        req = urllib.request.Request(url, headers={"User-Agent": UA}, method=method)
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                self.last_headers = hdrs(r.headers)
                body = r.read(3_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace") if method == "GET" else ""
                return r.status, body, r.headers.get("Content-Type", "")
        except urllib.error.HTTPError as e:
            self.last_headers = hdrs(e.headers)
            body = e.read(500_000).decode("utf-8", "replace") if method == "GET" else ""
            return e.code, body, e.headers.get("Content-Type", "")
        except Exception as e:
            return 0, str(e), ""

    def norm(self, url):
        u = urllib.parse.urlparse(url)
        return u.path or "/"

    def resolve(self, page_url, href):
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            return None
        full = urllib.parse.urljoin(self.origin + page_url if page_url.startswith("/") else page_url, href).split("#")[0]
        return full if full.startswith(self.origin) else None

    def exists(self, path):
        if path in self._status:
            return self._status[path]
        if self.norm(path) in self.pages:
            ok = True
        else:
            ok = self.fetch(urllib.parse.urljoin(self.origin, path), "HEAD")[0] in (200, 301, 302, 304, 405)
        self._status[path] = ok
        return ok

    def file(self, name):
        s, body, _ = self.fetch(self.origin + "/" + name.lstrip("/"))
        return body if s == 200 else None

    def image_size(self, page_url, src):
        return None  # shortcut: no per-image download in URL mode; use Lighthouse for byte sizes

    def not_found_check(self):
        s, body, _ = self.fetch(self.origin + "/__launch-check-404-probe__")
        if s != 404:
            return ("FAIL", f"존재하지 않는 경로가 HTTP {s} 반환 (404여야 함 — soft 404는 SEO에 불리)")
        p = parse(body)
        styled = bool(p.stylesheets or p.inline_css)
        return ("PASS" if styled and (p.has_nav or p.links) else "WARN",
                f"HTTP 404 반환 — 스타일시트 {'O' if styled else 'X'}, 홈/내비 링크 {'O' if (p.has_nav or p.links) else 'X'} (디자인 일치는 브라우저로 확인)")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None  # surfaces 3xx as HTTPError so we can read Location


_opener = urllib.request.build_opener(_NoRedirect)


def hop(url):
    """One request without following redirects -> (status, Location or None). status 0 = network/DNS error."""
    try:
        with _opener.open(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=15) as r:
            return r.status, None
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Location")
    except Exception:
        return 0, None


def chain(url, max=10):
    """Follow redirects by hand -> ([url, hop1, ...], last status)."""
    hops, st = [url], 0
    for _ in range(max):
        st, loc = hop(hops[-1])
        if st not in (301, 302, 303, 307, 308) or not loc:
            break
        hops.append(urllib.parse.urljoin(hops[-1], loc))
    return hops, st


# ---------- checks ----------

def short(items, n=5):
    items = list(items)
    s = ", ".join(f"`{x}`" for x in items[:n])
    return s + (f" 외 {len(items) - n}개" if len(items) > n else "")


def run_checks(site):
    pages = site.pages
    R = []  # (no, title, status, evidence)
    home_key = "/" if "/" in pages else (sorted(pages)[0] if pages else None)
    home = pages.get(home_key)
    content_pages = {k: p for k, p in pages.items() if not re.search(r"404|not-found", k, re.I)}

    # 1. Hero CTA (needs browser)
    hint = ""
    if home:
        ctas = [t for h, t in home.links[:15] if t and CTA_WORDS.search(t)]
        hint = f"홈 상단 링크 중 CTA 후보: {short(ctas, 3)}" if ctas else "홈 상단 15개 링크에 CTA성 문구 없음 — 의심"
    R.append((1, "첫 화면(스크롤 전) 명확한 CTA", "MANUAL", hint + " → 브라우저에서 1440×900, 375×812 뷰포트로 확인"))

    # 2. Sticky mobile CTA
    css = site.css + "\n".join(c for p in pages.values() for c in p.inline_css)
    sticky = re.findall(r"position\s*:\s*(fixed|sticky)[^}]*bottom\s*:", css, re.I) + re.findall(r"bottom\s*:[^}]*position\s*:\s*(fixed|sticky)", css, re.I)
    tw = any(re.search(r"\b(fixed|sticky)\b", c) and re.search(r"\bbottom-", c) for p in pages.values() for c in p.classes)  # Tailwind utilities
    R.append((2, "모바일 하단 고정 CTA", "MANUAL",
              ("CSS/클래스에 하단 fixed/sticky 요소 있음" if (sticky or tw) else "하단 fixed/sticky 스타일 흔적 없음 — 의심") + " → 375×812에서 스크롤하며 확인"))

    # 3. Testimonials / cases
    hits = [k for k, p in content_pages.items() if TESTIMONIAL.search(p.body_text) or {"Review", "Testimonial"} & set(ld_types(p))]
    R.append((3, "활용 사례·고객 후기 섹션", "PASS" if hits else "FAIL", f"발견 페이지: {short(hits)}" if hits else "후기/사례 관련 문구·Review 스키마 없음"))

    # 4. FAQ >= 5
    best, where = 0, None
    for k, p in content_pages.items():
        q = sum(1 for n in ld_nodes(p.jsonld) if n.get("@type") == "Question")
        if not q and FAQ_WORDS.search(p.body_text):
            q = p.details
        if q > best:
            best, where = q, k
    st = "PASS" if best >= 5 else ("WARN" if best else "FAIL")
    R.append((4, "FAQ 5개 이상", st, f"`{where}`에서 질문 {best}개 감지 (FAQPage 스키마 Question 또는 FAQ 페이지의 <details>)" if best else "FAQ 섹션 감지 안 됨 (아코디언이 JS 렌더링이면 MANUAL 확인)"))

    # 5. Response time
    hits = {}
    for k, p in content_pages.items():
        m = RESPONSE_TIME.search(p.body_text)
        if m:
            hits[k] = m.group(0).strip()
    R.append((5, "문의 답변 소요 시간 안내", "PASS" if hits else "FAIL",
              "; ".join(f"`{k}`: \"{v}\"" for k, v in list(hits.items())[:3]) if hits else "\"24시간 이내 답변\" 류 문구 없음"))

    # 6. Thank-you page
    thanks = [k for k in pages if THANKS_PATH.search(k)]
    redirects = [v for p in pages.values() for v in p.hidden_redirects if v]
    forms = sum(len(p.forms) for p in pages.values())
    if thanks:
        R.append((6, "문의 후 감사 페이지", "PASS", f"감사 페이지 후보: {short(thanks)}" + (f"; 리다이렉트 설정: {short(redirects, 2)}" if redirects else "")))
    else:
        R.append((6, "문의 후 감사 페이지", "FAIL" if forms else "WARN",
                  f"폼 {forms}개 있으나 감사 페이지 없음 (JS로 이동한다면 소스/실제 제출로 확인)" if forms else "폼·감사 페이지 모두 감지 안 됨 (외부 폼/JS 렌더링이면 MANUAL)"))

    # 7. OG tags
    need = ("og:title", "og:description", "og:image")
    missing = {k: [t for t in need if not p.meta.get(t)] for k, p in content_pages.items()}
    missing = {k: v for k, v in missing.items() if v}
    rel_img = [k for k, p in content_pages.items() if p.meta.get("og:image") and not re.match(r"^https?://", p.meta["og:image"])]
    ev = []
    if missing:
        ev.append("누락: " + "; ".join(f"`{k}` {'/'.join(v)}" for k, v in list(missing.items())[:5]))
    if rel_img:
        ev.append(f"og:image가 절대 URL 아님(SNS가 못 읽음): {short(rel_img)}")
    if isinstance(site, RemoteSite) and home and home.meta.get("og:image", "").startswith("http"):
        s = site.fetch(home.meta["og:image"], "HEAD")[0]
        if s not in (200, 405):
            ev.append(f"홈 og:image HTTP {s}")
    R.append((7, "OG 태그 + 썸네일", "FAIL" if missing else ("WARN" if ev else "PASS"), "; ".join(ev) or f"{len(content_pages)}개 페이지 모두 og:title/description/image 있음 (권장 이미지 1200×630)"))

    # 8. Unique title
    no_title = [k for k, p in content_pages.items() if not p.title]
    dup = {t: [k for k, p in content_pages.items() if p.title == t] for t, c in Counter(p.title for p in content_pages.values() if p.title).items() if c > 1}
    ev = ([f"title 없음: {short(no_title)}"] if no_title else []) + [f"중복 \"{t}\": {short(ks, 3)}" for t, ks in list(dup.items())[:3]]
    R.append((8, "페이지별 고유 <title>", "FAIL" if ev else "PASS", "; ".join(ev) or f"{len(content_pages)}개 모두 고유"))

    # 9. Meta description
    no_desc = [k for k, p in content_pages.items() if not p.meta.get("description")]
    dupd = [d for d, c in Counter(p.meta.get("description") for p in content_pages.values() if p.meta.get("description")).items() if c > 1]
    odd = [k for k, p in content_pages.items() if p.meta.get("description") and not 50 <= len(p.meta["description"]) <= 160]
    ev = ([f"없음: {short(no_desc)}"] if no_desc else []) + ([f"중복 설명 {len(dupd)}종"] if dupd else []) + ([f"길이 50~160자 벗어남: {short(odd, 3)}"] if odd else [])
    R.append((9, "페이지별 meta description", "FAIL" if no_desc else ("WARN" if ev else "PASS"), "; ".join(ev) or "모두 있음, 고유, 적정 길이"))

    # 10. Internal links
    inbound, broken, no_out = defaultdict(int), [], []
    for k, p in content_pages.items():
        outs = set()
        for href, _ in p.links:
            r = site.resolve(k, href)
            if not r:
                continue
            path = site.norm(r)
            if path != k:
                outs.add(path)
                if not site.exists(urllib.parse.urlparse(r).path if r.startswith("http") else r):
                    broken.append(f"{k} → {href}")
        for o in outs:
            inbound[o] += 1
        if not outs and len(content_pages) > 1:
            no_out.append(k)
    # thank-you pages are reached by form redirect, not links
    orphans = [k for k in content_pages if k != home_key and not inbound.get(k) and not THANKS_PATH.search(k)]
    ev = ([f"깨진 내부 링크: {short(broken)}"] if broken else []) + ([f"다른 페이지로 링크 없음: {short(no_out)}"] if no_out else []) + ([f"들어오는 링크 없는 고아 페이지: {short(orphans)}"] if orphans else [])
    R.append((10, "관련 페이지 간 내부 링크", "FAIL" if broken else ("WARN" if ev else "PASS"), "; ".join(ev) or "깨진 링크·고아 페이지 없음"))

    # 11. Breadcrumb
    sub = [k for k in content_pages if k != home_key and not THANKS_PATH.search(k)]
    nob = [k for k in sub if not (content_pages[k].breadcrumb_markup or "BreadcrumbList" in ld_types(content_pages[k]))]
    if not sub:
        R.append((11, "브레드크럼", "WARN", "하위 페이지가 없어 해당 없음(원페이지 사이트)"))
    else:
        R.append((11, "브레드크럼", "PASS" if not nob else ("FAIL" if len(nob) == len(sub) else "WARN"),
                  f"하위 페이지 {len(sub)}개 중 {len(sub) - len(nob)}개 있음" + (f"; 없음: {short(nob)}" if nob else "") + " (BreadcrumbList 스키마 병행 권장)"))

    # 12. 404
    st, ev = site.not_found_check()
    R.append((12, "디자인 맞춘 404 페이지", st, ev))

    # 13. Alt text
    no_alt, empty_alt, bad_alt, total = [], 0, [], 0
    for k, p in pages.items():
        for im in p.imgs:
            total += 1
            if not im["has_alt"]:
                no_alt.append(f"{k}:{os.path.basename(im['src'])[:40]}")
            elif not (im["alt"] or "").strip():
                empty_alt += 1
            elif BAD_ALT.search(im["alt"].strip()):
                bad_alt.append(f"\"{im['alt']}\"")
    ev = ([f"alt 없음 {len(no_alt)}개: {short(no_alt, 4)}"] if no_alt else []) + ([f"의미 없는 alt: {short(bad_alt, 4)}"] if bad_alt else []) + ([f"빈 alt(장식용이면 OK) {empty_alt}개"] if empty_alt else [])
    R.append((13, "이미지 alt 텍스트", "FAIL" if no_alt else ("WARN" if ev else "PASS"), "; ".join(ev) or f"이미지 {total}개 모두 alt 있음"))

    # 14. robots.txt
    robots = site.file("robots.txt")
    if robots is None:
        R.append((14, "robots.txt", "FAIL", "없음"))
    else:
        block_all = re.search(r"user-agent:\s*\*\s*\n(?:(?!user-agent).*\n)*?\s*disallow:\s*/\s*$", robots + "\n", re.I | re.M)
        ev = (["`Disallow: /` — 전체 차단! 출시 전 반드시 제거"] if block_all else []) + ([] if re.search(r"^sitemap:", robots, re.I | re.M) else ["Sitemap: 줄 없음(권장)"])
        R.append((14, "robots.txt", "FAIL" if block_all else ("WARN" if ev else "PASS"), "; ".join(ev) or "있음, Sitemap 지정됨"))

    # 15. JSON-LD
    errs = sum(p.jsonld_errors for p in pages.values())
    types = Counter(t for p in content_pages.values() for t in ld_types(p))
    home_ld = bool(home and home.jsonld)
    st = "FAIL" if errs or not types else ("PASS" if home_ld else "WARN")
    R.append((15, "Schema.org JSON-LD", st,
              (f"JSON 파싱 오류 {errs}건; " if errs else "") + (f"타입: {', '.join(f'{t}×{c}' for t, c in types.most_common(6))}" if types else "JSON-LD 없음") + ("" if home_ld or not types else "; 홈에는 없음") + " → Rich Results Test로 최종 확인"))

    # 16. Privacy policy
    priv_pages = [k for k in pages if PRIVACY.search(k)]
    priv_links = {k for k, p in content_pages.items() for h, t in p.links if PRIVACY.search(h + " " + t)}
    st = "PASS" if (priv_pages or priv_links) and len(priv_links) >= max(1, len(content_pages) // 2) else ("WARN" if priv_pages or priv_links else "FAIL")
    R.append((16, "개인정보 처리방침 페이지", st,
              f"페이지: {short(priv_pages, 2) or '없음'}; 링크 있는 페이지 {len(priv_links)}/{len(content_pages)} (푸터 전체 노출 권장)"))

    # 17. sitemap.xml
    sm = site.file("sitemap.xml") or site.file("sitemap-index.xml") or site.file("sitemap_index.xml")
    if sm is None:
        R.append((17, "sitemap.xml", "FAIL", "없음"))
    else:
        try:
            locs = [e.text.strip() for e in ET.fromstring(sm.encode()).iter() if e.tag.endswith("loc") and e.text]
            rel = [l for l in locs if not l.startswith("http")]
            R.append((17, "sitemap.xml", "WARN" if rel or not locs else "PASS",
                      f"URL {len(locs)}개" + (f"; 절대 URL 아님: {short(rel, 2)}" if rel else "") + (f" (HTML 페이지 {len(content_pages)}개와 비교)" if locs else "")))
        except ET.ParseError as e:
            R.append((17, "sitemap.xml", "FAIL", f"XML 파싱 오류: {e}"))

    # 18. Favicon
    icon_pages = [k for k, p in pages.items() if p.icons]
    ico = site.file("favicon.ico") is not None if isinstance(site, LocalSite) else site.fetch(site.origin + "/favicon.ico", "HEAD")[0] == 200
    st = "PASS" if icon_pages or ico else "FAIL"
    R.append((18, "파비콘", st, f"<link rel=icon> {len(icon_pages)}/{len(pages)} 페이지; /favicon.ico {'있음' if ico else '없음'} (apple-touch-icon 180×180도 권장)"))

    # 19. Image optimization
    legacy, eager, big = [], 0, []
    for k, p in pages.items():
        for i, im in enumerate(p.imgs):
            if RASTER.search(im["src"]) and not im["modern"]:
                legacy.append(os.path.basename(im["src"].split("?")[0])[:40])
            if i > 0 and im["loading"] != "lazy":
                eager += 1  # first image is likely the LCP hero; it should NOT be lazy
            size = site.image_size(k, im["src"])
            if size and size > 200_000:
                big.append(f"{os.path.basename(im['src'])} {size // 1024}KB")
    ev = ([f"WebP/AVIF 아닌 이미지 {len(legacy)}개: {short(legacy, 4)}"] if legacy else []) + ([f"loading=lazy 없는 이미지(첫 이미지 제외) {eager}개"] if eager else []) + ([f"200KB 초과: {short(big, 4)}"] if big else [])
    R.append((19, "이미지 최적화·로딩 속도", "WARN" if ev else "PASS", ("; ".join(ev) or "정적 검사 통과") + " → 실제 속도는 Lighthouse/PageSpeed Insights로 확인(LCP<2.5s 목표)"))

    # 20. canonical / noindex
    cp = {k: p for k, p in content_pages.items() if not THANKS_PATH.search(k)}  # noindex is right on thank-you/404
    noidx = [k for k, p in cp.items() if re.search(r"noindex|\bnone\b", p.meta.get("robots", "") + " " + p.meta.get("googlebot", "") + " " + p.headers.get("x-robots-tag", ""), re.I)]
    cans = {k: p.canonical for k, p in cp.items() if p.canonical}
    no_can = [k for k, p in cp.items() if not p.canonical]
    rel_can = [k for k, c in cans.items() if not re.match(r"^https?://", c)]
    ref = site.origin.split("://")[-1] if isinstance(site, RemoteSite) else (Counter(urllib.parse.urlparse(c).netloc for c in cans.values()).most_common(1) or [("",)])[0][0]
    other = [k for k, c in cans.items() if k not in rel_can and urllib.parse.urlparse(c).netloc.removeprefix("www.") != ref.removeprefix("www.")]
    same = len(cans) > 1 and len({c.split("#")[0].rstrip("/") for c in cans.values()}) == 1
    bad = (["noindex(색인 제외): " + short(noidx)] if noidx else []) + (["모든 페이지 canonical이 하나로 — 나머지 페이지가 색인에서 빠짐"] if same else [])
    warn = ([f"canonical 없음: {short(no_can)}"] if no_can else []) + ([f"상대 경로 canonical: {short(rel_can)}"] if rel_can else []) + ([f"다른 호스트로 canonical: {short(other)}"] if other else [])
    R.append((20, "canonical·noindex", "FAIL" if bad else ("WARN" if warn else "PASS"),
              "; ".join(bad + warn) or f"{len(cp)}개 페이지 noindex 없음, canonical 정상 (감사·404 페이지 제외)"))

    # 21. form validation / spam / consent
    def is_search(f):
        return f["search"] or (bool(f["text_inputs"]) and all(t == "search" or n in SEARCH_NAMES for t, n in f["text_inputs"]))
    fl = [(k, f) for k, p in pages.items() for f in p.form_info if not is_search(f)]
    if not fl:
        R.append((21, "폼 검증·스팸 방지·동의", "WARN", "폼 없음(외부 폼·JS 렌더링이면 MANUAL)"))
    else:
        no_consent = [k for k, f in fl if not (f["consent_box"] and CONSENT.search(" ".join(f["text"])))]
        no_req = [k for k, f in fl if not f["required"]]
        captcha = any(p.captcha for p in pages.values() if p.form_info)
        no_spam = [] if captcha else [k for k, f in fl if not f["honeypot"]]
        err_ui = any(p.err_ui for p in pages.values() if p.form_info)
        ev = ([f"동의 체크박스·문구 없음(개인정보보호법상 수집·이용 동의 필요): {short(no_consent)}"] if no_consent else []) \
            + ([f"required 필드 없음: {short(no_req)}"] if no_req else []) \
            + ([f"허니팟·캡차 없음: {short(no_spam)}"] if no_spam else []) \
            + ([] if err_ui else ["오류 UI(role=alert/aria-live/aria-describedby) 정적 감지 안 됨 — 오류 메시지는 빈 값 제출로 브라우저에서 확인"])
        R.append((21, "폼 검증·스팸 방지·동의", "FAIL" if no_consent else ("WARN" if no_req or no_spam else "PASS"),
                  "; ".join(ev) or f"폼 {len(fl)}개 모두 required·동의·스팸 방지 있음"))

    # 22. HTTPS / redirects (URL mode only)
    if not isinstance(site, RemoteSite):
        R.append((22, "HTTPS·리다이렉트", "MANUAL", "배포 후 URL 모드로 확인"))
    else:
        u = urllib.parse.urlparse(site.base)
        bad, warn = [], []
        hops, _ = chain(site.base)
        final_host = urllib.parse.urlparse(hops[-1]).netloc
        if u.scheme != "https":
            bad.append("시작 URL이 https 아님")
        else:
            h, hst = chain(f"http://{u.netloc}/")
            if hst == 0:
                warn.append("http:// 접속 불가 — 80포트 닫힘이면 정상일 수 있음")
            elif 300 <= hst < 400 and len(h) <= 10:
                bad.append(f"Location 없는 리다이렉트(HTTP {hst}): {' → '.join(h)}")
            elif 300 <= hst < 400:
                bad.append(f"리다이렉트가 10단계 넘게 이어짐(루프 의심): {' → '.join(h[:4])} …")
            elif not h[-1].startswith("https://"):
                bad.append(f"http:// 접속이 https로 끝나지 않음: {' → '.join(h)}")
            elif len(h) - 1 > 2:
                warn.append(f"리다이렉트 {len(h) - 1}단계: {' → '.join(h)}")
        host = u.hostname or ""
        if re.match(r"^[\d.:]+$|^localhost$", host):
            warn.append("IP/localhost라 www 대체 호스트 검사 생략")
        elif host.startswith("www.") or host.count(".") == 1 or (host.count(".") == 2 and host.split(".", 1)[1] in TWO_PART_TLD):  # other subdomains: skip
            alt = host[4:] if host.startswith("www.") else "www." + host
            ah, st = chain(f"{u.scheme}://{u.netloc.lower().replace(host, alt, 1)}/")
            if st == 0 and len(ah) == 1:
                warn.append(f"{alt} 접속 불가 — www 버전 DNS 없음 — 의도한 것인지 확인")
            elif urllib.parse.urlparse(ah[-1]).netloc != final_host:
                warn.append(f"www/non-www 통일 안 됨: {alt} → {urllib.parse.urlparse(ah[-1]).netloc} (기준 {final_host})")
        R.append((22, "HTTPS·리다이렉트", "FAIL" if bad else ("WARN" if warn else "PASS"), "; ".join(bad + warn) or f"http→https 정상, www 통일됨 ({final_host})"))

    # 23. basic meta
    no_lang = [k for k, p in pages.items() if not p.lang]
    odd_lang = [k for k, p in pages.items() if p.lang and not p.lang.lower().startswith("ko")]
    no_vp = [k for k, p in pages.items() if not p.meta.get("viewport")]
    no_tc = [k for k, p in pages.items() if not p.meta.get("theme-color")]
    bad = ([f"<html lang> 없음: {short(no_lang)}"] if no_lang else []) + ([f"viewport 없음(모바일 깨짐): {short(no_vp)}"] if no_vp else [])
    warn = ([f"lang={pages[odd_lang[0]].lang} — 한국어 사이트라면 lang=ko: {short(odd_lang)}"] if odd_lang else []) + ([f"theme-color 없음: {short(no_tc)}"] if no_tc else [])
    R.append((23, "기본 메타(lang·viewport·theme-color)", "FAIL" if bad else ("WARN" if warn else "PASS"), "; ".join(bad + warn) or f"{len(pages)}개 페이지 모두 있음"))

    # 24. mixed content
    mixed = {k: p.mixed for k, p in pages.items() if p.mixed}
    og_http = [k for k, p in pages.items() if p.meta.get("og:image", "").lower().startswith("http://")]
    urls = [x for v in mixed.values() for x in v] + CSS_HTTP.findall(site.css)
    if site.css and CSS_HTTP.search(site.css):
        mixed["(외부 CSS)"] = []
    if mixed and isinstance(site, RemoteSite) and not site.origin.startswith("https"):
        st, ev = "WARN", f"http:// 리소스 {len(urls)}개: {short(urls, 3)} — 시작 URL이 http라 차단 여부 판정 보류(22번 참조)"
    elif mixed:
        st = "FAIL"
        ev = f"http:// 리소스 {len(urls)}개({len(mixed)}곳): {short(urls, 3)}" + (" — https 배포 시 차단됨" if isinstance(site, LocalSite) else " — 브라우저가 차단")
    else:
        st, ev = "PASS", "img/script/css/iframe/media에 http:// 리소스 없음"
    if og_http:
        ev += f"; og:image가 http://: {short(og_http)}"
        st = "WARN" if st == "PASS" else st
    R.append((24, "mixed content", st, ev))
    return R


ICON = {"PASS": "✅", "FAIL": "❌", "WARN": "⚠️", "MANUAL": "👀"}


def report(target, site, results):
    c = Counter(r[2] for r in results)
    out = [f"# 출시 전 점검: {target}", "",
           f"페이지 {len(site.pages)}개 검사 · ✅ {c['PASS']} · ❌ {c['FAIL']} · ⚠️ {c['WARN']} · 👀 {c['MANUAL']}", "",
           "| # | 항목 | 결과 | 근거 |", "|---|---|---|---|"]
    for no, title, st, ev in results:
        cell = ev.replace("|", "\\|")
        out.append(f"| {no} | {title} | {ICON[st]} {st} | {cell} |")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target", help="built site directory or http(s) URL")
    ap.add_argument("--max-pages", type=int, default=40)
    ap.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    a = ap.parse_args()
    if re.match(r"^https?://", a.target):
        site = RemoteSite(a.target, a.max_pages)
    elif os.path.isdir(a.target):
        site = LocalSite(a.target)
    else:
        sys.exit(f"not a directory or URL: {a.target}")
    if not site.pages:
        sys.exit(getattr(site, "error", None) or "no HTML pages found — build the site first (dist/out/build) or pass the dev-server URL")
    results = run_checks(site)
    if a.json:
        print(json.dumps([dict(zip(("no", "item", "status", "evidence"), r)) for r in results], ensure_ascii=False, indent=2))
    else:
        print(report(a.target, site, results))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
