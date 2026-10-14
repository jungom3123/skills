# 전자책 멀티에이전트 워크플로

재사용 가능한 로컬 Codex 플러그인을 개발하는 프로젝트다. 실제 책 제작 폴더는 실행할 때 별도로 지정한다.

- [사용 안내](plugins/ebook-workflow/README.md)
- [Orchestrator 실행 절차](plugins/ebook-workflow/WORKFLOW.md)
- [구현·검증 보고서](docs/ebook-workflow/13_IMPLEMENTATION_REPORT.md)
- [요구사항 및 수용 시험](docs/ebook-workflow/11_ACCEPTANCE_MATRIX.json)
- [원본 PRD](docs/ebook-workflow/01_PRD.md)

현재 버전은 `0.1.2`이다. 동시 실행 상한은 **전체 Subagent 8개·Writer 4개**이고 주 Orchestrator는 제외한다. 실제 가용 슬롯이 더 적으면 호스트 한도를 따른다. 실제 사용자 PowerShell에서 Word 변환을 검증했으며, 제한된 실행 계정에서는 기존 정책에 따라 여전히 차단될 수 있다. 새 Agent 생성 한도, 최종 제품 수용과 실제 책 3종 출판은 별도 미완료 항목이다.

전용 Skill은 Interview와 Research Asset 두 개다. 나머지 역할은 버전이 있는 지침과 프로그램 검증으로 관리한다. 새 서버·계정·원격 상태 저장소를 요구하지 않는다.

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
