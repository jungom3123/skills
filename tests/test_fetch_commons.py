import io
import json

import pytest

import fetch_commons
from conftest import run_cli


@pytest.mark.parametrize("short", [
    "Public domain", "PD-US", "PD-old-70", "PD", "CC0", "CC0 1.0",
    "CC BY 4.0", "CC BY 2.5", "CC BY-SA 3.0", "CC BY-SA 2.0 de", "cc by-sa 4.0",
])
def test_license_allowed(short):
    assert fetch_commons.license_allowed(short) is True


@pytest.mark.parametrize("short", [
    "CC BY-NC 4.0", "CC BY-ND 2.0", "CC BY-NC-SA 3.0", "CC BY-NC-ND 4.0", "GFDL",
    "Fair use", "Attribution", "Copyrighted", "", None, "CC BY-SA", "PDF",
])
def test_license_rejected(short):
    assert fetch_commons.license_allowed(short) is False


@pytest.mark.parametrize("code,ok", [("cc-by-sa-4.0", True), ("cc-by-4.0", True), ("cc0", True), ("pd", True),
                                     ("cc-by-nc-4.0", False), ("gfdl", False), (None, False)])
def test_license_code_fallback(code, ok):
    assert fetch_commons.license_allowed("", code) is ok


def test_strip_html():
    assert fetch_commons.strip_html('<a href="//x">홍길동</a> &amp;\n <span class="a">Kim</span>') == "홍길동 & Kim"
    assert fetch_commons.strip_html(None) == ""


def page(title, short, artist="<b>작가</b>", index=1, code=None):
    meta = {"LicenseShortName": {"value": short}, "Artist": {"value": artist}}
    if code:
        meta["License"] = {"value": code}
    return {
        "title": title, "index": index,
        "imageinfo": [{
            "url": "https://upload.wikimedia.org/a/orig.jpg",
            "thumburl": "https://upload.wikimedia.org/a/1600px-orig.jpg",
            "descriptionurl": "https://commons.wikimedia.org/wiki/" + title.replace(" ", "_"),
            "extmetadata": meta,
        }],
    }


RESPONSE = {"query": {"pages": [
    page("File:B.jpg", "CC BY-NC 4.0", index=2),
    page("File:A.jpg", "CC BY-SA 4.0", index=1),
]}}


def test_entries_from_response_sorted_and_flagged():
    entries = fetch_commons.entries(RESPONSE)
    assert entries == [
        {"title": "File:A.jpg", "license": "CC BY-SA 4.0", "author": "작가",
         "url": "https://upload.wikimedia.org/a/1600px-orig.jpg",
         "descriptionurl": "https://commons.wikimedia.org/wiki/File:A.jpg", "allowed": True},
        {"title": "File:B.jpg", "license": "CC BY-NC 4.0", "author": "작가",
         "url": "https://upload.wikimedia.org/a/1600px-orig.jpg",
         "descriptionurl": "https://commons.wikimedia.org/wiki/File:B.jpg", "allowed": False},
    ]


def test_search_params(monkeypatch, capsys):
    seen = {}

    def fake_api(params):
        seen.update(params)
        return RESPONSE

    monkeypatch.setattr(fetch_commons, "api_get", fake_api)
    code = fetch_commons.main(["search", "경복궁", "--limit", "5"])
    assert code == 0
    out = json.loads(capsys.readouterr().out)
    assert [e["title"] for e in out] == ["File:A.jpg", "File:B.jpg"]
    assert seen["generator"] == "search" and seen["gsrnamespace"] == "6" and seen["gsrlimit"] == "5"
    assert seen["gsrsearch"] == "경복궁" and seen["iiurlwidth"] == "1600"
    assert seen["prop"] == "imageinfo" and seen["iiprop"] == "url|extmetadata"


def png_bytes():
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (8, 8), (1, 2, 3)).save(buf, "PNG")
    return buf.getvalue()


def test_get_allowed_downloads(book, monkeypatch, capsys):
    resp = {"query": {"pages": [page("File:A.png", "CC BY-SA 4.0", artist='<a href="x">작가 A</a>')]}}
    resp["query"]["pages"][0]["imageinfo"][0]["thumburl"] = "https://upload.wikimedia.org/a/1600px-A.png"
    monkeypatch.setattr(fetch_commons, "api_get", lambda params: resp)
    monkeypatch.setattr(fetch_commons, "download", lambda url: png_bytes())
    code = fetch_commons.main(["get", str(book), "File:A.png", "--id", "01-03-1"])
    out = json.loads(capsys.readouterr().out)
    assert code == 0, out
    assert out == {"path": "images/01-03-1.png", "license": "CC BY-SA 4.0", "author": "작가 A",
                   "source_url": "https://commons.wikimedia.org/wiki/File:A.png"}
    assert (book / "images" / "01-03-1.png").read_bytes() == png_bytes()


