# review-board

코드를 6개 관점(기획·디자인·구현·인프라·품질·시장)에서 분석해 개선점을 웹 표로 띄우고, 체크한 항목만 처리하는 Claude Code 플러그인.

## 설치

```
/plugin marketplace add <이 폴더 경로>
/plugin install review-board@review-board-local
```

설치 없이 한 번만 써 보려면: `claude --plugin-dir <이 폴더 경로>`

## 사용

1. 프로젝트에서 `/review-board:analyze` (경로를 붙이면 그 부분만 분석)
2. 브라우저에 열린 표에서 항목별로 **구현 승인** / **추가 설명** 체크
3. Claude Code에 `구현 승인` 또는 `추가 설명` 입력 → 체크한 항목만 처리

구현이 끝난 항목은 표에 "완료"로 표시됩니다. 데이터는 프로젝트의 `.review-board/items.json`에 저장됩니다.

## 테스트

```
node test.js
```
