# ebook-study 설계 명세 (SPEC)

> 상태: 설계 확정 전 초안 · 작성일 2026-10-22 · 구현 전 문서
> 대상 저장소: `C:\Users\Administrator\Desktop\c\workflow-revision` (독립 저장소)
> 기존 `C:\Users\Administrator\Desktop\c\ebook-workflow`는 읽기 전용 참고 대상이며 절대 수정하지 않는다.

## 1. 목표 / 비목표

**목표**: 사용자가 AI와 공부하는 방식(목차 → 1번 항목 자세히 → 2번 … → 질문)을 그대로 따라 하는 가벼운 Claude Code 플러그인. 결과물은 처음 배우는 사람이 이해하기 쉬운 설명형 책(.docx), 장마다 이해를 돕는 그림 포함.

**비목표 (ebook-workflow에서 버리는 것)**
- 가상 독자 페르소나·인터뷰, 인터뷰 종합
- Book Bible, 장별 blueprint, 사전 research-asset 단계
- Python Coordinator, 상태/journal 파일, JSON 패킷·manifest, SHA-256 해시 승인
- 병렬 격리 writer, claim register, editor 점수화, integrator
- 본문 각주·본문 내 출처 표기
- 페이지 이미지 시각 검토 (기본 꺼짐, v1 미구현)
- AI 이미지 생성 (사용 불가 환경)
- ebook-workflow 코드 import (필요한 코드는 복사 후 단순화)

## 2. 사용자 경험

**시작**: 자연어("ETF로 공부책 만들어줘") 또는 `/ebook-study:book <주제>`. 이어하기는 `/ebook-study:book 이어서 [책 폴더]`.

| 단계 | 사용자가 보는 것 | 사용자 행동 |
|---|---|---|
| 0. 시작 | 질문 3개(주제·독자·분량) | 답변 |
| 1. 목차 | `outline.md` 내용 | **체크포인트 ①** 수정 요청 또는 "승인" |
| 2. 초안 | 절마다 한 줄 진행 메시지 (`[3/24] 01-03 완료`) | 없음 (자동 진행) |
| 2 끝 | 초안 .docx 경로 + md 폴더 경로 | 읽기 |
| 3. 질문 | 질문→절 배정 표 | **체크포인트 ②** 질문 한 번에 제출 (채팅 또는 `questions.md`) |
| 4. 사실 확인 | 맞음/고쳐야 함/확인 불가 표 | **체크포인트 ③** 반영할 항목 승인 |
| 5. 이미지 | 이미지 목록(ID·캡션·출처·경로) + 이미지 포함 초안 .docx | **체크포인트 ④** 교체/삭제 요청 또는 "확인" |
| 6. Word | 최종 .docx 경로 | **체크포인트 ⑤** 완료 또는 특정 절 수정 요청 |

목차 승인 전에는 집필하지 않는다. 승인 이후 초안 끝까지 사용자에게 묻지 않는다.

## 3. 단계별 상세

공통: "메인" = 스킬을 실행하는 메인 세션. 메인은 원고 본문을 직접 쓰지 않고 파일 경로만 넘긴다(메인 컨텍스트를 가볍게 유지).

### 3.0 시작
- 입력: 주제, 독자(예: "투자 처음인 직장인"), 분량(짧게/보통/길게, 기본 보통).
- 메인이 `<cwd>/<slug>/` 책 폴더 생성, `book.md` 작성(주제·독자·톤·분량·절당 목표 글자 수·진행 체크리스트).
- 분량 기본값: 짧게 ≈ 3만 자, 보통 ≈ 6만 자, 길게 ≈ 10만 자. 절당 목표 = 총량 ÷ 절 수.
- cwd가 플러그인 저장소 안이면 중단하고 다른 폴더를 요청한다.

### 3.1 목차 (메인)
- 출력: `outline.md` — 5~9장, 장마다 2~4절, 장마다 "이 장을 읽고 나면 알게 되는 것" 한 줄, 절마다 목표 한 줄.
- 짧은 장은 절 대신 `NN-00 (장 전체)` 항목 하나로 둘 수 있다(writer 1회로 장 전체 집필).
- 사용자 수정 반영을 반복, "승인"이면 `book.md`의 `[x] 목차 승인`.