def test_get_disallowed_license_exit_3_no_file(book, monkeypatch, capsys):
    resp = {"query": {"pages": [page("File:N.jpg", "CC BY-NC 4.0")]}}
    monkeypatch.setattr(fetch_commons, "api_get", lambda params: resp)
    called = []
    monkeypatch.setattr(fetch_commons, "download", lambda url: called.append(url) or b"x")
    code = fetch_commons.main(["get", str(book), "File:N.jpg", "--id", "01-03-1"])
    out = json.loads(capsys.readouterr().out)
    assert code == 3 and out["errors"] and out["license"] == "CC BY-NC 4.0"
    assert out["ok"] is False and out["reason"] == "license"
    assert called == []
    assert not list((book / "images").glob("01-03-1.*"))


@pytest.mark.parametrize("short", ["CC BY 4.0", "CC BY-SA 3.0"])
def test_get_cc_by_without_author_exit_3(book, monkeypatch, capsys, short):
    resp = {"query": {"pages": [page("File:N.jpg", short, artist="  ")]}}
    monkeypatch.setattr(fetch_commons, "api_get", lambda params: resp)
    called = []
    monkeypatch.setattr(fetch_commons, "download", lambda url: called.append(url) or b"x")
    code = fetch_commons.main(["get", str(book), "File:N.jpg", "--id", "01-03-1"])
    out = json.loads(capsys.readouterr().out)
    assert code == 3 and out["reason"] == "license" and any("작성자" in e for e in out["errors"])
    assert called == []


def test_get_public_domain_without_author_ok(book, monkeypatch, capsys):
    resp = {"query": {"pages": [page("File:P.png", "Public domain", artist="")]}}
    resp["query"]["pages"][0]["imageinfo"][0]["thumburl"] = "https://upload.wikimedia.org/a/1600px-P.png"
    monkeypatch.setattr(fetch_commons, "api_get", lambda params: resp)
    monkeypatch.setattr(fetch_commons, "download", lambda url: png_bytes())
    code = fetch_commons.main(["get", str(book), "File:P.png", "--id", "01-03-1"])
    out = json.loads(capsys.readouterr().out)
    assert code == 0, out
    assert out["author"] == ""


def test_get_not_found_exit_1(book, monkeypatch, capsys):
    monkeypatch.setattr(fetch_commons, "api_get", lambda params: {"query": {"pages": [{"title": "File:X.jpg", "missing": True}]}})
    code = fetch_commons.main(["get", str(book), "File:X.jpg", "--id", "01-03-1"])
    out = json.loads(capsys.readouterr().out)
    assert code == 1 and out["reason"] == "not_found"


@pytest.mark.parametrize("url,reason", [
    ("https://upload.wikimedia.org/a/A.svg", "format"),
    ("https://upload.wikimedia.org/a/A.webp", "format"),
    ("https://evil.example.org/a/A.jpg", "host"),
    ("http://upload.wikimedia.org/a/A.jpg", "host"),
    ("https://commons.wikimedia.org/a/A.jpg", "host"),
])
def test_get_bad_url_exit_1(book, monkeypatch, capsys, url, reason):
    resp = {"query": {"pages": [page("File:A.jpg", "CC0")]}}
    resp["query"]["pages"][0]["imageinfo"][0]["thumburl"] = url
    monkeypatch.setattr(fetch_commons, "api_get", lambda params: resp)
    called = []
    monkeypatch.setattr(fetch_commons, "download", lambda u: called.append(u) or png_bytes())
    code = fetch_commons.main(["get", str(book), "File:A.jpg", "--id", "01-03-1"])
    out = json.loads(capsys.readouterr().out)
    assert code == 1 and out["reason"] == reason, out
    assert called == []


class FakeResponse:
    def __init__(self, url, body, length=None):
        self.url, self.body = url, body
        self.headers = {"Content-Length": str(length)} if length is not None else {}

    def geturl(self):
        return self.url

    def read(self, amt=None):
        return self.body if amt is None else self.body[:amt]

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def get_with_response(book, monkeypatch, capsys, response):
    resp = {"query": {"pages": [page("File:A.png", "CC0")]}}
    resp["query"]["pages"][0]["imageinfo"][0]["thumburl"] = "https://upload.wikimedia.org/a/1600px-A.png"
    monkeypatch.setattr(fetch_commons, "api_get", lambda params: resp)
    monkeypatch.setattr(fetch_commons.urllib.request, "urlopen", lambda request, timeout=None: response)
    code = fetch_commons.main(["get", str(book), "File:A.png", "--id", "01-03-1"])
    return code, json.loads(capsys.readouterr().out)


