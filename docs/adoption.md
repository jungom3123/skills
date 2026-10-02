# 다른 프로젝트에서 재사용하기

## 설치와 일반 사용

저장소에서 Python 3.10+로 설치한다. 추가 패키지는 필요 없다.

```sh
python scripts/install_skill.py
```

기본 위치는 `$CODEX_HOME/skills/open-workflow`, 환경변수가 없으면 `~/.codex/skills/open-workflow`다. 다른 호스트는 `--destination`으로 경로를 지정한다. 문서·프롬프트·Python 모듈이 들어간 독립 복사본이며 대상 프로젝트의 AGENTS.md·Git·설정을 수정하지 않는다.

작업할 프로젝트를 열어 `$open-workflow`와 원하는 작업을 요청한다. 기본은 대화/기존 작업 기록이므로 CLI를 실행하거나 run 폴더를 만들 필요가 없다. 요구를 요약하고 구현·자체 검사, 독립 읽기 전용 코드 검수, 독립 실제 QA, 작성자 문서 확인·보고로 진행한다. 순수 문서는 작성자 확인만 할 수 있지만 SKILL/프롬프트 같은 행동 지침은 behavior다.

스킬 목록에 없으면 호스트를 다시 시작하거나 설치된 SKILL.md의 절대경로를 전달한다. 실제 모델/추론 설정, 독립 세션, 읽기 전용 권한은 호스트에서 제공한다. 다른 컴퓨터/호스트에는 별도로 설치한다.

## 선택형 CLI

JSON/CLI 기록을 선택한 경우 cwd를 대상 프로젝트에 두고 설치 launcher를 절대경로로 실행한다. 아래는 **가상 프로젝트 이름의 예시**이며 실제 결과가 아니다.

```powershell
python "$env:USERPROFILE/.codex/skills/open-workflow/scripts/workflow.py" init ".open-workflow/runs/fictional-login" --change-type behavior
python "$env:USERPROFILE/.codex/skills/open-workflow/scripts/workflow.py" validate ".open-workflow/runs/fictional-login/run.json" --gate intake
python "$env:USERPROFILE/.codex/skills/open-workflow/scripts/workflow.py" next ".open-workflow/runs/fictional-login/run.json"
```

상대경로는 현재 프로젝트 기준이다. init은 기존 실행을 덮어쓰지 않는다. 새 초안은 실제 대화와 검사 결과로 채워야 한다. behavior가 기본이며 일반 prose만 수정하면 docs_only를 명시할 수 있다. v2는 선택적 파일/해시를 지원하며 v1의 과거 검증은 그대로 유지한다. [계약](protocol.md)

## 안전한 설치본 업데이트

설치 도구는 기존 내용이 다르면 보존하고 중단하며 같은 내용이면 already_installed로 끝난다. 기존 설치를 자동 덮어쓰는 옵션으로 간주하지 않는다.

1. 원본 저장소에서 변경을 자체 검사하고 독립 코드 검수와 실제 QA를 수행한다. 설치본의 manifest와 현재 파일을 비교해 설명되지 않는 사용자 변경을 확인한다.
2. 기존 설치와 다른 **새 staging 경로**에 `python scripts/install_skill.py --destination "<fresh-stage-path>/open-workflow"`로 설치한다. 기존 경로를 staging으로 재사용하지 않는다.
3. staging manifest·로컬 참조·launcher를 확인하고 다른 프로젝트 cwd에서 동작을 검증한다. init의 실패할 초안과 정상 입력 등 실제 기대값을 비교한다.
4. 사용자가 설치본 갱신을 승인한 범위에서 기존 설치를 backup 경로에 보존하고 검증된 staging을 설치 위치로 옮긴다. Windows에서는 절대 대상 경로와 경계를 확인하고 PowerShell의 LiteralPath 파일 작업을 사용한다. 설명되지 않는 로컬 변경은 보존하고 검토한다.
5. 갱신된 위치에서 검사를 다시 수행하고 버전·백업 위치·실제 결과를 보고한다. 실패하면 보존된 backup으로 복구할 수 있게 한다.

이는 기존 installer의 새 destination 기능을 활용하는 staged backup 절차다. 갱신 요청에 대한 기존 사용자 권한이 있으면 같은 범위의 승인을 다시 묻지 않는다. 실제로 권한이 없거나 경로가 보호되어 있으면 해당 제한을 해소한 뒤 진행한다.

## 프로젝트 경계와 Seed

프로젝트 기록과 규칙 후보는 해당 프로젝트에 두고 설치본과 분리한다. 파일을 남길 경우 해당 프로젝트의 ignore/커밋 정책을 확인한다. 다른 프로젝트의 승인·개인 데이터·실행 증거는 복사하지 않는다. 사용자가 제공한 active Seed만 범위를 확인해 ID/버전·적용 이유를 기록한다. 후보 자동 적용은 하지 않는다.

이 저장소의 GitHub/Notion은 다른 프로젝트의 자동 발행 목적지가 아니다. Codex 외 호스트는 Master/공통 계약과 시작 요청을 전달해 같은 흐름을 적용할 수 있다. CLI가 모델을 호출하거나 사용자 승인, 이벤트 전송, 호스트 권한을 대신하지 않는다.