### 3.2 초안 (writer, 절마다 1회, 엄격히 순차)
- 메인 루프: `outline.md`의 첫 미체크 절 → `ebook-study:writer` 호출(모드 draft) → `scripts/bookfmt.py check-section` 검증 → 체크 → 한 줄 진행 메시지 → 다음 절.
- writer 입력(경로로 전달, writer가 직접 읽음): `book.md`(독자·톤), `outline.md`, 이전 모든 절의 `summaries/*.md`, 직전 절 전문, 이번 절 ID와 목표, "이 장에 지금까지 들어간 이미지 마커 수".
- writer 출력: `sections/NN-SS.md`, `summaries/NN-SS.md`.
- 실패 처리: 검증 실패 시 같은 입력으로 1회 재시도 → 또 실패면 중단, 체크하지 않고 원인 보고.
- 전체 완료 시 `build_docx.py --draft`로 초안 .docx 생성(이미지 자리는 회색 자리표시 문단).

### 3.3 질문 반영 (메인 배정 + writer 수정)
- 사용자 질문을 한 번에 받는다(채팅 또는 `questions.md`에 직접 작성).
- 메인이 `outline.md`·요약을 보고 질문마다 절 하나와 방식(본문 보강/박스)을 배정, `questions.md` 표에 기록하고 사용자에게 보여준 뒤 대기 없이 진행.
- 영향받는 절마다 원본을 `history/NN-SS.vN.md`로 복사 → writer 호출(모드 revise, 배정 질문 전달) → 검증 → 상태 `반영` 표시.
- 어디에도 맞지 않는 질문은 가장 관련 있는 절에 짧은 박스(`> **궁금증: …**`)로 넣는다.
- 질문이 없으면 건너뛴다.

### 3.4 사실 확인 (fact-checker, 장마다 1회, 병렬 가능)
- 대상: 숫자, 날짜, 인명, 기관, 법·규제, 통계, 이미지 마커의 차트 데이터만. 설명·비유·톤은 대상 아님.
- 출력: `factcheck/chNN.md`(장별) → 메인이 `factcheck.md`로 합쳐 표 제시.
- 표 열: `ID | 절 | 마커 | 원문 | 판정(맞음/고쳐야 함/확인 불가) | 근거 제목 | 근거 URL | 수정안` (합친 `factcheck.md`는 `반영` 열 추가).
- 사용자가 승인한 항목만 메인이 Edit로 원문 구간만 정확히 치환. 근거 URL은 해당 절의 refs 블록에 추가. 차트 데이터 수정은 마커의 `데이터:` 부분에 반영.
- 사실 확인 중 문장을 다시 쓰지 않는다.

### 3.5 이미지 (illustrator, 장마다 1회, 병렬 가능)
- 입력: 해당 장의 `<!-- IMAGE … -->` 마커.
- 도표/흐름도/비교/그래프/타임라인 → `images/src/<id>.py`(matplotlib) 작성 → `render_charts.py`로 `images/<id>.png` 생성. 한글 라벨, Pretendard.
- 사진/역사 자료/실물 → v1은 Wikimedia Commons만 자동 지원: `fetch_commons.py search` → `get`. 라이선스 허용 목록(Public domain, CC0, CC BY, CC BY-SA)에 없으면 사용 금지. 못 찾으면 도표로 전환 가능하면 전환, 아니면 `건너뜀` 기록.
- 출력: `images/chNN.md`(장별 행) → 메인이 `images.md`로 합침. 원고 파일은 수정하지 않는다(빌드가 ID로 연결).
- 장마다 사용된 이미지 0개면 메인이 경고하고 해당 장에 대해 illustrator가 마커 추가를 제안 → 사용자 확인.
- 이후 `--draft` 빌드로 이미지 포함 초안 생성, 사용자 검토 1회. 교체/삭제 요청은 해당 ID만 다시 처리.

