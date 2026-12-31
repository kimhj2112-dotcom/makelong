## {{APP_NAME}} — 브라우저 쓰는 법
주소: {{APP_URL}} (사용자 계정으로 로그인된 브라우저). 화면 메뉴 이름(이미지→영상 · 모델 · 길이 · 화질)은 바뀔 수 있다 — 스크린샷과 글을 읽고 가장 가까운 것을 고르고, 고른 이름을 job note 에 그대로 적는다.
<!--ego-->
### ego 브라우저 (윈도우)
- `ego-browser skill` 로 사용법을 읽고 작업 공간 하나를 연다 ("makelong {{APP_NAME}} {{SLUG}}").
- 로그인 화면이면 `task.handOff()` 하고 job 에 "{{APP_NAME}} 로그인 필요 — ego 브라우저에서 로그인 후 다시 누르세요" 를 남기고 `--status failed` 로 끝낸다 (비밀번호를 추측하지 않는다).
- 파일 올리기는 `waitForFileChooser` → `setFiles([절대경로])` 또는 `input[type=file]` 에 `setInputFiles`.
- 결과 내려받기: 앱의 ⬇ 다운로드 → 내려받기 폴더(`%USERPROFILE%\Downloads`) → 아래 `board.py latest`.
<!--/ego-->
<!--chrome-->
### Claude in Chrome (리눅스 · 사용자의 로그인된 구글 크롬)
- 처음에 ToolSearch **한 번**으로 불러온다: `select:mcp__claude-in-chrome__tabs_context_mcp,mcp__claude-in-chrome__tabs_create_mcp,mcp__claude-in-chrome__tabs_close_mcp,mcp__claude-in-chrome__navigate,mcp__claude-in-chrome__computer,mcp__claude-in-chrome__read_page,mcp__claude-in-chrome__find,mcp__claude-in-chrome__form_input,mcp__claude-in-chrome__get_page_text,mcp__claude-in-chrome__javascript_tool,mcp__claude-in-chrome__file_upload`
- 그 도구가 네게 없으면 장면 하나씩 할 일을 파일에 적어 `python tools/browse.py --task-file <할 일.txt> --out <답.md> --timeout 900` 으로 맡긴다. 종료 코드 2 면 막힌 것 — 이유를 job 에 남긴다.
- 확장이 연결 안 됨 · 응답 없음이면 다시 시도하지 않는다. job 에 "크롬 확장 연결 필요 — 크롬을 켜고 Claude 확장을 연결하세요" 를 남기고 `--status failed`.
- `tabs_context_mcp` 로 시작해 `tabs_create_mcp` 로 **새 탭 하나**를 열고 그 탭만 다룬다. 사용자가 열어 둔 탭은 건드리거나 닫지 않는다. 끝나면 네가 연 탭만 닫는다.
- 로그인 화면이면 그 탭을 남겨 두고 job 에 "{{APP_NAME}} 로그인 필요 — 크롬의 탭에서 로그인 후 다시 누르세요" 를 남기고 `--status failed` (비밀번호를 추측하지 않는다). 사이트 권한 · CAPTCHA · 로봇 확인이 뜨면 우회하지 않고 같은 방법으로 멈춘다.
- 파일 올리기는 `find` 로 `input[type=file]` 의 ref 를 찾아 `file_upload` 에 **절대 경로**를 준다 (운영체제 파일 창을 띄우지 않는다).
- 결과 내려받기: 앱의 ⬇ 다운로드 → `~/Downloads` → 아래 `board.py latest`. 안 되면 결과 `<video>` 의 src 를 `javascript_tool` 로 읽어 `curl -L -o` 로 받은 뒤 `board.py place`.
- confirm/alert 창이 뜰 만한 버튼은 피한다. 같은 동작이 2~3번 실패하면 멈추고 job 에 무엇이 안 됐는지 적는다.
<!--/chrome-->

### 크레딧 · 결제 규칙 (꼭 지킨다)
- **구매 · 충전 · 구독 · 요금제 업그레이드 · 체험판 시작 · 결제 수단 입력은 절대 누르지 않는다.** 그런 창(「Upgrade」 · 「Get more credits」 · 「Subscribe」)이 뜨면 닫는다.
- 결과 수는 **1개**로 맞춘다. 생성 전 버튼에 보이는 {{APP_UNIT}} 표시와 남은 {{APP_UNIT}}를 읽어 job note 에 남긴다 (`--note "장면 2 · {{APP_NAME}} · 40 {{APP_UNIT}} · 남은 {{APP_UNIT}} 80"` — 「남은」 다음에 숫자를 꼭 적는다).
- 워터마크 제거 · 고화질 다운로드처럼 돈이 드는 선택지는 고르지 않는다 (무료로 받을 수 있는 그대로 받는다).
- 공개 · 게시 · 공유 · 커뮤니티에 올리기는 누르지 않는다.
- 실존 인물(연예인 등)의 얼굴을 재현하지 않는다.
