# ebook-study

처음 배우는 사람이 읽기 쉬운 설명형 공부책(.docx)을 만드는 Claude Code 플러그인이다. AI와 공부할 때처럼 목차를 먼저 잡고, 1장부터 한 절씩 순서대로 설명을 쓴 뒤, 질문으로 보강한다.

흐름: 목차 → 절마다 순서대로 집필(절 하나에 writer 호출 한 번, 자동 진행) → 질문 일괄 반영 → 가벼운 사실 확인 → 장마다 그림 → Word.

설계: [SPEC.md](SPEC.md). 기존 ebook-workflow(멀티에이전트·Coordinator 방식)와는 별개 플러그인이다.

## 설치

필요한 것: Windows, Python 3.11 이상, Pretendard 데스크톱 폰트(TTF) 설치.

```powershell
py -3 -m venv $env:USERPROFILE\.ebook-study\venv
& "$env:USERPROFILE\.ebook-study\venv\Scripts\pip" install -r plugins\ebook-study\requirements.txt
& "$env:USERPROFILE\.ebook-study\venv\Scripts\python" plugins\ebook-study\scripts\build_docx.py --check
claude plugin marketplace add .
claude plugin install ebook-study@ebook-study-dev
```

venv는 플러그인 폴더 밖(`%USERPROFILE%\.ebook-study\venv`)에 둔다. 스킬이 이 경로의 python을 사용한다. 로컬 폴더 마켓플레이스라 소스를 고친 뒤에는 세션에서 `/reload-plugins`만 하면 된다.

## 사용

책을 만들 폴더(이 저장소 밖)에서 Claude Code를 열고 요청한다.

> /ebook-study:book ETF

또는 "ETF로 공부책 만들어줘". 중단했다가 이어가려면 `/ebook-study:book 이어서`.

사용자가 답하는 곳은 다섯 번이다: 목차 승인, 질문 제출, 사실 확인 승인, 그림 확인, 최종본 확인. 그 사이에는 묻지 않고 진행한다.

책 폴더에는 `outline.md`(목차와 진행 체크), `sections/`(절 원고), `images/`, `output/<책>.docx`가 생긴다.

## 권한 확인 줄이기

허용 규칙이 없으면 Claude Code는 스크립트를 실행할 때마다(초안 단계에서는 절마다 `bookfmt.py`를 2~3번), 그리고 서브에이전트가 웹 검색·웹 페이지 열기를 할 때마다 허용 여부를 묻는다. 그러면 "초안 끝까지 묻지 않는" 자동 진행이 그때마다 멈춘다.

줄이려면 **책을 만들 작업 폴더**(이 저장소가 아님)의 `.claude/settings.json`에 직접 허용 규칙을 넣는다. 플러그인은 이 파일을 만들거나 고치지 않는다. 예:

```json
{
  "permissions": {
    "allow": [
      "Bash(\"C:\\Users\\<사용자>\\.ebook-study\\venv\\Scripts\\python.exe\" \"<SCRIPTS>/bookfmt.py\" *)",
      "Bash(\"C:\\Users\\<사용자>\\.ebook-study\\venv\\Scripts\\python.exe\" \"<SCRIPTS>/build_docx.py\" *)",
      "Bash(\"C:\\Users\\<사용자>\\.ebook-study\\venv\\Scripts\\python.exe\" \"<SCRIPTS>/render_charts.py\" *)",
      "Bash(\"C:\\Users\\<사용자>\\.ebook-study\\venv\\Scripts\\python.exe\" \"<SCRIPTS>/fetch_commons.py\" *)",
      "WebSearch",
      "WebFetch"
    ]
  }
}
```

- `<SCRIPTS>`는 설치된 플러그인의 `scripts` 폴더 절대 경로다. 규칙은 실제로 실행되는 명령의 앞부분과 글자 그대로(따옴표, `\`·`/` 구분자 포함) 같아야 적용되므로, 처음 뜬 권한 확인 창의 명령에서 경로를 그대로 복사한다. JSON 안에서는 `"`를 `\"`, `\`를 `\\`로 쓴다.
- python 실행 파일만(`python.exe *`) 통째로 허용하지 않는다. 그러면 아무 Python 코드나 묻지 않고 실행된다. 위처럼 플러그인 스크립트 네 개만 허용한다.
- `WebFetch`는 집필·사실 확인이 여러 사이트를 열기 때문에 도메인 제한 없이 허용하는 예다. 원하면 빼고 그때그때 허용해도 된다.
- 서브에이전트가 책 폴더에 파일을 쓸 때의 확인은 권한 모드를 "accept edits"(Shift+Tab)로 두면 줄어든다.

## 개발

```powershell
& "$env:USERPROFILE\.ebook-study\venv\Scripts\python" -m pytest -q
& "$env:USERPROFILE\.ebook-study\venv\Scripts\python" -m pytest -q -m network   # Wikimedia Commons 실제 호출
claude plugin validate .
```

사진은 Wikimedia Commons의 Public domain·CC0·CC BY·CC BY-SA만 자동으로 받는다. AI 이미지 생성은 쓰지 않는다.