**illustrator를 서브에이전트로 둔 이유**: 그림마다 스크립트·검색 결과가 길어 메인 컨텍스트를 오염시키고, 장 단위로 독립적이라 병렬화해도 흐름에 영향이 없다.

### 3.6 Word 조립 (메인이 스크립트 실행)
- `build_docx.py <책 폴더> --final` → `output/<slug>.docx`.
- `--final`은 미해결 마커, 이미지 0개인 장, 누락 파일·요약, 미체크 절, Word 미지원 그림이 있으면 실패하고 목록을 출력한다.
- PDF/페이지 이미지 검토: 비목표(v1 미구현).

### 3.7 이어하기
- `book.md` 진행 체크리스트에서 첫 미완료 단계를 찾고, 초안 단계면 `outline.md` 첫 미체크 절부터 재개. 질문/사실 확인/이미지 단계는 각 md 표의 상태 열로 재개.

## 4. 책 폴더 구조와 마크다운 규칙

```
<cwd>/<slug>/                 # 플러그인 저장소와 분리
  book.md                     # 주제·독자·톤·분량·진행 체크리스트
  outline.md                  # 목차 + 절별 체크박스 (진행의 기준)
  sections/NN-SS.md           # 절 본문 (NN=장, SS=절, 장 전체는 SS=00)
  summaries/NN-SS.md          # 절 요약
  questions.md                # 질문 → 절 배정 표
  factcheck/chNN.md, factcheck.md
  images/<id>.png, images/src/<id>.py, images/chNN.md, images.md
  history/NN-SS.vN.md         # 수정 전 백업
  output/<slug>-초안.docx, output/<slug>.docx
```

**outline.md**
```
# ETF 입문
## 1장. ETF란 무엇인가
> 이 장을 읽고 나면: ETF가 펀드·주식과 어떻게 다른지 설명할 수 있다.
- [ ] 01-01 펀드와 주식 사이 — 목표: 둘의 장점을 합친 구조임을 이해
- [ ] 01-02 시장에서 사고파는 펀드 — 목표: 실시간 거래의 의미
```
파서 규칙: `^## (\d+)장\. (.+)$`, `^- \[( |x)\] (\d{2}-\d{2}) (.+?)(?: — 목표: (.+))?$`.

**book.md 진행 체크리스트**: `- [ ] 목차 승인 / 초안 / 질문 반영 / 사실 확인 / 이미지 / Word` 6줄.

**절 본문 (`sections/NN-SS.md`)**
- 제목 줄 없음(제목은 outline이 유일한 출처). 소제목은 `###`, `####`.
- 허용 문법: 문단, `- ` 목록, `1. ` 목록, 파이프 표, `**굵게**`, `> ` 박스(인용 블록), 이미지 마커, refs 블록. 그 외는 일반 텍스트로 처리.
- 이미지 마커(한 줄): `<!-- IMAGE 01-02-1 | chart | 의도: 연도별 국내 ETF 순자산 추이 | 데이터: 2002~2024 연말 순자산, 한국거래소 -->`
  - ID = `NN-SS-n`, 유형 = `chart | diagram | flow | comparison | timeline | photo`. `데이터:`는 chart/timeline에서 필수.
- refs 블록(파일 끝, 화면 미리보기에서 숨김):
  ```
  <!-- refs
  - 한국거래소 ETF 시장 개요 | https://...
  -->
  ```
  빌드는 장별로 묶고 URL 중복을 제거해 부록 "참고자료"에 넣는다.

**요약 (`summaries/NN-SS.md`)**
```
요약: (2~3줄)
설명한 개념: 괴리율, 추적오차
```

**questions.md**: `| Q | 질문 | 반영 절 | 방식(본문/박스) | 상태(대기/반영) |`

**images.md**: `| ID | 파일 | 캡션 | 출처 | 라이선스 | 상태(완료/교체요청/삭제/건너뜀) |`
캡션 출력 형식: `캡션 — 출처`(자체 제작은 `캡션 — 자체 제작`, Commons는 `캡션 — 작성자, Wikimedia Commons, 라이선스`).

## 5. 플러그인 저장소 구조

