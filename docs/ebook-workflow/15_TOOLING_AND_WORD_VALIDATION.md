# 개발 검사와 Word 변환 검증 — 2026-10-15

> 기록 보존 문서: 당시 Codex 환경에서 수행한 조사·구현·검증 기록이며 사실 보존을 위해 문구를 바꾸지 않았다. 현재 실행 환경은 Claude Code이고 최신 절차는 루트 README와 `plugins/ebook-workflow/WORKFLOW.md`를 따른다.
플러그인 0.1.2에서 anti-slop 개발 도구를 설치하고, 실제 사용자 PowerShell의
Word 16.0으로 가상 원고를 PDF로 변환했다. 기존 전역 지침·권한·실행 정책은
변경하지 않았다. 제한된 샌드박스 계정에서는 기존 실행 정책 차단이 재현된다.

## Anti-slop 설치와 개선

- 위치: `tools/oxlint/anti-slop`. 사용자 지정 스킬의 번들 38개 파일을 복사했다.
- 개발 의존성: `oxlint` 및 `@oxlint/plugins` 각각 1.88.0, TypeScript 7.0.2.
  npm 레지스트리에서 버전을 확인하고 정확한 버전으로 고정했다. 설치 스크립트는 실행하지 않았다.
- 일반 규칙 18개와 `oxc/no-accumulating-spread`를 모두 오류 수준으로 적용했다.
  직접 Effect 의존성이 없어 선택 규칙은 활성화하지 않았다.
- TypeScript strict/noUncheckedIndexedAccess 검사에서 발견한 배열 인덱스 반환
  오류 한 곳을 `?? null`로 수정했다. 타입 단언이나 규칙 완화는 사용하지 않았다.
- 원본 SHA-256 목록, 변경한 파일의 원본과 복원 방법을
  [UPSTREAM.md](../../tools/oxlint/anti-slop/UPSTREAM.md)에 보존했다.
  anti-slop 자체의 upstream 저장소·커밋은 번들에서 확인할 수 없어 unknown으로 기록했다.
- 실제 CLI 시험 6개 통과: 규칙 등록, 정상 입력, unknown 입력 거부, 누적 복사 거부,
  intersection dictionary 거부, JSDoc 보존 및 공백 수정의 반복 안정성.
- 타입 검사와 lint를 통과했다. 두 번째 lint 자동 수정에서 파일 변경이 없었다.
  기존 formatter가 없어 다른 포매팅 preset은 도입하지 않았다.

