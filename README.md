# 전자책 멀티에이전트 워크플로

재사용 가능한 로컬 Codex 플러그인을 개발하는 프로젝트다. 실제 책 제작 폴더는 실행할 때 별도로 지정한다.

- [사용 안내](plugins/ebook-workflow/README.md)
- [Orchestrator 실행 절차](plugins/ebook-workflow/WORKFLOW.md)
- [구현·검증 보고서](docs/ebook-workflow/13_IMPLEMENTATION_REPORT.md)
- [요구사항 및 수용 시험](docs/ebook-workflow/11_ACCEPTANCE_MATRIX.json)
- [원본 PRD](docs/ebook-workflow/01_PRD.md)

현재 버전은 `0.1.3`이다. 동시 실행 상한은 **전체 Subagent 8개·Writer 4개**이고 주 Orchestrator는 제외한다. 실제 가용 슬롯이 더 적으면 호스트 한도를 따른다. 실제 사용자 PowerShell에서 Word 변환을 검증했으며, 제한된 실행 계정에서는 기존 정책에 따라 여전히 차단될 수 있다. 새 Agent 생성 한도, 최종 제품 수용과 실제 책 3종 출판은 별도 미완료 항목이다.

전용 Skill은 Interview와 Research Asset 두 개다. 나머지 역할은 버전이 있는 지침과 프로그램 검증으로 관리한다. 새 서버·계정·원격 상태 저장소를 요구하지 않는다.

## Codex에 설치

저장소를 복제한 폴더에서 실행한다. 비공개 저장소이므로 복제에는 해당 저장소에 접근 가능한 GitHub 인증이 필요하다.

```powershell
codex plugin marketplace add .
codex plugin add ebook-workflow@ebook-workflow-dev
codex plugin list --marketplace ebook-workflow-dev --json
```

`.agents/plugins/marketplace.json`이 로컬 소스를 제공한다. 마지막 출력에서 `installed: true`, `enabled: true`, 버전 `0.1.3`를 확인한다. 설치는 플러그인을 Codex 캐시에 복사하고 사용자 설정에 이 소스와 플러그인의 활성화를 기록한다. 다른 플러그인·모델·권한 설정은 보존한다. 로컬 소스 폴더는 이후 갱신에도 사용하므로 유지한다.

Codex를 재시작하고 새 채팅에서 [사용 안내](plugins/ebook-workflow/README.md)의 시작 요청을 사용한다. 소스를 수정하거나 `git pull`로 갱신한 뒤에는 같은 `codex plugin add` 명령으로 설치본을 갱신한다. 실제 책 제작 폴더는 이 개발 저장소 밖의 별도 경로로 지정한다.

Python 3.10 이상이 필요하다. 문서 회귀 시험에는 관련 Python 라이브러리가 필요하며, 실제 출판에는 python-docx·pypdf·Pillow·Poppler와 Word 또는 LibreOffice가 필요하다. Codex에서는 `load_workspace_dependencies`로 번들 Python 경로를 확인해 사용한다. 일반 `python`과 번들 Python의 라이브러리는 다를 수 있으므로 사용할 인터프리터로 먼저 검사한다.

```powershell
& '<번들 Python의 절대 경로>' plugins/ebook-workflow/scripts/ebook_workflow.py preflight --project-root '<별도 책 제작 폴더>'
```

`preflight`의 라이브러리와 렌더러 경로는 설치 상태만 확인한다. 실제 Word 변환과 페이지 시각 검토, 실제 Agent 실행은 별도 검증이다. 전역 Python에 라이브러리를 자동 설치하거나 PowerShell 실행 정책을 변경하지 않는다. 설치 자체에는 npm이 필요하지 않으며, 아래 npm 명령은 개발 검사에만 사용한다.

설치 형식은 [OpenAI 공식 플러그인 문서](https://developers.openai.com/plugins/build/plugins)를 따른다. CLI의 설치 명령 지원 여부는 `codex plugin add --help`로 확인한다.

```powershell
python scripts/verify.py --fast
python scripts/verify.py
python scripts/package_plugin.py
```

첫 명령은 긴 모의 전체 흐름 한 개를 제외한 회귀 시험이다. 두 번째는 그 모의 흐름도 포함한다. 출판 관련 시험에는 Codex 번들 문서 라이브러리가 있는 Python이 필요하다. 시험 결과는 실제 Agent·시각 검토 증거와 분리한다.

## 개발 검사와 Word 변환 시험

Node.js 24 이상에서 개발 도구만 설치한다. 전자책 실행에 npm은 필요하지 않다.

```powershell
npm.cmd ci --ignore-scripts
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run test:anti-slop
python scripts/verify_word.py --output tmp/word-check-new
```

anti-slop은 JavaScript/TypeScript 검사다. Python·PowerShell을 검사하거나 글의 문체를 교정하는 도구가 아니다. 일반 규칙 18개와 기본 규칙 1개를 오류 수준으로 적용했다. 원본·수정 내역은 [UPSTREAM.md](tools/oxlint/anti-slop/UPSTREAM.md)에 있다.

Word 시험은 Word가 설치된 Windows 사용자 세션에서 실행한다. `python`은 python-docx·pypdf·Pillow가 있는 인터프리터이며 Poppler도 PATH에서 발견되어야 한다. 출력 폴더는 새 경로를 지정한다. 자동 검사가 끝나도 생성된 모든 페이지 이미지의 시각 검토는 별도로 필요하다. 실행 정책을 변경하거나 우회하는 옵션은 사용하지 않는다. 상세 결과는 [검증 보고서](docs/ebook-workflow/15_TOOLING_AND_WORD_VALIDATION.md)를 따른다.