```
workflow-revision/
  .claude-plugin/marketplace.json
  plugins/ebook-study/
    .claude-plugin/plugin.json
    skills/book/SKILL.md
    skills/book/steps/{outline,draft,questions,factcheck,images,assemble}.md
    agents/{writer,fact-checker,illustrator}.md
    scripts/{bookfmt,build_docx,render_charts,fetch_commons}.py
    requirements.txt
  tests/  README.md  CHANGELOG.md  .gitignore
```

| 파일 | 책임 |
|---|---|
| `marketplace.json` | name `ebook-study-dev`, plugins[0] = `ebook-study`, source `./plugins/ebook-study` (ebook-workflow 형식 그대로) |
| `plugin.json` | name `ebook-study`, version `0.1.0`, description, author `jungom3123`, keywords |
| `skills/book/SKILL.md` | frontmatter `name: book`, `description`(트리거 문구 포함). 전체 흐름·체크포인트·이어하기 규칙. 단계별 세부는 `steps/*.md`를 필요할 때만 읽게 함. 스크립트 경로 = 스킬 기본 디렉터리 기준 `../../scripts` |
| `steps/*.md` | 단계별 절차·출력 형식·실패 처리(3장 내용을 실행 지시로) |
| `agents/writer.md` | 아래 writer 규칙. tools: `Read, Write, Glob, Grep, WebSearch, WebFetch` |
| `agents/fact-checker.md` | 확인 대상 추출·검증·장별 보고. tools: `Read, Write, Glob, Grep, WebSearch, WebFetch` |
| `agents/illustrator.md` | 장별 이미지 제작·라이선스 확인. tools: `Read, Write, Glob, Grep, Bash, WebSearch, WebFetch`. Bash는 플러그인 `scripts/`의 두 스크립트 실행에만 사용 |
| `scripts/bookfmt.py` | 공용 파서(outline, 마커, refs, images.md, 요약) + CLI `next`(첫 미체크 절), `check-section <id> [--revise]`(revise는 분량 상한 생략), `mark`, `status`(`outline_errors` 포함), `markers` |
| `scripts/build_docx.py` | md → docx. `--draft`/`--final`/`--check`(의존성·폰트 점검) |
| `scripts/render_charts.py` | `images/src/<id>.py`를 차트마다 격리 모드(`-I`) 별도 프로세스·60초 제한으로 Pretendard·한글 설정 후 실행, 변수 `OUT`(PNG 경로) 주입, `--only <id>` |
| `scripts/fetch_commons.py` | Commons API `search <query>`, `get "File:…" --id <id>` → 다운로드 + 라이선스 JSON 출력, 허용 목록 밖(또는 작성자 없는 CC BY 계열)이면 종료코드 3, 실패 출력에 `reason`. 20MB 제한, Wikimedia 미디어 호스트만. stdlib `urllib`, User-Agent 필수 |
| `requirements.txt` | python-docx, matplotlib, Pillow, pytest |

**writer 규칙 (agents/writer.md 핵심)**
- 처음 배우는 사람에게 설명한다. 고정 틀(개념→이유→예시→요약)을 쓰지 않고, 절마다 가장 잘 설명되는 구조(이야기, 비교, 단계별, 사례 먼저 등)를 고른다.
- 이전 요약의 "설명한 개념"은 다시 설명하지 않고 자연스럽게 되짚는다("앞에서 본 괴리율처럼").
- 본문 내 출처 표기 금지. URL은 refs 블록에만.
- 웹 검색은 최신 수치·현황 등 시점에 민감한 사실에만 쓴다.
- 이해를 돕는 자리에 이미지 마커를 넣는다(장식 금지). 장의 마지막 절인데 장 내 마커가 0개면 반드시 1개 이상 넣는다.
- 한 호출에 한 절만 쓴다. revise 모드는 배정된 질문을 본문에 녹이고, 기존 마커·refs는 보존, 요약 갱신.
- 끝나면 파일 경로 2개와 한 문장만 보고.

**fact-checker 규칙**: 해당 장 파일만 읽음, 문장을 고치지 않음, 판정마다 근거 URL, 확인 불가는 이유 한 줄.