def test_download_rejects_redirect_to_other_host(book, monkeypatch, capsys):
    code, out = get_with_response(book, monkeypatch, capsys, FakeResponse("https://evil.example.org/A.png", png_bytes()))
    assert code == 1 and out["reason"] == "host", out
    assert not list((book / "images").glob("01-03-1*"))


@pytest.mark.parametrize("declared", [True, False])
def test_download_size_cap(book, monkeypatch, capsys, declared):
    monkeypatch.setattr(fetch_commons, "MAX_BYTES", 100)
    body = b"x" * 101
    response = FakeResponse("https://upload.wikimedia.org/a/1600px-A.png", body, len(body) if declared else None)
    code, out = get_with_response(book, monkeypatch, capsys, response)
    assert code == 1 and out["reason"] == "size", out
    assert not list((book / "images").glob("01-03-1*"))


def test_download_ok_through_urlopen(book, monkeypatch, capsys):
    response = FakeResponse("https://upload.wikimedia.org/a/1600px-A.png", png_bytes(), len(png_bytes()))
    code, out = get_with_response(book, monkeypatch, capsys, response)
    assert code == 0, out
    assert (book / "images" / "01-03-1.png").read_bytes() == png_bytes()


def test_network_error_exit_2(book, monkeypatch, capsys):
    import urllib.error

    def fail(params):
        raise urllib.error.URLError("연결 실패")

    monkeypatch.setattr(fetch_commons, "api_get", fail)
    code = fetch_commons.main(["get", str(book), "File:A.jpg", "--id", "01-03-1"])
    out = json.loads(capsys.readouterr().out)
    assert code == 2 and out["reason"] == "network"


def test_unexpected_error_exit_2_internal(book, monkeypatch, capsys):
    def boom(params):
        raise KeyError("x")

    monkeypatch.setattr(fetch_commons, "api_get", boom)
    code = fetch_commons.main(["search", "x"])
    out = json.loads(capsys.readouterr().out)
    assert code == 2 and out["reason"] == "internal" and out["errors"][0].startswith("예상치 못한 오류")


def test_get_rejects_bad_id(book):
    code, data = run_cli("fetch_commons.py", "get", book, "File:A.jpg", "--id", "../../evil")
    assert code == 2 and data["errors"] and data["reason"] == "usage"


def test_usage_error():
    code, data = run_cli("fetch_commons.py")
    assert code == 2 and data["reason"] == "usage"


# ---------- 실제 네트워크 (기본 제외: pytest -m network) ----------

@pytest.mark.network
def test_network_search_and_get(book):
    code, data = run_cli("fetch_commons.py", "search", "Gyeongbokgung", "--limit", "5")
    assert code == 0 and data, data
    for e in data:
        assert set(e) == {"title", "license", "author", "url", "descriptionurl", "allowed"}
        assert e["title"].startswith("File:")
    allowed = [e for e in data if e["allowed"]]
    assert allowed
    code, got = run_cli("fetch_commons.py", "get", book, allowed[0]["title"], "--id", "01-03-1")
    assert code == 0, got
    assert (book / got["path"]).stat().st_size > 0
    assert got["source_url"].startswith("https://commons.wikimedia.org/")


def test_download_accepts_thumb_host(book, monkeypatch, capsys):
    # 실제 Commons는 섬네일을 thumb.wikimedia.org에서 준다(2026-10 확인)
    resp = {"query": {"pages": [page("File:A.png", "CC0")]}}
    url = "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/A.png/1600px-A.png?utm_source=x"
    resp["query"]["pages"][0]["imageinfo"][0]["thumburl"] = url
    monkeypatch.setattr(fetch_commons, "api_get", lambda params: resp)
    monkeypatch.setattr(fetch_commons.urllib.request, "urlopen",
                        lambda request, timeout=None: FakeResponse(url, png_bytes()))
    code = fetch_commons.main(["get", str(book), "File:A.png", "--id", "01-03-1"])
    out = json.loads(capsys.readouterr().out)
    assert code == 0, out
    assert (book / "images" / "01-03-1.png").read_bytes() == png_bytes()
