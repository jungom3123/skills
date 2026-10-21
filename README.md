# 전자책 멀티에이전트 워크플로

재사용 가능한 로컬 Claude Code 플러그인을 개발하는 프로젝트다. 실제 책 제작 폴더는 실행할 때 별도로 지정한다.

- [사용 안내](plugins/ebook-workflow/README.md)
- [Orchestrator 실행 절차](plugins/ebook-workflow/WORKFLOW.md)
- [구현·검증 보고서](docs/ebook-workflow/13_IMPLEMENTATION_REPORT.md)
- [요구사항 및 수용 시험](docs/ebook-workflow/11_ACCEPTANCE_MATRIX.json)
- [원본 PRD](docs/ebook-workflow/01_PRD.md)

현재 버전은 `0.2.0`이다. 동시 실행 상한은 **전체 Subagent 8개·Writer 4개**이고 주 Orchestrator(Claude Code 주 세션)는 제외한다. Claude Code의 동시 서브에이전트 한도(`CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS`)가 더 작으면 그 한도를 따른다. 실제 사용자 PowerShell에서 Word 변환을 검증했으며, 제한된 실행 계정에서는 기존 정책에 따라 여전히 차단될 수 있다. 실제 책 3종 출판과 실제 8개 동시 실행은 별도 미완료 항목이다.

전용 Skill은 Interview와 Research Asset 두 개다. 역할별 서브에이전트는 `plugins/ebook-workflow/agents/*.md`로 정의하며 도구 allowlist로 웹 조사(research·fact-checker만)·Bash·재위임을 제한한다. 역할 지침 원본은 `workflow/roles/*.md`이고 패킷에 해시와 함께 전달된다. 새 서버·계정·원격 상태 저장소를 요구하지 않는다.

## Claude Code에 설치

저장소를 복제한 폴더에서 실행한다. 비공개 저장소이므로 복제에는 해당 저장소에 접근 가능한 GitHub 인증이 필요하다.

```powershell
claude plugin validate .
claude plugin marketplace add .
claude plugin install ebook-workflow@ebook-workflow-dev
claude plugin list
```

`.claude-plugin/marketplace.json`이 로컬 소스(`./plugins/ebook-workflow`)를 제공한다. 로컬 폴더 마켓플레이스는 파일을 제자리에서 읽으므로 소스를 수정하거나 `git pull`로 갱신한 뒤에는 세션에서 `/reload-plugins`만 실행하면 된다. 설치 없이 한 세션만 시험하려면 `claude --plugin-dir ./plugins/ebook-workflow`를 쓴다. 다른 플러그인·모델·권한 설정은 보존한다.

프로젝트 `.claude/settings.json`은 env로 `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS=8`, `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1`(서브에이전트의 재위임 금지)을 지정한다. 다른 책 제작 폴더에서 실행할 때는 그 폴더의 설정을 별도로 확인한다.

새 세션에서 [사용 안내](plugins/ebook-workflow/README.md)의 시작 요청을 사용한다. 실제 책 제작 폴더는 이 개발 저장소 밖의 별도 경로로 지정한다.

Python 3.10 이상이 필요하다. Coordinator는 표준 라이브러리만 쓰고, 문서 회귀 시험과 실제 출판에는 `requirements.txt`(python-docx·pypdf·Pillow), PATH의 Poppler(`pdftoppm`), Word 또는 LibreOffice가 필요하다. 전역 Python에 설치하지 말고 가상환경을 만든다.

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python plugins/ebook-workflow/scripts/ebook_workflow.py preflight --project-root '<별도 책 제작 폴더>'
```

`preflight`는 라이브러리·렌더러 경로와 서브에이전트 관련 env 값의 설치·설정 상태만 확인한다. 실제 Word 변환과 페이지 시각 검토, 실제 서브에이전트 실행은 별도 검증이다. PowerShell 실행 정책을 변경하지 않는다. 설치 자체에는 npm이 필요하지 않으며, 아래 npm 명령은 개발 검사에만 사용한다.

설치 형식은 [Claude Code 플러그인 문서](https://code.claude.com/docs/en/plugins-reference.md)와 [마켓플레이스 문서](https://code.claude.com/docs/en/plugin-marketplaces.md)를 따른다.

```powershell
.venv\Scripts\python scripts/verify.py --fast --output tmp/fast.json
.venv\Scripts\python scripts/verify.py --output tmp/full.json
.venv\Scripts\python scripts/package_plugin.py
```

첫 명령은 긴 모의 전체 흐름 한 개를 제외한 회귀 시험이다. 두 번째는 그 모의 흐름도 포함한다. 시험 결과는 실제 Agent·시각 검토 증거와 분리한다.

## 개발 검사와 Word 변환 시험

Node.js 24 이상에서 개발 도구만 설치한다. 전자책 실행에 npm은 필요하지 않다.

```powershell
npm.cmd ci --ignore-scripts
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run test:anti-slop
.venv\Scripts\python scripts/verify_word.py --output tmp/word-check-new
```

anti-slop은 JavaScript/TypeScript 검사다. Python·PowerShell을 검사하거나 글의 문체를 교정하는 도구가 아니다. 일반 규칙 18개와 기본 규칙 1개를 오류 수준으로 적용했다. 원본·수정 내역은 [UPSTREAM.md](tools/oxlint/anti-slop/UPSTREAM.md)에 있다.

Word 시험은 Word가 설치된 Windows 사용자 세션에서 실행한다. 사용하는 Python에 python-docx·pypdf·Pillow가 있어야 하며 Poppler도 PATH에서 발견되어야 한다. 출력 폴더는 새 경로를 지정한다. 자동 검사가 끝나도 생성된 모든 페이지 이미지의 시각 검토는 별도로 필요하다. 실행 정책을 변경하거나 우회하는 옵션은 사용하지 않는다. 상세 결과는 [검증 보고서](docs/ebook-workflow/15_TOOLING_AND_WORD_VALIDATION.md)를 따른다.