## 6. build_docx.py 사양 (ebook-workflow `docx_builder.py`를 복사 후 단순화)

- 유지: Pretendard를 모든 스타일 `rFonts`의 ascii/hAnsi/eastAsia/cs에 지정하고 theme 속성 제거, `TOC Heading` + `fldSimple TOC \o "1-3" \h \z \u`, 표(`Table Grid`, 머리글 행 반복), 그림(폭 5.5in, `descr`=캡션, keep_with_next) + 캡션 문단 `캡션 — 출처`.
- 추가: `settings.xml`에 `w:updateFields w:val="true"`(열 때 목차 갱신), 제목 페이지(책 제목), 장 = Heading 1 `N장. 제목` + 장마다 페이지 나눔, 절 = Heading 2, `###` = Heading 3, `####` = Heading 4(목차 제외), 목록(`List Bullet`/`List Number`), `**굵게**` run, 인용 박스(왼쪽 들여쓰기 + 옅은 회색 음영), 부록 "참고자료"(장별 소제목, 하이퍼링크).
- 제거: 각주, 본문 번호 인용, bibliography 모듈, Coordinator 검증·storage 의존.
- `--draft`: 이미지 없는 마커는 `[그림 예정: 의도]` 회색 문단. 미작성 절은 `[미작성]`.
- `--final`: 위 상황은 오류. 이미지 경로는 책 폴더 밖이면 거부.

## 7. 의존성과 설치

- Windows 10, Python 3.11 이상(3.12 권장), Pretendard 폰트 시스템 설치(Word 렌더링·matplotlib 공용).
- venv는 플러그인 캐시 밖 사용자 영역에 둔다(재설치 시 삭제 방지):
```
py -3 -m venv %USERPROFILE%\.ebook-study\venv
%USERPROFILE%\.ebook-study\venv\Scripts\pip install -r plugins\ebook-study\requirements.txt
%USERPROFILE%\.ebook-study\venv\Scripts\python plugins\ebook-study\scripts\build_docx.py --check
claude plugin marketplace add C:\Users\Administrator\Desktop\c\workflow-revision
claude plugin install ebook-study@ebook-study-dev
```
- 스킬은 위 venv의 python을 사용하고, 없으면 README 설치 절차를 안내하고 중단한다.
- 반복 권한 확인을 줄이려면 책 작업 폴더 설정에 해당 python 실행 허용을 추가하도록 README에 안내.

## 8. 검증 계획

**단위 테스트 (pytest, `tests/`)**
- `test_bookfmt.py`: outline 파싱, 첫 미체크 절, `NN-00` 처리, 마커·refs·images.md 파싱, check-section(빈 파일/요약 누락/분량 ±50% 밖 실패).
- `test_build_docx.py` (`tests/fixtures/sample-book/` 2장 4절):
  - 모든 `rFonts`가 Pretendard(eastAsia 포함), theme 속성 없음
  - TOC `fldSimple` 존재, `settings.xml`의 updateFields=true
  - Heading 1/2/3 순서·텍스트, 2장 앞 페이지 나눔
  - 표 행·열 수와 머리글 행, 목록 스타일, 굵게 run
  - 그림 inline 수, 캡션 문단이 `— 출처` 포함
  - refs가 본문에 없고 부록 "참고자료"에 장별·중복 제거로 존재
  - `--draft` 자리표시 문단, `--final` 미해결 마커 시 실패
- `test_render_charts.py`: 작은 스크립트로 PNG 생성, 한글 라벨 폰트 = Pretendard(폰트 없으면 skip).
- `test_fetch_commons.py`: 라이선스 허용 판정 함수(네트워크 없이). 실제 API 호출은 `@pytest.mark.network`로 분리.

**종단 시험 (수동)**: 주제 "ETF", 독자 "투자 처음", 분량 짧게로 전체 흐름 1회. 확인: 절마다 별도 writer 호출, 중간 질문 없음, 중단 후 이어하기, 질문 2개 반영 위치, 사실 확인 표, 장마다 그림 ≥1, Word에서 목차 갱신·폰트·그림 캡션 육안 확인.