Oxlint의 검사 대상은 JS/TS다. 현재 소유 JS 파일은 검사 스크립트 하나이며,
Python 런타임·PowerShell 스크립트·원고 문체에 anti-slop이 적용됐다는 뜻은 아니다.
검사 범위는 [Oxlint 공식 문서](https://oxc.rs/docs/guide/usage/linter/js-plugins.html)와 같다.

## Word 실패 원인과 수정

1. 샌드박스 계정에서는 기존 PowerShell 실행 정책으로 `.ps1` 실행이 거부됐다.
2. 사용자 계정에서 같은 `powershell.exe -File`을 실행하자 PDF는 생성됐지만,
   `Document.Close(0)`에서 `PSReference` 오류로 종료 코드 1이 반환됐다.
3. `Close`와 `Quit`에 `[ref]0`을 전달하고 중첩 `finally`로 COM 종료·해제를 보장했다.
   [Microsoft의 Close 메서드 계약](https://learn.microsoft.com/en-us/dotnet/api/microsoft.office.interop.word._document.close?view=word-pia)도 참조 인수를 정의한다.
4. 한글 오류 출력에서 Python의 기본 cp949 디코딩이 실패하는 문제가 확인돼,
   Word 출력과 Python의 로그 디코딩을 UTF-8로 명시했다.
5. 정책 조회가 빈 배열이면 성공으로 판정하던 시험 도구 문제를 독립 검토에서 발견했다.
   PowerShell 모듈의 중복 타입 데이터 로드를 피하도록 해당 PowerShell의 `$PSHOME`에서
   Security 모듈을 불러오고, 오류 시 중단 및 정책 범위 5개 확인을 추가했다.

`Set-ExecutionPolicy`, `-ExecutionPolicy Bypass`, 전역 설정 수정은 사용하지 않았다.
사용자 계정의 기존 정책이 허용하는 실행을 사용했다. Word가 동작하므로 조건부
대안이었던 LibreOffice는 설치하지 않았으며 해당 경로를 검증했다고 주장하지 않는다.

## 실제 출력에서 발견한 문서 오류

- 목차 표제를 Heading 1로 만들던 코드를 TOC Heading으로 바꿔 자기 자신을 목차에서 제외했다.
- 각주 본문에 자동 번호를 추가하고 본문 참조와 번호를 Footnote Reference 스타일로 지정했다.
- 긴 표 첫 행을 페이지마다 반복하고 이미지 소개·그림·캡션이 떨어지지 않게 했다.

문서 회귀 시험 3개가 수정 전 실패하고 수정 후 통과했다. 실제 Word로 재생성한
4개 페이지를 주 Agent와 독립 검토자가 모두 확인했다. 본문·표 내용과 링크 표시,
각주, 이미지 설명의 추출 대조도 통과했다.

## 검증 결과와 재현

| 검사 | 결과 |
|---|---|
| Python 빠른 회귀 시험 | 67개 통과; 긴 모의 전체 흐름 1개는 이번 실행에서 제외 |
| Anti-slop 실제 CLI 시험 | 6개 통과 |
| TypeScript strict 타입 검사 / lint | 통과 |
| Word 16.0 가상 원고 변환 | PDF 4페이지 생성, 전 페이지 시각 검사 통과 |
| 없는 DOCX 입력 | 종료 코드 1, PDF 미생성 |
| 종료 정리 | 시험 전후 비교에서 새 잔류 Word 프로세스 0개 |
| 실행 정책 | 5개 범위 모두 조회, 시험 전후 동일 |

```powershell
npm.cmd ci --ignore-scripts
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run test:anti-slop
python scripts/verify.py --fast --output docs/ebook-workflow/evidence/word-anti-slop-regression-tests.json
python scripts/verify_word.py --output tmp/word-check-new
```

Word 시험의 Python에는 python-docx·pypdf·Pillow가 필요하며 `pdftoppm`이 PATH에
있어야 한다. 이미 존재하는 출력 폴더는 거부한다. 자동 시험 도구는 시각 검토를
`pending`으로 남긴다. 페이지 이미지를 실제 확인한 뒤 해시별 검토 기록을 별도로 남긴다.

- [Python 회귀 시험 증거](evidence/word-anti-slop-regression-tests.json)
- [실제 Word 변환·정책·페이지 검토 증거](evidence/word-render-validation.json)
- 로컬 시험 PDF: `tmp/render-recheck/elements-v4/publication/render/book.pdf`
- 로컬 원본 및 이미지: `tmp/render-recheck/elements-v4/publication/`

가상 원고·PDF·페이지 이미지는 Git과 플러그인 ZIP에서 제외한다. AT-43을 이번
문서 조건에 대한 통과로 갱신했고, 현재 수용 시험은 **24개 통과·1개 차단·23개 미실행**이다.
과거 차단 기록은 당시 증거로 유지한다. 실제 모델 8개 동시 실행, 페르소나 10명
인터뷰 완료, 실제 책 3종 전체 제작·출판과 최종 사용자 승인은 여전히 별도 항목이다.

소스 ZIP은 `dist/ebook-workflow-0.1.2.zip`이다. 두 Skill과 제품 소스만 포함하며
npm 도구·시험 자료·인증 정보는 포함하지 않는다. 플러그인 설치나 공개 배포는 수행하지 않았다.
