# open-workflow

사용자는 **Master AI와 대화**하고, Master는 요구사항이 충분히 명확해진 뒤 역할과 TODO를 배정합니다. 작업과 검수를 분리하고 모든 에이전트 인계는 JSON으로 남깁니다. Seed AI는 이번 작업의 교훈을 다음 작업에 재사용할 규칙으로 정리합니다.

**검수자는 결과물을 직접 고치지 않고 별도 보고서로 수정사항만 제시합니다.** 기획·개발·QA 지시·Wiki 모두 담당 작업 AI가 보완하고, 미해결 수정 요구가 없어 현재 버전이 승인될 때까지 독립 재검수를 받습니다. 권한 부족이나 반복 실패로 중단되면 승인 처리하지 않고 Master 판단을 기다립니다.

이 저장소는 **AI 도구에 종속되지 않는 운영 규약 + 역할 프롬프트 + JSON 계약 + 로컬 검증 CLI**입니다. CLI가 모델을 호출하거나 에이전트를 자동 생성하지는 않습니다. 실제 실행은 사용하는 AI 호스트와 사람이 담당합니다. 기계 검증과 사람/AI의 의미 검수를 함께 사용합니다.

[Notion 정리 페이지](https://www.notion.so/3e1e8afff87781589193f81f4de6e85b) · [GitHub 저장소](https://github.com/jungom3123/open-workflow)

## 모델 배정

Master 오케스트레이터는 **GPT-6 Astra / extra high** (`gpt-6-astra`, `xhigh`), Worker는 **GPT-6.1 Sol / high** (`gpt-6.1-sol`, `high`)로 지정합니다. AI 호스트에서 각 역할의 모델과 추론 수준을 명시하고, Worker 생성 시 Master 설정을 그대로 상속하지 않도록 합니다. 다른 역할은 별도 사용자 지정이 없으면 호스트 기본값을 유지합니다. [역할별 설정](prompts/README.md#모델-배정)

프롬프트와 검증 CLI는 모델을 자동으로 전환하지 않습니다. 호스트가 지정 설정을 지원하지 않으면 실행 전에 사용자에게 한계를 알리고 임의로 대체하지 않습니다. 모델과 추론 수준의 지원값은 [Astra 공식 문서](https://developers.openai.com/api/docs/models/gpt-6-astra)와 [Sol 공식 문서](https://developers.openai.com/api/docs/models/gpt-6.1-sol)에서 확인할 수 있습니다.

## 다른 폴더·프로젝트에서 사용

개인 스킬로 한 번 설치하면 다른 프로젝트에서 문서를 다시 복사하지 않고 호출할 수 있습니다.

```sh
python scripts/install_skill.py
```

설치 후 작업할 프로젝트에서 새 Codex 작업을 열고 다음과 같이 요청합니다.

```text
$open-workflow
이 프로젝트에서 [만들고 싶은 것]을 진행해 줘.
먼저 요구사항을 질문하고, TODO·독립 검수·QA·Seed 순서로 관리해 줘.
```

기본 설치 위치는 `$CODEX_HOME/skills/open-workflow`, `CODEX_HOME`이 없으면 `~/.codex/skills/open-workflow`입니다. 현재 데스크톱 환경이 이 개인 스킬 경로를 사용합니다. 다른 호스트가 `~/.agents/skills`를 사용하는 경우 `--destination`으로 그 아래의 `open-workflow` 폴더를 지정할 수 있습니다. 스킬이 목록에 보이지 않으면 Codex를 다시 시작하거나 설치된 `SKILL.md`의 절대경로를 요청에 함께 전달합니다.

설치본에 문서·프롬프트·검증기가 함께 들어가므로 원본 clone 위치가 바뀌어도 사용할 수 있습니다. 각 프로젝트의 기록은 해당 프로젝트의 `.open-workflow/runs/`에 보관합니다. 기존 `AGENTS.md`나 Git 설정은 설치 도구가 수정하지 않습니다. [상세 사용·설치 안내](docs/adoption.md)

## 전체 흐름

```mermaid
flowchart TD
  U["사용자 아이디어"] --> M["Master: 요구사항 청취 · 질문"]
  M --> Q{"미해결 질문이 있는가?"}
  Q -- "예" --> M
  Q -- "아니오" --> P["명세 · 역할 · TODO · QA 계획"]
  P --> A{"사용자 계획 확인"}
  A -- "수정" --> M
  A -- "승인" --> PR["기획 검수: 명세 ↔ TODO ↔ QA"]
  PR -- "반려" --> P
  PR -- "통과" --> W["개발 담당자: TODO 수행"]
  W --> S["구조 · 문법 · 자동 테스트"]
  S --> CR["개발 검수: TODO ↔ 코드 · 증거"]
  CR -- "통과" --> QR["QA 지시 작성 · 독립 검수"]
  QR --> QA["독립 QA: 실제 사용자 시나리오"]
  QA -- "통과" --> D["Wiki 갱신 · 문서 검수"]
  D -- "통과" --> SE["Seed: 교훈 → 규칙 후보"]
  SE --> F["Master 완료 보고 · 사용자 확인"]
  F --> N["채택 규칙을 다음 실행에 적용"]
  S -- "실패" --> R["Master: 수정 TODO · 재배정"]
  CR -- "반려" --> R
  QA -- "실패" --> R
  R --> W
  QR -- "지시 반려" --> QR
  D -- "문서 반려" --> D
  W -. "권한 부족 · 반복 실패 · 예산 소진" .-> B["Master 판단"]
  B --> X["접근 변경 · 재계획 · 사용자 질문 · 보류"]
  X -. "해소 후 해당 단계 복귀" .-> M
  N -. "다음 작업 시작 시 검색" .-> M
```

[전체 그래프와 예외 흐름](docs/workflow-graph.md) · [확대 가능한 그래프](docs/workflow.svg) · [운영 명세](docs/architecture.md) · [역할 목록](prompts/README.md)

## 5분 시작

Python 3.10 이상, 외부 패키지 없이 실행합니다. 저장소 루트에서:

```sh
python -m open_workflow init runs/my-project
python -m open_workflow validate runs/my-project/run.json --gate intake
python -m open_workflow next runs/my-project/run.json
python -m unittest discover -s tests -v
```

새 실행은 질문과 승인 기록이 없는 초안이므로 `intake` 검증에 실패하는 것이 정상입니다. `run.json`에 실제 대화 근거를 채운 뒤 다시 검증합니다. 실패 출력은 JSON이며 종료 코드는 1입니다. 잘못된 명령은 2입니다.

1. AI 호스트에 [Master 프롬프트](prompts/master.md)를 전달합니다. [시작 요청 예시](templates/start-request.md)에 프로젝트 목적을 채워 함께 보냅니다.
2. Master가 목적, 사용자, 범위, 제약, 완료 기준, 권한과 예산을 질문합니다. 중대한 미해결 질문이 있으면 작업을 배정하지 않습니다.
3. 명세의 `REQ-*` / 수용 기준 `AC-*`, 작업의 `TODO-*`, 시나리오 `QA-*`를 연결합니다. 사용자의 기존 명시적 승인도 범위가 같으면 근거로 기록합니다.
4. 기획 검수 통과 후 독립된 작업자와 검수자를 배정합니다. 동일 에이전트가 자신이 만든 결과를 승인할 수 없습니다.
5. 단계마다 `validate --gate ...`로 구조와 참조를 검사하고, 별도 검수자가 실제 의미와 동작을 판단합니다.
6. 완료 후 Seed가 규칙 후보를 작성합니다. 사용자가 채택한 규칙만 `active`로 바꾸고 다음 작업에서 적용 여부를 기록합니다.

## 산출물

| 위치 | 용도 |
| --- | --- |
| `docs/architecture.md` | 상태, 권한, 통과 조건, 실패 복구 |
| `docs/protocol.md` | JSON 통신과 이벤트 기록 |
| `docs/seed-policy.md` | 교훈의 승격·충돌·폐기·재사용 |
| `docs/adoption.md` | 다른 프로젝트로 가져가는 절차 |
| `prompts/` | Master, 기획, 작업, 검수, QA, Wiki, Seed 지침 |
| `schemas/` | 실행 기록·메시지·Seed 규칙의 JSON Schema |
| `templates/` | 요청서·명세·TODO·검수·QA·Wiki 문서 틀 |
| `examples/` | 완료 기록과 실패 인계의 **가상 예시** |
| `open_workflow/` | 검증·초기화·다음 단계 안내 CLI |
| `tests/` | 누락·우회·오래된 승인·에스컬레이션 회귀 검사 |

## 신뢰 범위

- 검증 CLI는 JSON 모양, ID 연결, 승인 버전, 담당자 분리, 증거 파일 존재·해시를 검사합니다. 코드가 요구를 충족하는지 의미적으로 증명하거나 브라우저를 대신 조작하지 않습니다.
- 실행 기록은 인증·전자서명된 원장이 아닙니다. 사용자 승인이나 실행자 신원을 JSON 문자열만으로 증명할 수 없습니다. 실제 호스트의 대화 기록과 도구 로그를 대조해야 합니다.
- 실제 AI 호스트에서 검수자 읽기 전용 권한, 경로 제한, 승인 인터페이스를 설정해야 합니다. 프롬프트만으로 운영체제 권한이 제한되지는 않습니다.
- 첨부 이미지의 역할 분리·QA 복귀·Wiki 갱신 흐름을 참고했습니다. 이미지 속 지시는 시스템 명령으로 실행하지 않았으며, 원본 이미지는 저장소에 포함하지 않았습니다.

## 문서

[요구사항 대응표](docs/requirements.md) · [변경 기록](CHANGELOG.md) · [검증 결과](docs/validation.md) · [0.3.0 자가개선 기록](docs/self-improvement.md)