**수동으로만 가능한 것**: 글의 이해 용이성·연결성 판단, Word에서 열었을 때 목차 갱신 동작, 사진 라이선스 최종 판단.

## 9. 가정과 열린 질문

- **가정 A (답변 한 턴)**: "한 턴" = 절 하나당 독립된 writer 서브에이전트 호출 1회(새 컨텍스트). 대안 "사용자가 매번 '계속' 입력"은 중단 없이 진행하길 원하는 요구와 맞지 않아 기각.
- 가정 B: 책 폴더는 세션 cwd 아래 `<slug>/`.
- 가정 C: 분량 기본값(짧게 3만/보통 6만/길게 10만 자).
- 가정 D: 사진은 v1에서 Wikimedia Commons만 자동 지원. 공공누리 등은 사용자가 파일과 라이선스를 직접 제공할 때만 사용.
- 가정 E: 스킬 로드 시 표시되는 기본 디렉터리로 `scripts/` 경로를 찾는다(`${CLAUDE_PLUGIN_ROOT}` 치환에 의존하지 않음). 구현 첫 단계에서 확인.
- 열린 질문: 질문→절 배정을 사용자 확인 없이 진행해도 되는가(현재: 보여주고 바로 진행).

## 10. 구현 순서와 작업 범위

**0단계 (선행, 단독)**: 4절의 책 폴더 형식을 `tests/fixtures/sample-book/`로 고정. 이후 두 작업의 공통 계약.

**작업 A — 스크립트 (병렬 가능)**. 범위: `plugins/ebook-study/scripts/**`, `plugins/ebook-study/requirements.txt`, `tests/**`
1. `bookfmt.py` 파서 + 테스트
2. `build_docx.py` 기본(폰트·TOC·updateFields·제목·문단·목록·굵게) + 테스트
3. 표·박스·그림·캡션·부록·`--draft`/`--final`/`--check` + 테스트
4. `render_charts.py` + 테스트
5. `fetch_commons.py` + 테스트

**작업 B — 스킬·에이전트 (병렬 가능)**. 범위: `plugins/ebook-study/skills/**`, `plugins/ebook-study/agents/**`
1. `agents/writer.md` (draft/revise)
2. `skills/book/SKILL.md` + `steps/outline.md`, `steps/draft.md` (이어하기 포함)
3. `steps/questions.md`
4. `agents/fact-checker.md` + `steps/factcheck.md`
5. `agents/illustrator.md` + `steps/images.md`, `steps/assemble.md`

**작업 C — 저장소 메타**. 범위: `.claude-plugin/marketplace.json`, `plugins/ebook-study/.claude-plugin/plugin.json`, `README.md`, `CHANGELOG.md`, `.gitignore`(venv, `output/`, `__pycache__`)
1. 매니페스트 작성 → `claude plugin marketplace add` / `install`로 설치·스킬 인식 확인(가정 E 검증)

**통합**: A·B 완료 후 종단 시험(8장) → code-reviewer 검토 → 커밋.

## 11. 위험 요소

| 위험 | 대응 |
|---|---|
| 순차 writer 호출이 많아 시간 소요(20~30회) | 메인은 경로만 전달, 진행은 체크박스로 저장해 언제든 이어하기 |
| 절 사이 반복 설명·연결 끊김 | 요약에 "설명한 개념" 명시, 직전 절 전문 제공 |
| 질문 반영 후 뒤 절과의 연결 어긋남 | 수정 절의 요약 갱신, 최종 수동 확인 항목에 포함 |
| 사실 확인이 문장까지 바꿈 | 원문 구간 정확 치환만 허용, 승인 항목만 반영 |
| 사진 라이선스 오판 | Commons API 메타데이터의 라이선스만 신뢰, 허용 목록 밖은 거부 |
| Pretendard 미설치 시 깨진 한글 | `--check`와 `render_charts.py`가 폰트 없으면 즉시 실패 |
| illustrator Bash 권한 과다 | 지시문으로 두 스크립트 실행만 허용, 출력은 책 폴더 `images/`로 한정 |
| 플러그인 경로 탐색 실패 | 구현 첫 단계(작업 C)에서 설치 후 확인 |
