# 다른 프로젝트에서 재사용하기

## 같은 컴퓨터의 다른 프로젝트

이 저장소에서 한 번 설치한다. Python 3.10 이상, 추가 패키지는 필요 없다.

```sh
python scripts/install_skill.py
```

기본 위치는 `$CODEX_HOME/skills/open-workflow`, 환경변수가 없으면 `~/.codex/skills/open-workflow`다. 현재 Codex 데스크톱이 제공하는 개인 스킬 경로를 기본으로 한다. 다른 호스트에서는 아래처럼 설치 위치를 지정할 수 있다. 원본 저장소에 연결하는 링크가 아니라 문서·프롬프트·Python 모듈을 포함한 독립 복사본이다.

```sh
python scripts/install_skill.py --destination "/home/me/.agents/skills/open-workflow"
```

[OpenAI 공식 스킬 문서](https://learn.chatgpt.com/docs/build-skills)는 사용자 범위의 스킬을 여러 저장소에서 사용할 수 있고, 명시적 호출과 요청 내용에 따른 호출을 지원한다고 설명한다. 해당 문서의 일반 사용자 경로는 `~/.agents/skills`다. 기존 호스트가 이미 사용하는 경로와 맞춰 설치하며 동일 이름을 양쪽에 중복 설치하지 않는다.

설치 후 다른 프로젝트를 Codex에서 열고, 새 작업에 다음과 같이 입력한다.

```text
$open-workflow
이 프로젝트에 로그인 기능을 추가하고 싶어.
먼저 필요한 요구사항을 질문하고, 명세와 TODO를 만든 뒤 검수·QA·Seed까지 진행해 줘.
```

스킬이 보이지 않으면 Codex를 다시 시작한다. 또는 설치된 `SKILL.md`의 절대경로를 함께 주고 그 지침을 사용해 달라고 요청한다. 이 설치는 현재 컴퓨터에 적용되며 다른 컴퓨터·원격 호스트·클라우드에는 별도로 설치해야 한다.

## 검증 도구도 어느 폴더에서나 실행

현재 작업 디렉터리를 **대상 프로젝트**에 둔 채 설치된 launcher를 절대경로로 호출한다. 다음은 이 PC의 PowerShell 예시다.

```powershell
python "$env:USERPROFILE/.codex/skills/open-workflow/scripts/workflow.py" init ".open-workflow/runs/login-001"
python "$env:USERPROFILE/.codex/skills/open-workflow/scripts/workflow.py" validate ".open-workflow/runs/login-001/run.json" --gate intake
python "$env:USERPROFILE/.codex/skills/open-workflow/scripts/workflow.py" next ".open-workflow/runs/login-001/run.json"
```

명시적으로 다른 설치 위치를 사용했다면 그 경로로 바꾼다. 상대경로는 launcher 파일이 아닌 **현재 프로젝트**를 기준으로 해석한다. 기존 실행 폴더가 있으면 `init`은 덮어쓰지 않고 실패한다. 이어서 작업하려면 기존 `run.json`을 사용한다. 새 초안은 미해결 질문과 미승인 상태이므로 최초 `intake` 검증 실패가 정상이다.

## 프로젝트 경계와 기록

- 스킬 설치 폴더는 공통 지침·도구 전용이다. 각 프로젝트의 명세·TODO·결과·증거·규칙 후보는 그 프로젝트 아래에 저장한다.
- 설치 프로그램은 대상 프로젝트의 `AGENTS.md`, `.gitignore`, 코드, Git 원격, 전역 설정을 수정하지 않는다. 실행 기록 공유가 필요한지 판단한 후 프로젝트별 ignore/커밋 정책을 적용한다. 이 저장소의 `.gitignore`가 다른 프로젝트에 자동 적용되지는 않는다.
- 실제 에이전트/세션과 읽기 전용 권한은 실행 호스트에서 제공해야 한다. 개발자와 검수자 ID를 분리하고 QA 환경을 준비한다.
- 다른 프로젝트의 Seed 규칙을 사용할 때는 사용자가 공유한 active 규칙만 범위를 확인해 새 실행에 복사한다. ID·버전·적용 이유를 기록한다. 프로젝트 원문·승인·테스트 증거는 새 프로젝트에 재사용하지 않는다.
- 새 프로젝트의 GitHub/Notion 발행은 그 프로젝트의 사용자 요청을 따른다. 이 저장소의 원격과 Notion 페이지로 자동 업로드하지 않는다.

## 다른 컴퓨터 또는 Codex 외 도구

다른 컴퓨터에서는 비공개 GitHub 저장소에 접근 가능한 계정으로 clone한 뒤 같은 설치 명령을 실행한다. 설치 폴더를 그대로 옮겨도 동작한다. Python만 설치되어 있으면 검증 도구를 실행할 수 있다.

Codex 외 AI 도구에서는 [Master 프롬프트](../prompts/master.md), [공통 계약](../prompts/common.md), [시작 요청](../templates/start-request.md)을 전달한다. 해당 도구의 에이전트/권한 기능을 이용하며 `$open-workflow`라는 호출 문법은 도구마다 다를 수 있다.

## 재설치와 업데이트

동일한 파일의 재설치는 `already_installed`로 종료한다. 기존 설치가 다르거나 수정되어 있으면 보존하고 중단한다. 업데이트 시에는 새 위치에 설치해 검증한 뒤 기존 설치와 비교한다. 이 설치 도구는 기존 파일을 자동 삭제하거나 덮어쓰지 않는다. 설치본을 지우기 전에 사용자가 작성한 규칙이나 기록이 섞여 있지 않은지 확인한다.

## 범위 선택

- 문서 작업: 결과 산출물 snapshot을 `code` 종류의 증거로, 문서 생성/검사 결과를 `test` 증거로 등록한다. 현재 계약의 `code`는 구현 산출물 자리이므로 문서 snapshot도 여기에 둔다. `qa_mode`는 `cli`로 두고 실제 문서 검사 로그를 QA 증거로 남긴다. Wiki 설명서는 별도 `document` 증거다.
- CLI/API: 실제 명령/요청·응답 로그를 QA 증거로 보관한다.
- 웹/앱: `qa_mode: browser`로 설정하고 QA마다 screenshot 증거를 추가한다. 결과 관찰 로그와 before/after 비교를 함께 남긴다.

CLI가 수행하는 hash 검사는 실행 폴더 안의 증거에 한정된다. 별도 프로젝트의 현재 working tree와 snapshot의 동일성은 검수자가 commit/diff와 대조해야 한다. 이 확인을 누락하면 다른 코드 버전의 증거로 잘못 승인할 수 있다.

## 실제 자동 실행 엔진으로 확장하려면

`docs/protocol.md` 계약을 구현하는 host adapter를 별도 모듈로 추가한다. 모델 호출과 파일 수정 도구를 역할별로 제한하고, 이벤트 중복 제거·원자적 상태 갱신·신원 검증·사용자 승인·예산 카운터·실패 복구를 구현한다. 검수 통과 여부를 LLM의 자유 텍스트에서 추측하지 말고 검증된 JSON 판정으로 처리한다.
