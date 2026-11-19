import json
import os
import shutil
import tempfile
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "plugins" / "ebook-study" / "scripts"
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "sample-book"

if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))


@pytest.fixture
def book(tmp_path):
    """sample-book의 임시 복사본. 테스트는 원본 fixture에 절대 쓰지 않는다."""
    dest = tmp_path / "sample-book"
    shutil.copytree(FIXTURE, dest)
    return dest


def run_cli(script, *args, cwd=None):
    """스크립트를 별도 프로세스로 실행하고 (종료코드, JSON 출력)을 돌려준다.

    cwd를 저장소 밖으로, 콘솔 인코딩을 cp949로 두어 cwd 비의존성과 UTF-8 출력 강제를 함께 확인한다.
    """
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS / script), *map(str, args)],
        capture_output=True,
        cwd=cwd or tempfile.gettempdir(),
        env={**os.environ, "PYTHONIOENCODING": "cp949"},
    )
    out = proc.stdout.decode("utf-8")
    try:
        data = json.loads(out) if out.strip() else None
    except json.JSONDecodeError:
        raise AssertionError(f"JSON이 아닌 출력: {out!r} / stderr: {proc.stderr.decode('utf-8', 'replace')}")
    return proc.returncode, data


def make_png(path, size=(160, 90), color=(43, 108, 176)):
    from PIL import Image

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", size, color).save(path)
    return path


def write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path
