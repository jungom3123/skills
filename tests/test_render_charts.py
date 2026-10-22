import json

import pytest

import bookfmt
from conftest import run_cli, write

pytestmark = pytest.mark.skipif(not bookfmt.find_pretendard(), reason="Pretendard 폰트가 설치되어 있지 않음")

KOREAN_SCRIPT = """
import json
import matplotlib.pyplot as plt
from matplotlib import font_manager, rcParams
fig, ax = plt.subplots(figsize=(4, 3))
ax.bar(["가", "나"], [3, -1])
title = ax.set_title("한글 제목 테스트")
fig.savefig(OUT)
with open(OUT + ".json", "w", encoding="utf-8") as f:
    json.dump({
        "font": font_manager.findfont(title.get_fontproperties(), fallback_to_default=False),
        "family": list(rcParams["font.family"]),
        "unicode_minus": rcParams["axes.unicode_minus"],
    }, f)
"""


def test_render_fixture_chart(book):
    code, data = run_cli("render_charts.py", book)
    assert code == 0, data
    assert data == {"rendered": ["01-02-1"], "failed": []}
    from PIL import Image

    with Image.open(book / "images" / "01-02-1.png") as im:
        assert im.format == "PNG"
        assert round(im.info["dpi"][0]) == 200
        assert im.size == (1600, 900)


def test_korean_label_uses_pretendard(book):
    write(book / "images" / "src" / "01-01-1.py", KOREAN_SCRIPT)
    code, data = run_cli("render_charts.py", book, "--only", "01-01-1")
    assert code == 0, data
    assert data["rendered"] == ["01-01-1"]
    info = json.loads((book / "images" / "01-01-1.png.json").read_text(encoding="utf-8"))
    assert "pretendard" in info["font"].lower()
    assert info["family"] == ["Pretendard"]
    assert info["unicode_minus"] is False
    assert not (book / "images" / "01-02-1.png").exists()  # --only는 다른 그림을 건드리지 않음


def test_failed_script_reported(book):
    write(book / "images" / "src" / "01-01-1.py", "raise RuntimeError('일부러 실패')\n")
    code, data = run_cli("render_charts.py", book)
    assert code == 1
    assert data["rendered"] == ["01-02-1"]
    assert len(data["failed"]) == 1
    assert data["failed"][0]["id"] == "01-01-1" and "일부러 실패" in data["failed"][0]["error"]


def test_only_missing_source(book):
    code, data = run_cli("render_charts.py", book, "--only", "09-09-1")
    assert code == 1 and data["failed"][0]["id"] == "09-09-1"


def test_figure_saved_when_script_forgets(book):
    write(book / "images" / "src" / "01-01-1.py",
          "import matplotlib.pyplot as plt\nprint('스크립트 출력은 JSON을 깨지 않음')\n"
          "plt.plot([1, 2], [3, 4])\nplt.title('저장 안 함')\n")
    code, data = run_cli("render_charts.py", book, "--only", "01-01-1")
    assert code == 0, data
    assert (book / "images" / "01-01-1.png").stat().st_size > 0


def test_missing_font_exits_2(book, monkeypatch, capsys):
    import render_charts

    monkeypatch.setattr(render_charts.bookfmt, "find_pretendard", lambda: [])
    code = render_charts.main([str(book)])
    out = json.loads(capsys.readouterr().out)
    assert code == 2 and "Pretendard" in out["errors"][0]
    assert not (book / "images" / "01-02-1.png").exists()


# ---------- 별도 프로세스·격리 (I4) ----------

def test_only_rejects_path_traversal(book):
    write(book / "x.py", "raise SystemExit('실행되면 안 됨')\n")
    code, data = run_cli("render_charts.py", book, "--only", "../x")
    assert code == 1 and data["rendered"] == []
    assert data["failed"][0]["id"] == "../x" and "형식" in data["failed"][0]["error"]
    assert not (book / "x.png").exists()


def test_script_runs_in_isolated_subprocess(book):
    import os

    write(book / "images" / "src" / "helper_mod.py", "VALUE = 1\n")
    write(book / "images" / "src" / "01-01-1.py", (
        "import json, os, sys\n"
        "import matplotlib.pyplot as plt\n"
        "try:\n"
        "    import helper_mod\n"
        "    planted = True\n"
        "except ImportError:\n"
        "    planted = False\n"
        "info = {'pid': os.getpid(), 'cwd': os.getcwd(), 'isolated': sys.flags.isolated, 'planted': planted}\n"
        "with open(OUT + '.json', 'w', encoding='utf-8') as f:\n"
        "    json.dump(info, f)\n"
        "plt.plot([1, 2])\n"
        "plt.savefig(OUT)\n"
    ))
    code, data = run_cli("render_charts.py", book, "--only", "01-01-1")
    assert code == 0, data
    info = json.loads((book / "images" / "01-01-1.png.json").read_text(encoding="utf-8"))
    assert info["pid"] != os.getpid()
    assert os.path.samefile(info["cwd"], book / "images" / "src")
    assert info["isolated"] == 1
    assert info["planted"] is False  # images/src의 다른 파일을 모듈로 불러오지 못함


def test_existing_png_kept_on_failure(book):
    from conftest import make_png

    png = make_png(book / "images" / "01-01-1.png")
    before = png.read_bytes()
    write(book / "images" / "src" / "01-01-1.py", "raise RuntimeError('실패')\n")
    code, data = run_cli("render_charts.py", book, "--only", "01-01-1")
    assert code == 1 and "실패" in data["failed"][0]["error"]
    assert png.read_bytes() == before


def test_timeout_kills_script(book, monkeypatch, capsys):
    import render_charts

    monkeypatch.setattr(render_charts, "TIMEOUT", 3)
    write(book / "images" / "src" / "01-01-1.py", "import time\ntime.sleep(60)\n")
    code = render_charts.main([str(book), "--only", "01-01-1"])
    out = json.loads(capsys.readouterr().out)
    assert code == 1
    assert out["failed"][0]["id"] == "01-01-1" and "시간" in out["failed"][0]["error"]


def test_unexpected_error_is_json_exit_2(book, monkeypatch, capsys):
    import render_charts

    def boom(*args, **kwargs):
        raise KeyError("x")

    monkeypatch.setattr(render_charts, "run", boom)
    code = render_charts.main([str(book)])
    out = json.loads(capsys.readouterr().out)
    assert code == 2 and out["reason"] == "internal" and out["errors"][0].startswith("예상치 못한 오류")
