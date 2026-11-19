"""Opt-in real Word smoke test. Run in a Windows user session with Word installed.

This does not change execution policy, grant publication approval, or run models.
The output directory must be new. Inspect every resulting page image separately.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/ebook-workflow"))

from workflow.runtime.publishing import freeze_manuscript, publish
from workflow.runtime.contracts import canonical, digest


def powershell_json(command):
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
        check=True, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20,
    )
    return json.loads(result.stdout)


def environment():
    result = powershell_json(
        "$ErrorActionPreference = 'Stop'; "
        "Import-Module (Join-Path $PSHOME 'Modules/Microsoft.PowerShell.Security/Microsoft.PowerShell.Security.psd1') -ErrorAction Stop; "
        "@{ policies = @(Get-ExecutionPolicy -List | Select-Object Scope,ExecutionPolicy); "
        "word_pids = @(Get-Process WINWORD -ErrorAction SilentlyContinue | "
        "Select-Object -ExpandProperty Id) } | ConvertTo-Json -Depth 4 -Compress"
    )
    if {row["Scope"] for row in result["policies"]} != {0, 1, 2, 3, 4}:
        raise AssertionError("Execution policy query did not return all five scopes")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    before = environment()
    script = ROOT / "plugins/ebook-workflow/scripts/render_with_word.ps1"

    from PIL import Image, ImageDraw
    chart = Image.new("RGB", (480, 100), "white")
    drawing = ImageDraw.Draw(chart)
    for index, width in enumerate((110, 220, 330)):
        drawing.rectangle((20, 10 + index * 30, width, 30 + index * 30), fill="#426581")
    chart.save(output / "fixture.png")

    blocks = [
        {"id": "H1", "text": "한글 문서 변환 시험", "heading_level": 1},
        {"id": "B1", "text": "이 자료는 변환 검증용 가상 원고입니다.",
         "links": [{"text": "검증 링크", "url": "https://example.com/"}, {"text": "가상 검증 출처 A", "url": "https://example.com/source-a"}],
         "citations": ["가상 검증 출처 A"],
         "footnotes": ["한글 각주 검증 문구"]},
        {"id": "T1", "text": "표 내용 보존 검사",
         "table": [["항목", "검증 값"], ["전체 Subagent", "8"], ["Writer", "4"]] +
                  [[f"긴 표 항목 {index}", f"보존 확인 {index}"] for index in range(1, 41)]},
        {"id": "I1", "text": "이미지 포함 검사",
         "image": {"relative_path": "fixture.png", "alt": "시험용 막대 세 개", "source": "가상 시험 자료"}},
    ]
    for index in range(12):
        blocks.append({"id": f"P{index}", "text": f"검증 문단 {index + 1}. " +
                       "이 문장은 가상 원고의 한글 줄바꿈과 페이지 흐름을 확인합니다. " * 3})
    blocks[6]["citations"] = ["가상 검증 출처 B"]
    blocks.extend([
        {"id": "H2", "text": "두 번째 장의 확인 사항", "heading_level": 1},
        {"id": "END", "text": "마지막 문단까지 누락 없이 변환되어야 합니다.", "citations": ["가상 검증 출처 A"]},
    ])
    for block in blocks:
        block["content_type"] = "hypothetical_example"
    chapter_ref = {"artifact_id": "WORD-SMOKE-CHAPTER", "version": 1, "content_hash": digest(canonical(blocks))}
    manuscript = {"schema_version": "1.0", "chapter_refs": [chapter_ref], "blocks": blocks, "include_toc": True}
    frozen = freeze_manuscript(manuscript, {"artifact_id": "WORD-SMOKE", "version": 1, "content_hash": digest(canonical(manuscript))})
    rendered = publish(frozen, output / "publication", "word", project_root=output)
    normalized = "".join(rendered["extracted_text"].split())
    for text in ("목차", "검증 링크", "한글 각주 검증 문구", "시험용 막대 세 개", "출처 및 참고자료", "1. 가상 검증 출처 A", "2. 가상 검증 출처 B"):
        if "".join(text.split()) not in normalized:
            raise AssertionError(f"PDF content missing: {text}")

    from pypdf import PdfReader
    used_fonts = {}
    def record_font(text, _cm, _tm, font, _size):
        if text.strip():
            if font is None:
                raise AssertionError("PDF text has an unidentified font")
            used_fonts[id(font)] = font
    for page in PdfReader(rendered["pdf_path"]).pages:
        page.extract_text(visitor_text=record_font)
    pdf_fonts = {}
    for font in used_fonts.values():
        face = str(font["/BaseFont"])
        descendants = font.get("/DescendantFonts")
        descriptor = (descendants[0].get_object() if descendants else font).get("/FontDescriptor")
        descriptor = descriptor.get_object() if descriptor else {}
        streams = [descriptor[key].get_object() for key in ("/FontFile", "/FontFile2", "/FontFile3") if key in descriptor]
        embedded_bytes = sum(len(stream.get_data()) for stream in streams)
        if not face.lstrip("/").split("+")[-1].startswith("Pretendard") or not embedded_bytes:
            raise AssertionError(f"PDF font substituted or not embedded: {face}")
        pdf_fonts[face] = {"font": face, "embedded": True, "embedded_bytes": embedded_bytes}
    if not pdf_fonts:
        raise AssertionError("PDF has no embedded Pretendard fonts")

    failed = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-STA", "-File", str(script),
         "-InputPath", str(output / "does-not-exist.docx"), "-OutputPath", str(output / "invalid.pdf")],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=55,
    )
    (output / "invalid-input.txt").write_text(failed.stdout + failed.stderr, encoding="utf-8")
    if failed.returncode == 0 or (output / "invalid.pdf").exists():
        raise AssertionError("Missing input must fail without creating a PDF")
    after = environment()
    if before["policies"] != after["policies"]:
        raise AssertionError("Execution policy changed")
    new_processes = sorted(set(after["word_pids"]) - set(before["word_pids"]))
    if new_processes:
        raise AssertionError(f"Word processes remained after tests: {new_processes}")

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "kind": "real_word_conversion_smoke", "result": "passed",
        "script_sha256": hashlib.sha256(script.read_bytes()).hexdigest(),
        "renderer": rendered["renderer_details"].strip(),
        "page_count": len(rendered["pages"]), "pdf_hash": rendered["pdf_hash"],
        "docx_hash": rendered["docx_hash"], "pages": rendered["pages"],
        "content_correspondence": rendered["content_correspondence"],
        "extra_text_checks": ["TOC", "link label", "footnote", "image caption"],
        "pdf_fonts": list(pdf_fonts.values()),
        "missing_input_returncode": failed.returncode,
        "new_word_processes": new_processes, "execution_policy_unchanged": True,
        "execution_policies": after["policies"], "visual_status": "pending",
        "limitations": ["Synthetic smoke manuscript, not a completed book.",
                        "Visual inspection and human publication approval are separate."],
    }
    (output / "verification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"result": "passed", "pages": report["page_count"], "output": str(output)}, ensure_ascii=True))


if __name__ == "__main__":
    main()
