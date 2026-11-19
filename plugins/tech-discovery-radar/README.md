<p align="center">
  <img src="docs/assets/radar-banner.svg" alt="Tech Discovery Radar — Turn your codebase into your next good decision" width="100%">
</p>

# Tech Discovery Radar

**만들 수 있는 다음 기능, 아직 몰랐던 기술에서 시작될 수 있습니다.**

이미 돌아가는 프로젝트를 더 좋게 만들고 싶은데, 무엇부터 찾아봐야 할지
막막한가요? Tech Discovery Radar는 기존 코드를 읽고 프로젝트에 맞는 기술,
설계 패턴, AI 활용과 새로운 기능 기회를 발굴하는 **Codex 스킬**입니다.

> Discover what you don't know to ask about.
>
> 코드 근거 → 쉬운 설명 → 도입 조건 → 실행 우선순위.

**[스킬 보기](skills/tech-discovery-radar/SKILL.md)** ·
**[보고서 양식](skills/tech-discovery-radar/references/report-format.md)** ·
**[예시 보기](docs/example-report.md)**

## 이런 순간에 사용하세요

- AI로 앱은 만들었지만, 다음 개선 방향을 고르기 어렵습니다.
- 반복되는 직접 구현을 더 단순하게 만드는 라이브러리나 패턴이 궁금합니다.
- AI·검색·자동화·접근성처럼 현재 기능 밖의 가능성을 발견하고 싶습니다.
- 새 기술을 도입할지, 지금 방식으로 충분한지 판단하고 싶습니다.

## 얻을 수 있는 것

| 결과 | 판단에 도움이 되는 이유 |
|---|---|
| 프로젝트 기술 진단 | 실제 스택, 데이터 흐름, 잘된 설계와 확인이 필요한 부분을 파악합니다. |
| 고도화 키워드 레이더 | 기본 10–15개 후보에 설명·코드 근거·도입 난이도·비용을 붙입니다. |
| 우선 검토할 TOP 5 | 기대 가치와 노력에 따라 먼저 검토할 후보를 고릅니다. |
| 덜 알려진 기술 5가지 | 현재 결함을 넘어 새로운 제품 가능성과 학습 주제를 넓힙니다. |
| 아직 도입하지 않아도 되는 기술 | 복잡성과 운영 부담이 더 큰 선택은 재검토 조건과 함께 미룹니다. |
| 다음 탐색 질문 | 다음 대화에서 무엇을 검증하고 비교해야 할지 알 수 있습니다. |

숫자는 기본 목표입니다. 작은 프로젝트에는 더 적은 후보가 적합할 수 있습니다.
TOP 5는 레이더의 우선순위이고, 추가 개념은 레이더 전체와 중복하지 않습니다.

## 어떻게 작동하나요?

```mermaid
flowchart LR
    A["프로젝트 탐색<br/>코드 · 스택 · 사용자 흐름"] --> B["기회 발굴<br/>6개 기술 영역"]
    B --> C{"근거와 프로젝트 적합성"}
    C -->|"가치 있는 후보"| D["우선순위<br/>지금 · 가까운 미래 · 확장 이후"]
    C -->|"과도하거나 근거 부족"| E["보류 · 추가 확인"]
    D --> F["한국어 보고서<br/>설명 · 비용 · 도입 조건"]
    E --> F
    F --> G["사용자가 다음 탐색·도입 결정"]
```

| 탐색 영역 | 살펴보는 가능성 |
|---|---|
| Architecture & Stack | 모듈 경계, API, 상태 관리, 저장소, 백그라운드 작업 |
| Performance & Efficiency | 쿼리, 캐시, 요청 수, 렌더링, 자원 사용 |
| AI & Intelligent Systems | 모델 선택, Structured Outputs, Tool Calling, RAG, 평가 |
| Reliability, Security & Quality | 권한, 검증, 오류 처리, 복구, 테스트 |
| Product & UX | 검색, 자동화, 접근성, 실시간·오프라인 경험 |
| Developer Productivity | 타입, CI/CD, 정적 분석, 문서와 개발 환경 |

관련 있는 영역만 탐색합니다. AI 기능이 필요 없는 앱에 AI를 권하지 않습니다.

## 전역 설치

저장소를 내려받은 뒤 **저장소 루트에서** 실행하세요. Codex 사용자 스킬
경로에 스킬 폴더만 복사하며, 같은 이름의 기존 설치가 있으면 중단합니다.

### Windows PowerShell

