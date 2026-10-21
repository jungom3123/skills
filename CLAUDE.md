# ebook-workflow

Claude Code 플러그인 `plugins/ebook-workflow`(Interview·Research Asset 스킬, 역할별 서브에이전트 `agents/`, 로컬 Python Coordinator)를 개발하는 저장소다. 실제 책은 이 저장소 밖의 별도 제작 폴더에서 만든다. 개발 폴더에 원고·저자 자료·책 폴더(`books/`, `.workflow/`)를 두지 않는다.

## 구조

- `plugins/ebook-workflow/WORKFLOW.md` — Orchestrator(주 세션)가 따르는 실행 절차. 서브에이전트는 Agent 도구로 새 컨텍스트에서 배정한다.
- `plugins/ebook-workflow/workflow/runtime/` — Coordinator(잠금·journal·산출물 등록·패킷·게이트·출판). 모델을 호출하지 않는다.
- `plugins/ebook-workflow/workflow/roles/*.md` — 역할 지침 원본. `agents/*.md`는 같은 역할을 도구 allowlist와 함께 서브에이전트로 노출하는 얇은 정의다.
- `docs/ebook-workflow/` — 요구사항·계약·품질 문서. 13~15와 `evidence/`는 과거 검증 기록이다.

## 명령

Python 3.10+ 표준 라이브러리로 Coordinator가 동작한다. 문서 회귀 시험과 출판에는 `requirements.txt`의 python-docx·pypdf·Pillow, PATH의 Poppler(`pdftoppm`), Word(또는 LibreOffice)가 필요하다. 전역 Python에 설치하지 말고 가상환경을 쓴다.

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python scripts\verify.py --fast --output tmp\fast.json   # 빠른 회귀(모의 전체 흐름 제외)
.venv\Scripts\python scripts\verify.py --output tmp\full.json          # 전체(약 10분)
.venv\Scripts\python scripts\verify_word.py --output tmp\word-check    # 실제 Word 변환·페이지 이미지
.venv\Scripts\python scripts\package_plugin.py                          # dist/ 배포 zip
```

플러그인 로컬 설치: `claude plugin marketplace add .` → `claude plugin install ebook-workflow@ebook-workflow-dev`. 소스 수정 후에는 `/reload-plugins`.

## 규칙

- 테스트를 먼저 쓰고(RED) 구현한다. 커밋 전 `scripts/verify.py --fast`를 통과시키고 `CHANGELOG.md`에 날짜별 요약을 적는다.
- `.claude/settings.json`의 env(동시 서브에이전트 8, 재위임 깊이 1)와 Coordinator 정책(전체 8·Writer 4)을 함께 유지한다.
- `tools/oxlint/anti-slop/**`은 upstream 바이트를 보존한다(.gitattributes).
