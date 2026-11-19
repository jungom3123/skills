"""images/src/<id>.py 차트 스크립트를 Pretendard·한글 설정으로 실행해 images/<id>.png를 만든다.

사용법:
  render_charts.py <book> [--only <id>]

스크립트마다 venv 파이썬을 격리 모드(-I)로 따로 띄워 실행한다(작업 폴더 images/src, 제한 시간
TIMEOUT초). 각 스크립트에는 전역 변수 OUT(PNG 절대 경로 문자열)이 주입된다. 스크립트가 OUT을
저장하지 않고 열린 figure만 남기면 현재 figure를 OUT으로 저장한다. 해상도는 200 dpi.
출력: {"rendered": [id...], "failed": [{"id","error"}]} — 실패가 있으면 종료코드 1,
Pretendard가 없으면 종료코드 2.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import bookfmt

DPI = 200
TIMEOUT = 60

# 자식 프로세스에서 실행되는 부트스트랩. argv: <src> <out> <dpi> <font>...
# 스크립트의 print는 stderr로 돌리고, 결과 JSON 한 줄만 stdout 마지막 줄에 쓴다.
BOOTSTRAP = r'''
import contextlib, json, runpy, sys, traceback
from pathlib import Path
for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(encoding="utf-8", errors="replace")
src, out, dpi, fonts = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4:]
import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager, rcParams
for path in fonts:
    font_manager.fontManager.addfont(path)
rcParams["font.family"] = "Pretendard"
rcParams["axes.unicode_minus"] = False
rcParams["savefig.dpi"] = dpi
rcParams["figure.dpi"] = 100
import matplotlib.pyplot as plt

def stamp():
    p = Path(out)
    return p.stat().st_mtime_ns if p.exists() else None

before, result = stamp(), {}
try:
    with contextlib.redirect_stdout(sys.stderr):
        runpy.run_path(src, init_globals={"OUT": out}, run_name="__main__")
        if stamp() in (None, before) and plt.get_fignums():
            plt.gcf().savefig(out, dpi=dpi)
except SystemExit as e:
    result["error"] = f"스크립트가 종료했습니다: {e.code}"
except BaseException as e:
    traceback.print_exc()
    tb = traceback.extract_tb(e.__traceback__)
    where = next((f"{Path(f.filename).name}:{f.lineno}" for f in reversed(tb) if f.filename == src), "")
    result["error"] = f"{type(e).__name__}: {e}" + (f" ({where})" if where else "")
print(json.dumps(result))
'''


def render_one(src, out, fonts):
    def stamp():
        return out.stat().st_mtime_ns if out.exists() else None

    before = stamp()
    command = [sys.executable, "-I", "-c", BOOTSTRAP, str(src), str(out), str(DPI), *map(str, fonts)]
    try:
        proc = subprocess.run(command, cwd=str(src.parent), capture_output=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return f"시간 초과: {TIMEOUT}초 안에 끝나지 않아 중단했습니다"
    stderr = proc.stderr.decode("utf-8", "replace")
    sys.stderr.write(stderr)
    lines = proc.stdout.decode("utf-8", "replace").strip().splitlines()
    try:
        error = json.loads(lines[-1]).get("error") if lines else None
    except (json.JSONDecodeError, AttributeError):
        error = None
    if error:
        return error
    if proc.returncode != 0 or not lines:
        tail = next((line.strip() for line in reversed(stderr.splitlines()) if line.strip()), "")
        return f"스크립트 실행 실패(종료 코드 {proc.returncode})" + (f": {tail}" if tail else "")
    if stamp() in (None, before):
        return "OUT 경로에 PNG가 만들어지지 않았습니다(fig.savefig(OUT) 필요)"
    return None


def run(book, only=None):
    fonts = bookfmt.find_pretendard()
    if not fonts:
        return 2, {"ok": False, "errors": ["Pretendard 폰트를 찾을 수 없습니다. Pretendard를 설치한 뒤 다시 실행하세요"]}
    src_dir = book / "images" / "src"
    if only:
        targets = [(only, src_dir / f"{only}.py")]
    else:
        targets = [(p.stem, p) for p in sorted(src_dir.glob("*.py"))] if src_dir.is_dir() else []
    rendered, failed = [], []
    for image_id, src in targets:
        if not bookfmt.MARKER_ID_RE.match(image_id):
            failed.append({"id": image_id, "error": "이미지 ID 형식 오류(NN-SS-n)"})
            continue
        if not src.is_file():
            failed.append({"id": image_id, "error": f"스크립트가 없습니다: images/src/{image_id}.py"})
            continue
        error = render_one(src.resolve(), (book / "images" / f"{image_id}.png").resolve(), fonts)
        if error:
            failed.append({"id": image_id, "error": error})
        else:
            rendered.append(image_id)
    return (1 if failed else 0), {"rendered": rendered, "failed": failed}


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise bookfmt.UsageError(message)


def main(argv=None):
    bookfmt.setup_stdout()
    parser = _Parser(prog="render_charts.py")
    parser.add_argument("book")
    parser.add_argument("--only")
    try:
        args = parser.parse_args(argv)
        code, data = run(bookfmt.book_dir(args.book), args.only)
    except bookfmt.UsageError as e:
        bookfmt.emit({"ok": False, "errors": [str(e)]})
        return 2
    except Exception as e:
        return bookfmt.internal_error(e)
    bookfmt.emit(data)
    return code


if __name__ == "__main__":
    sys.exit(main())
