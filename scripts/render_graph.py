"""Render an editable, dependency-free SVG overview from layout primitives."""

from html import escape
from pathlib import Path

W, H = 1560, 1110
parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" style="max-width:100%;height:auto" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">',
    '<title id="title">open-workflow — Master와 함께 일하고 Seed로 학습하는 워크플로우</title>',
    '<desc id="desc">요구 청취와 사용자 계획 확인 후 기획 검수, 개발과 코드 검수, 독립 QA, Wiki 검수, 완료 확인으로 진행합니다. 실패는 수정 작업으로 돌아가고 권한 부족과 반복 실패는 Master가 판단합니다. 채택한 Seed 규칙은 다음 작업에 적용합니다.</desc>',
    '<defs><style>text{font-family:Segoe UI,Malgun Gothic,Apple SD Gothic Neo,sans-serif;fill:#17233b} .muted{fill:#5b6d83} .small{font-size:16px} .label{font-size:19px;font-weight:650}</style>',
    '<marker id="blue" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L8,3 L0,6" fill="#3775d6"/></marker>',
    '<marker id="orange" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L8,3 L0,6" fill="#dc7032"/></marker>',
    '<marker id="purple" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L8,3 L0,6" fill="#8c62c5"/></marker></defs>',
    '<rect width="1560" height="1110" fill="#f7f9fd"/>']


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
text(42, 88, "사용자와 대화하는 Master  /  역할과 검수의 분리  /  다음 작업을 개선하는 Seed", 19, fill="#5b6d83")
rect(1220, 28, 296, 50, "#e9effc", "#d4def5", 25)
text(1368, 59, "REUSABLE WORKFLOW · v0.1", 15, 650, "#3765b5", "middle")

top = [(42, "사용자 아이디어", ["목표 · 원하는 결과"]),
       (422, "Master 요구사항 대화", ["모호함이 해소될 때까지 질문"]),
       (802, "계획 제안", ["명세 · 역할 · TODO · QA"]),
       (1182, "사용자 계획 확인", ["합의된 범위와 버전 기록"])]
for x, title, lines in top:
    box(x, 136, 334, 92, title, lines, "#edf4ff")
for x in (376, 756, 1136):
    arrow(f"M{x},182 H{x+40}")
arrow("M580,228 V259 H442 V229", "orange")
text(590, 264, "미해결 질문 → 대화 계속 · 수정 의견 → 계획 보완", 16, fill="#b85b28")
arrow("M1349,228 V296 H180 V344")

lanes = [(42, "01", "기획", "#eaf2ff"), (342, "02", "개발", "#eaf2ff"),
         (642, "03", "독립 QA", "#e7f7f7"), (942, "04", "Wiki", "#e7f7f7"),
         (1242, "05", "완성 · 학습", "#f1ecff")]
for x, num, title, fill in lanes:
    rect(x, 340, 274, 434, fill, fill)
    text(x+20, 380, num, 22, 750, "#3775d6")
    text(x+63, 380, title, 25, 750)

box(56, 410, 246, 132, "기획 검수", ["명세 ↔ TODO ↔ 시나리오", "누락 · 충돌 · 의존성 확인"])
box(56, 613, 246, 112, "계획 확정", ["독립 검수 통과 후", "Master가 작업 배정"])
arrow("M179,542 V607")
text(179, 582, "검수 통과", 15, fill="#3775d6", anchor="middle")

box(356, 410, 246, 86, "개발 담당자", ["TODO 의존 순서대로 구현"])
box(356, 530, 246, 86, "구조 · 문법 · 자동 검사", ["코드와 테스트 증거"])
box(356, 650, 246, 86, "개발 검수", ["TODO ↔ 실제 코드"])
arrow("M479,496 V524")
arrow("M479,616 V644")

box(656, 410, 246, 86, "QA 실행 지시 작성", ["입력 · 행동 · 기대 결과"])
box(656, 530, 246, 86, "QA 지시 검수", ["정상 · 실패 경로 확인"])
box(656, 650, 246, 86, "실제 독립 QA", ["화면 조작 / 명령 · 증거"])
arrow("M779,496 V524")
arrow("M779,616 V644")

box(956, 410, 246, 112, "Wiki 작성", ["변경된 기능과", "관련 문서만 갱신"])
box(956, 610, 246, 112, "Wiki 검수", ["문서 ↔ 코드 · 명세 · QA", "읽기 전용 검수"])
arrow("M1079,522 V604")
text(1079, 573, "독립 검수 요청", 15, fill="#3775d6", anchor="middle")

box(1256, 410, 246, 86, "Seed 규칙 후보", ["문제 · 원인 · 예방 규칙"])
box(1256, 530, 246, 86, "사용자 완료 확인", ["결과 · 근거 · 제약 보고"])
box(1256, 650, 246, 86, "사용자 규칙 채택", ["채택된 규칙만 다음에 적용"], "#eee5ff", "#d3bfee")
arrow("M1379,496 V524")
arrow("M1488,496 V638", "purple", True)

for x in (316, 616, 916, 1216):
    arrow(f"M{x},568 H{x+24}")

arrow("M779,736 V814 H324 V453 H350", "orange")
text(550, 842, "검사 · 개발 검수 · QA 실패 → Master 수정 TODO → 구현 → 재검수 · QA", 18, 600, "#b85b28")

rect(42, 879, 1474, 125, "#eee9fb", "#dfd3f5")
text(65, 917, "막히면 Master 판단", 26, 750)
text(65, 951, "권한 부족: 즉시  /  반복 실패 · 예산 소진: 임계값에서 중단", 18)
text(65, 982, "해결 근거와 재개 단계를 JSON에 남긴 뒤 해당 단계부터 다시 검증", 16, fill="#5b6d83")
for x, title in ((762, "접근 변경"), (943, "재계획"), (1124, "사용자 질문"), (1305, "보류")):
    rect(x, 916, 165, 50, "white", "#c8b5e9", 9)
    text(x+82.5, 948, title, 18, 600, anchor="middle")
arrow("M1379,736 V863 H1537 V113 H580 V129", "purple", True)
text(42, 1050, "검수자는 읽기 전용   ·   에이전트 인계는 JSON   ·   REQ → AC → TODO → 코드 · QA 증거 추적", 18, 600)
text(42, 1080, "파랑: 정상 진행     주황: 수정 · 재검수     보라 점선: Master 판단 · 다음 작업 학습 적용", 16, fill="#5b6d83")
parts.append("</svg>")
target = Path(__file__).resolve().parents[1] / "docs/workflow.svg"
target.write_text("\n".join(parts) + "\n", encoding="utf-8", newline="\n")
print(target)
