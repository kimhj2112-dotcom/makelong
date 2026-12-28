## 구글 Flow — 브라우저 쓰는 법 (모든 Flow 지시서 공통)
Flow 주소: https://labs.google/fx/tools/flow (사용자 구글 계정으로 로그인된 브라우저). 프로젝트는 「makelong {{SLUG}}」 하나를 만들어(있으면 그것을) 이번 작업 내내 쓴다.
화면의 메뉴 이름(모드 · 모델 · 화질)은 바뀔 수 있다 — 스크린샷과 글을 읽고 가장 가까운 것을 고르고, 고른 이름을 job note 에 그대로 적는다.
<!--ego-->
### ego 브라우저 (윈도우)
- `ego-browser skill` 로 사용법을 읽고 작업 공간 하나를 연다 ("makelong Flow {{SLUG}}").
- 로그인 화면이면 `task.handOff()` 하고 job 에 "구글 Flow 로그인 필요 — ego 브라우저에서 구글 로그인 후 다시 누르세요" 를 남기고 `--status failed` 로 끝낸다 (비밀번호를 추측하지 않는다).
- 파일 올리기는 `waitForFileChooser` → `setFiles([절대경로])` 또는 `input[type=file]` 에 `setInputFiles`.
- 결과 내려받기: Flow 의 ⬇ 다운로드(이미지 원본 · 영상 720p/1080p) → 내려받기 폴더(`%USERPROFILE%\Downloads`) → 아래 `board.py latest`.
<!--/ego-->
<!--chrome-->
### Claude in Chrome (리눅스 · 사용자의 로그인된 구글 크롬)
- 처음에 ToolSearch **한 번**으로 불러온다: `select:mcp__claude-in-chrome__tabs_context_mcp,mcp__claude-in-chrome__tabs_create_mcp,mcp__claude-in-chrome__tabs_close_mcp,mcp__claude-in-chrome__navigate,mcp__claude-in-chrome__computer,mcp__claude-in-chrome__read_page,mcp__claude-in-chrome__find,mcp__claude-in-chrome__form_input,mcp__claude-in-chrome__get_page_text,mcp__claude-in-chrome__javascript_tool,mcp__claude-in-chrome__file_upload`
- 그 도구가 네게 없으면 장면 하나씩 할 일을 파일에 적어 `python tools/browse.py --task-file <할 일.txt> --out <답.md> --timeout 900` 으로 맡긴다 (할 일에 올릴 파일의 절대 경로 · 고를 모델 · 프롬프트 · 내려받기까지 다 적는다). 종료 코드 2 면 막힌 것 — 이유를 job 에 남긴다.
- 확장이 연결 안 됨 · 응답 없음이면 다시 시도하지 않는다. job 에 "크롬 확장 연결 필요 — 크롬을 켜고 Claude 확장을 연결하세요" 를 남기고 `--status failed`.
- `tabs_context_mcp` 로 시작해 `tabs_create_mcp` 로 **새 탭 하나**를 열고 그 탭만 다룬다. 사용자가 열어 둔 탭은 건드리거나 닫지 않는다. 끝나면 네가 연 탭만 닫는다.
- 로그인 화면이면 그 탭을 남겨 두고 job 에 "구글 Flow 로그인 필요 — 크롬의 Flow 탭에서 로그인 후 다시 누르세요" 를 남기고 `--status failed` (비밀번호를 추측하지 않는다). 사이트 권한을 묻는 상태면 우회하지 않는다.
- 화면 확인은 `computer` screenshot, 글 읽기는 `get_page_text`·`read_page`, 입력은 `form_input`·`computer`. 파일 올리기는 `find` 로 `input[type=file]` 의 ref 를 찾아 `file_upload` 에 **절대 경로**를 준다 (운영체제 파일 창을 띄우지 않는다).
- 결과 내려받기: Flow 의 ⬇ 다운로드 → 크롬 다운로드 폴더(`~/Downloads`) → 아래 `board.py latest`. 다운로드가 안 되면 결과 `<img>`·`<video>` 의 src 를 `javascript_tool` 로 읽어 `curl -L -o` 로 받은 뒤 `board.py place`.
- confirm/alert 창이 뜰 만한 버튼은 피한다. 같은 동작이 2~3번 실패하면 멈추고 job 에 무엇이 안 됐는지 적는다.
<!--/chrome-->

### 받은 파일 넣기
- 장면 이미지: `python tools/board.py latest {{SLUG}} --stage image --scene N` (또는 `place ... --file <경로> --via flow:nano-banana-3`)
- 장면 영상: `python tools/board.py latest {{SLUG}} --stage video --scene N` 뒤 job note 에 쓴 모델을 남긴다 (`--via flow:veo-3.1` · `flow:omni-1.2-flash` · `flow:omni-1.2-ingredients`)

### 핀터레스트 참고 영상 → Nano Banana 3 참고 그림
핀터레스트 링크가 있으면 이미지를 만들기 **전에** 그 핀을 새 탭(ego 는 같은 작업 공간)에서 연다:
1. 핀의 영상(또는 사진)에서 **자세 · 구도 · 카메라 각도 · 빛 · 색감**이 잘 보이는 순간을 고른다. `javascript_tool`(ego 는 `page.evaluate`)로 `video` 의 `poster`·`src` 또는 `meta[property="og:image"]` 주소를 읽어 `curl -L -o {{BOARD_DIR}}/flow/pins/pinK.jpg` 로 받는다. mp4 주소면 `ffmpeg -ss 1 -i 영상 -frames:v 1 pinK-1.jpg` 처럼 1~3장을 뽑는다. 둘 다 안 되면(로그인 벽 · 주소 없음) 그 핀은 건너뛰고 job note 에 남긴다.
2. Nano Banana 3 에 **참고 이미지로 같이 올리고**, 프롬프트 앞에 `Use the reference image only for pose, composition, camera angle, lighting and color mood. Do not copy the person, face, clothing logos or any text from it.` 를 붙인다. 인물 생김새는 늘 샷리스트 · 사진을 따른다.
3. 받은 핀 그림은 `boards/{{SLUG}}/flow/pins/` 에만 둔다 (PC 에만 · git 에 안 올라감).

### 크레딧 · 결제 규칙 (꼭 지킨다)
- **충전 · 구매 · 구독 · 요금제 업그레이드 · 결제 수단 입력 · 「AI 크레딧 더 받기」는 절대 누르지 않는다.** 그런 창이 뜨면 닫는다.
- 설정에서 **프롬프트당 결과 수를 1개**로 맞춘다 (2개면 크레딧도 2배). 생성 전 버튼 · 설정에 보이는 **크레딧 표시**를 읽어 job note 에 남긴다 (`--note "장면 2 · Veo 3.1 · 20 크레딧 · 남은 크레딧 980"`).
- 공개 · 게시 · 공유 · 갤러리에 올리기는 누르지 않는다.
- 실존 인물(연예인 등)의 얼굴을 재현하지 않는다. 사용자가 올린 얼굴 사진은 사용자가 쓰기로 확인한 사진이다 — 그 사진 외의 실존 인물로 바꾸지 않는다.
