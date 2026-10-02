# open-workflow — 0.4.0

사용자는 Master와 요구를 정리하고, **구현·자체 검사 → 독립 읽기 전용 코드 검수 → 독립 실제 QA → 작성자 문서 확인·보고**로 진행합니다. 기획·QA 지시·문서의 독립 승인 단계는 기본 필수가 아닙니다.

기본 기록은 현재 대화나 기존 작업 기록의 요구 요약·결정·검사 결과·열린 문제입니다. JSON 인계, 실행 폴더, 해시, snapshot, 이벤트 로그를 만들 필요가 없습니다. 필요한 프로젝트에서만 선택형 JSON/CLI v2를 사용합니다. 기존 v1은 과거 실행 기록의 엄격 검증을 유지합니다.

검수자는 대상 파일을 직접 고치지 않습니다. 의미를 보존하는 오탈자·서식·주석인 `minor`는 작성자가 수정하고 확인 기록을 남기면 재검수 없이 진행합니다. 동작·API·인증·데이터·배포·테스트 기대값·에이전트 지침 변경은 `blocking`이며 수정 후 새 독립 검수를 받습니다. 실제 QA 실패는 수리하고 영향 시나리오를 다시 실행합니다.

[Notion 정리 페이지](https://www.notion.so/3e1e8afff87781589193f81f4de6e85b) · [GitHub 저장소](https://github.com/jungom3123/open-workflow)

## 빠른 시작

Python CLI 없이 작업할 프로젝트에서 요청할 수 있습니다.

```text
$open-workflow
이 프로젝트에서 [원하는 변경]을 진행해 줘.
요구를 정리하고 구현·자체 검사, 독립 코드 검수와 실제 QA,
작성자 문서 확인·보고까지 진행해 줘. 현재 대화에 기록해 줘.
```

[일반 작업 예시](examples/lightweight.md)는 JSON 없이 진행하는 가상 대화입니다. 명확한 기존 실행 요청과 권한은 같은 범위에서 재사용하고, 중대한 미해결 질문만 확인합니다. 권한 부족은 즉시 중단하며 반복 실패/예산 소진에는 Master가 접근 변경·재계획·필요한 질문·보류를 결정합니다. Seed는 실제 교훈을 규칙 후보로 제안하고 사용자가 채택한 규칙만 다음 작업에 적용합니다.

## 모델 배정

Master는 `gpt-6-astra` / `xhigh`, Worker는 `gpt-6.1-sol` / `high`입니다. 호스트에서 역할 설정을 명시하며 다른 역할은 사용자 지정이 없으면 호스트 기본값입니다. 프롬프트/검증 CLI가 모델을 전환하지 않습니다. 호스트가 지정 설정을 지원하지 않으면 실행 전에 한계를 보고합니다. [역할 설정](prompts/README.md)

## 흐름

```mermaid
flowchart LR
  R[요구 정리] --> W[구현 · 자체 검사]
  W --> C[독립 읽기 전용 코드 검수]
  C -- blocking --> W
  C -- minor --> F[작성자 수정 · 확인 기록]
  F --> Q[독립 실제 QA]
  C -- 통과 --> Q
  Q -- 실패 --> W
  Q -- 통과 --> D[작성자 문서 확인 · 보고]
  R -- 순수 문서 --> D
  D --> S[Seed 후보 · 사용자 채택은 별도]
```

문서 수정은 기존 코드 검수/QA를 무효화하지 않습니다. QA 절차 수정은 해당 시나리오만 재실행하며 결과 기록 자체는 revision을 올리지 않습니다. `docs_only`는 일반 문서만 해당합니다. SKILL·프롬프트처럼 에이전트 동작을 바꾸는 지침은 behavior로 검수·QA합니다.

[전체 그래프](docs/workflow-graph.md) · [확대 그래프](docs/workflow.svg) · [운영 명세](docs/architecture.md)

## 설치와 선택형 CLI

```sh
python scripts/install_skill.py
```

기본 설치는 `$CODEX_HOME/skills/open-workflow`이며 환경변수가 없으면 `~/.codex/skills/open-workflow`입니다. 다른 호스트는 `--destination`으로 설치 위치를 지정합니다. 설치본은 독립 복사본이고 프로젝트 Git/AGENTS.md를 수정하지 않습니다. 업데이트는 새 경로에 설치·검증하고 기존 설치를 백업한 뒤 승인된 범위에서 갱신합니다. [설치·안전한 업데이트](docs/adoption.md)

다음은 **가상 실행 이름을 쓴 CLI 사용 예시**이며 실제 검증 결과가 아닙니다. CLI는 명시적으로 선택할 때만 사용합니다. Python 3.10+, 외부 패키지 없이 실행합니다.

```sh
python -m open_workflow init .open-workflow/runs/demo --change-type behavior
python -m open_workflow validate .open-workflow/runs/demo/run.json --gate intake
python -m open_workflow next .open-workflow/runs/demo/run.json
```

`--change-type`은 `behavior`(기본) 또는 `docs_only`입니다. 새 초안은 실제 요구와 검사 기록을 채워야 하며 init 성공은 완료가 아닙니다. [선택형 JSON 계약](docs/protocol.md) · [가상 예시](examples/README.md)

## 포함 자료와 신뢰 범위

| 위치 | 용도 |
| --- | --- |
| `SKILL.md`, `prompts/` | 재사용 운영 지침과 역할 |
| `templates/` | 선택해서 사용하는 짧은 문서 틀 |
| `docs/` | 운영·선택형 계약·학습·설치·역사 기록 |
| `schemas/`, `open_workflow/` | 선택형 v2 및 과거 v1 검증 계약/CLI |
| `examples/` | 일반 작업과 과거 구조화 기록의 가상 예시 |
| `tests/` | 계약과 회귀 검사 |

CLI는 구조·참조·역할/버전 일관성을 검사합니다. 실제 신원·사용자 동의·의미적 정확성·실제 실행을 증명하거나 에이전트를 호출하지 않습니다. 읽기 전용 권한과 독립 실행은 호스트가 제공합니다. 이 저장소의 GitHub/Notion으로 다른 프로젝트 기록을 자동 발행하지 않습니다.

[요구사항 대응](docs/requirements.md) · [변경 기록](CHANGELOG.md) · [검증 기록](docs/validation.md) · [역사적 0.3.0 자가개선](docs/self-improvement.md)
