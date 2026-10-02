"""Render an editable, dependency-free SVG overview from layout primitives."""

from html import escape
from pathlib import Path

W, H = 1560, 1010
parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" style="max-width:100%;height:auto" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">',
    '<title id="title">open-workflow — Master와 함께 일하고 Seed로 학습하는 워크플로우</title>',
    '<desc id="desc">요구 정리 후 구현과 자체 검사, 독립 읽기 전용 코드 검수, 독립 실제 QA, 작성자 문서 확인과 보고로 진행합니다. minor는 작성자 수정과 확인만으로 해결하고 blocking은 새 독립 검수를 받습니다. 기본 기록은 대화이며 JSON은 선택입니다.</desc>',
    '<defs><style>text{font-family:Segoe UI,Malgun Gothic,Apple SD Gothic Neo,sans-serif;fill:#17233b} .muted{fill:#5b6d83} .small{font-size:16px} .label{font-size:19px;font-weight:650}</style>',
    '<marker id="blue" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L8,3 L0,6" fill="#3775d6"/></marker>',
    '<marker id="orange" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L8,3 L0,6" fill="#dc7032"/></marker>',
    '<marker id="purple" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L8,3 L0,6" fill="#8c62c5"/></marker></defs>',
    '<rect width="1560" height="1010" fill="#f7f9fd"/>']


def text(x, y, value, size=19, weight=400, fill="#17233b", anchor="start"):
    parts.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" style="fill:{fill}" text-anchor="{anchor}">{escape(value)}</text>')


def rect(x, y, w, h, fill="white", stroke="#d7e2ef", radius=14):
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}"/>')


def box(x, y, w, h, title, lines=(), fill="white", stroke="#bad2f1"):
    rect(x, y, w, h, fill, stroke)
    text(x + w/2, y+31, title, 20, 650, anchor="middle")
    for i, line in enumerate(lines):
        text(x+w/2, y+58+i*24, line, 16, fill="#5b6d83", anchor="middle")


def arrow(path, color="blue", dashed=False):
    colors = {"blue": "#3775d6", "orange": "#dc7032", "purple": "#8c62c5"}
    dash = ' stroke-dasharray="7 6"' if dashed else ""
    parts.append(f'<path d="{path}" fill="none" stroke="{colors[color]}" stroke-width="3" stroke-linejoin="round"{dash} marker-end="url(#{color})"/>')


text(42, 54, "open-workflow", 32, 750)
text(42, 88, "요구 정리 → 구현 · 자체 검사 → 독립 코드 검수 → 독립 실제 QA → 작성자 확인 · 보고", 19, fill="#5b6d83")
rect(1240, 28, 276, 50, "#e9effc", "#d4def5", 25)
text(1378, 59, "LIGHTWEIGHT · v0.4.0", 16, 650, "#3765b5", "middle")

box(42, 132, 450, 105, "Master: 요구 · 범위 · 수용 기준", ["중요한 질문만 해소 · 기존 권한 재사용", "현재 대화에 요약 · 결정 · 검사 · 열린 문제"], "#edf4ff")
box(557, 132, 450, 105, "구현 담당자: 구현 · 자체 검사", ["배정 경로 · 의존성 · 실패 예산", "실제 실행한 검사와 결과 기록"], "#edf4ff")
box(1072, 132, 444, 105, "독립 Code Reviewer", ["현재 요구 · 구현 · 테스트 검토", "읽기 전용 · 대상 직접 수정 금지"], "#edf4ff")
arrow("M492,184 H551")
arrow("M1007,184 H1066")

box(1072, 302, 444, 108, "minor: 작성자 수정 · 확인", ["의미 보존 오탈자 · 서식 · 주석", "확인 기록으로 해소 · 반복 검수 없음"], "#fff4e9", "#f0c5a7")
arrow("M1380,237 V296", "orange")
text(1389, 277, "minor", 16, fill="#b85b28")

box(557, 302, 450, 108, "blocking: 작성자 수리 · 새 독립 검수", ["동작 · API · 인증 · 데이터 · 배포", "테스트 기대값 · 에이전트 지침 포함"], "#fff4e9", "#f0c5a7")
arrow("M1192,237 V263 H782 V296", "orange")
arrow("M782,302 V243", "orange")
text(910, 279, "blocking / QA 코드 실패", 15, fill="#b85b28")

box(1072, 474, 444, 110, "독립 QA Executor: 실제 시나리오", ["UI 조작 · CLI/API 실행", "기대값 ↔ 실제값 · 실패는 영향 재실행"], "#e7f7f7", "#a9d9db")
arrow("M1294,410 V468")
arrow("M1499,237 V450 H1444 V468")
text(1490, 442, "통과", 15, fill="#3775d6", anchor="end")
arrow("M1072,529 H1037 V356 H1013", "orange")

box(557, 474, 450, 110, "작성자 문서 확인 · Master 보고", ["실제 결과와 관련 문서 대조", "결과 · 검사 · 한계 · 열린 문제"], "#e7f7f7", "#a9d9db")
arrow("M1072,566 H1013")
text(1029, 558, "QA 통과", 14, fill="#3775d6", anchor="middle")
arrow("M267,237 V530 H551")
text(279, 513, "순수 문서만: 작성자 확인", 16, fill="#3775d6")

box(42, 302, 450, 145, "기본 흐름의 기록과 선택", ["대화 / 기존 작업 기록이 기본", "JSON · run 폴더 · hash · snapshot 선택", "기획 · QA 지시 · 문서 독립 승인 불필요"], "#f1ecff", "#d3bfee")
box(42, 637, 450, 107, "Seed: 근거 있는 규칙 후보", ["사용자 채택은 작업 완료와 별도", "공유된 active 규칙만 다음 작업에 적용"], "#f1ecff", "#d3bfee")
arrow("M782,584 V621 H267 V631", "purple", True)
box(557, 637, 450, 107, "검사 유효 범위를 분리", ["일반 문서 변경은 코드/QA 유지", "QA 절차 수정은 해당 시나리오 재실행"], "#edf4ff")
box(1072, 637, 444, 107, "docs_only 범위", ["일반 prose 변경에만 적용", "SKILL/프롬프트 동작 지침은 behavior"], "#edf4ff")

rect(42, 801, 1474, 114, "#eee9fb", "#dfd3f5")
text(65, 841, "권한 부족 즉시 중단 · 반복 실패 / 예산 소진은 합의한 임계값", 24, 750)
text(65, 879, "Master: 접근 변경 · 재계획 · 필요한 사용자 질문 · 보류 → 실제 해소 근거를 남기고 재개", 19)
text(42, 961, "검수자 직접 수정 금지  ·  독립 QA는 자체 테스트와 별도  ·  v2 CLI 선택형 / v1 과거 엄격 검증 보존", 18, 600)
parts.append("</svg>")
target = Path(__file__).resolve().parents[1] / "docs/workflow.svg"
target.write_text("\n".join(parts) + "\n", encoding="utf-8", newline="\n")
print(target)