```powershell
git clone https://github.com/jungom3123/tech-discovery-radar.git
Set-Location tech-discovery-radar

$radarHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$radarSkills = Join-Path $radarHome 'skills'
$radarTarget = Join-Path $radarSkills 'tech-discovery-radar'
if (Test-Path -LiteralPath $radarTarget) { throw '기존 설치가 있습니다. 내용을 비교한 뒤 갱신하세요.' }
New-Item -ItemType Directory -Force -Path $radarSkills | Out-Null
Copy-Item -LiteralPath '.\skills\tech-discovery-radar' -Destination $radarTarget -Recurse
```

### macOS / Linux

```bash
git clone https://github.com/jungom3123/tech-discovery-radar.git
cd tech-discovery-radar
radar_skills="${CODEX_HOME:-$HOME/.codex}/skills"
radar_target="$radar_skills/tech-discovery-radar"
if [ -e "$radar_target" ]; then
  printf '%s\n' '기존 설치가 있습니다. 내용을 비교한 뒤 갱신하세요.'
else
  mkdir -p "$radar_skills"
  cp -R skills/tech-discovery-radar "$radar_target"
fi
```

별도 런타임, npm 패키지, API 키는 스킬 설치 자체에 필요하지 않습니다.
코드 탐색과 웹 확인은 실행 중인 Codex의 도구 및 접근 권한을 사용합니다.
스킬 목록에 바로 보이지 않으면 새 Codex 채팅을 열거나 앱을 다시 시작하세요.
자동 선택을 허용하며, 다음처럼 이름을 지정해 사용할 수도 있습니다.

## 바로 사용하기

프로젝트를 연 Codex에서:

```text
$tech-discovery-radar
이 프로젝트를 읽고 내가 모를 만한 기술과 기능 기회를 발굴해줘.
한국어로 근거와 도입 비용을 설명하고 지금/가까운 미래/확장 이후로 나눠줘.
코드는 수정하지 마.
```

범위를 좁히려면:

```text
$tech-discovery-radar
현재 검색·업로드 흐름을 중심으로 기술 기회를 찾아줘.
작은 팀이 유지할 수 있는 대안을 우선하고 TOP 3만 간결하게 설명해줘.
```

## 근거를 읽는 방법

| 표시 | 의미 | 다음 행동 |
|---|---|---|
| 확인 | 실제 구현에서 관찰한 사실 | 코드 위치를 확인하고 제안 효과를 검증합니다. |
| 추정 | 그럴듯하지만 확인이 필요한 우려 | 제시된 확인 절차로 가설을 검증합니다. |
| 기회 제안 | 선택적으로 만들 수 있는 기능 | 제품 수요와 도입 조건을 먼저 확인합니다. |

모델·가격·지원 범위처럼 바뀔 수 있는 정보는 현재 공식 문서로 확인하도록
안내합니다. 확인할 수 없으면 미검증으로 표시합니다. 측정하지 않은 성능 개선
수치나 실제로 읽지 않은 코드 위치를 근거로 사용하지 않습니다.

## 범위와 한계

기본 동작은 **분석과 제안**입니다. 기술 탐색 요청만으로 코드 수정, 패키지
설치, 마이그레이션, 배포, 커밋·PR 생성을 시작하지 않습니다. 구현도 명시적으로
요청했다면 그 요청의 범위와 검증 조건에 따라 후속 작업으로 처리합니다.

이 패키지는 지침과 보고서 양식입니다. 보안·성능 검증 도구나 자동 스캐너가
아니며, 스킬 문구만으로 파일 쓰기를 기술적으로 차단하지는 않습니다.
보고서의 품질은 제공된 코드 범위, 실행 모델, 도구 접근과 확인 가능한 자료에
따라 달라집니다. 예시는 실제 고객 사례나 성능 보장 자료가 아닙니다.

## 패키지 구조

```text
skills/tech-discovery-radar/
├── SKILL.md                       # 핵심 동작과 적용 범위
├── agents/openai.yaml             # 표시 이름과 호출 예시
└── references/
    ├── discovery-lenses.md        # 6개 탐색 영역
    └── report-format.md           # 한국어 6부 보고서 양식
docs/
├── assets/radar-banner.svg        # README 시각 자료
├── example-report.md              # 가상 사례의 축약 보고서
└── validation.md                  # 검증 범위와 결과
```

README와 시각 자료는 GitHub 소개용이며, 실행 지침은 스킬 폴더에 있습니다.
전역 설치는 독립 복사본이므로 저장소를 갱신한 뒤 설치본도 별도로 갱신해야 합니다.

**기술을 더 많이 쓰기 위해서가 아니라, 더 나은 선택지를 알기 위해서.**
