# makelong · 롱폼 영상 작업실

`start.bat` 더블클릭 → http://localhost:8773

① 주제(또는 대본)를 적고 → ② **스타일 고르기**에서 예시 카드를 보고 **제작 길이 · 참조 영상(자동 / 직접 고르기 / 참조 없이) · 모션그래픽**을 고르면 → ③ **🎬 롱폼 만들기**가 켜진다. 누르면 끝까지 이어진다 (3분 영상에 30분쯤). 이야기 형식 · 배경음악 · 목소리 · 영상 재료도 예시 카드로 바꿀 수 있고, 안 고르면 추천값으로 만든다. 내 대본 모드에서는 길이는 대본이 정하고 참조 영상은 쓰지 않는다.

**브라우저**: 윈도우는 ego 브라우저, **리눅스는 평소 쓰는 구글 크롬(Claude in Chrome)** 으로 Pexels 영상 고르기(키가 없을 때) · 제미나이 화면 묻기(`gemini_web.py`) · 템플릿/웹 링크 보기(`tools/browse.py`) · 메타AI 검색을 한다. 서버가 `claude -p --chrome` 을 불러 새 탭에서 일하고 닫는다 — 크롬이 켜져 있고 Claude 확장이 로그인돼 있어야 한다. `MAKELONG_BROWSER=ego|claude-chrome` 으로 바꿀 수 있다 (모델 `MAKELONG_CHROME_MODEL`, 기본 sonnet). AI 강사 후보(메타AI · ChatGPT · 에이닷올 그림 받기)와 Suno 는 아직 ego 전용이다.

**내 대본으로 만들기** 탭에 대본을 붙여넣으면 주제 선정·참조 영상·초안 단계를 건너뛰고, 그 대본의 문장과 순서대로 장면·그래픽·영상·노래를 붙인다 (`prompts/script.md`). 길이는 대본 글자 수가 정한다.

주제 선정(제미나이) → 유튜브 참조 영상 → 제미나이 분석·초안 → Claude 수정 · 검수 → 글쓰기 스킬 → 모션그래픽 → Pexels 영상 → 제미나이 노래(드라이브 `music`) → 1920×1080 영상 · 자막 · 챕터 → 윈도우 알림.

**🎞️ 롱폼 템플릿 링크로 만들기**(선택, makeshort 의 숏폼 템플릿과 같은 방식): 따라 하고 싶은 유튜브 롱폼 · 비메오 · 캔바/캡컷 템플릿 링크를 넣고 참고할 항목(오프닝·챕터 구성 / 길이·장면 속도 / 자막·화면 글자 / 색감·그래픽·전환 / 실사·그래픽 비율 / 음악 분위기 / 말투)과 강도(살짝 · 최대한 비슷하게)를 고른다. 에이전트가 먼저 형식을 분석하고(유튜브는 `gemini.py template`, 그 밖은 ego 브라우저) `research/template.md` 에 남긴 뒤 그 틀로 만든다. 고른 항목은 생성 버전보다 템플릿이 우선이고(바꾼 값은 `variant.template_overrides`), 내용·문구·음원은 가져오지 않는다. 내 대본 모드에서도 쓸 수 있다 — 대본은 그대로 두고 장면·챕터·화면·음악·목소리에만 적용한다.

**📎 참고 자료로 기획하기**(선택): 템플릿·사진·영상·소리·문서(PDF·워드·파워포인트·엑셀·한글 hwpx·텍스트)를 끌어다 놓고, 유튜브·웹 링크와 기획 요청(작업 참조 내용)을 적는다. 파일마다 쓰임(자동 · 영상에 직접 사용 · 스타일·템플릿 참고 · 내용 자료)과 메모를 고를 수 있다. 에이전트가 자료를 전부 먼저 보고(`tools/materials.py` · `gemini.py watch`) 종합 기획서 `research/plan.md` 를 쓴 뒤 그 기획대로 만든다. 주제를 비우면 자료에서 주제를 정한다. 기획서는 영상 페이지의 제작 기록에서 볼 수 있다.

**🎓 인물 사진으로 강사 만들기**(선택): 정면·얼굴·뒷모습 사진을 넣으면 그 인물이 화면에 나와 설명하는 강사가 된다 (`tools/presenter.py`). 「AI로 강의 포즈 만들기」를 켜면 제미나이 이미지가 같은 인물을 설명·가리키기·환영·생각·칠판(뒷모습) 포즈로 다시 그리고 배경을 지운다 (6장 약 0.25달러). 끄면 올린 사진을 쓴다 (rembg 가 없으면 둥근 사진 카드). 장면에서는 오른쪽에 서서 프롬프트 카드(`prompt` · 한 글자씩 쳐짐)와 칠판(`board`)을 설명하고, 숫자·실사 장면에서는 오른쪽 아래 둥근 작은 화면으로 나온다. 문장마다 포즈가 바뀌고 말할 때 살짝 끄덕인다 (입 모양을 맞추는 립싱크는 아니다). 사진 속 인물이 본인이거나 사용 허락을 받았다는 확인이 필요하다.

**💬 메타AI로 SNS 반응 넣기**(선택): 주제를 적고 **메타AI에게 묻기**를 누르면 서버가 meta.ai에 인스타그램 · 페이스북 · 쓰레드 게시물을 찾게 하고, 답(플랫폼 · 작성자 · 링크 · 요약)을 칸에 넣는다 (`tools/meta_search.py`, 1~5분). 그 글은 `topic_meta.md`로 에이전트의 자료가 된다.
- **리눅스**: Claude in Chrome — 서버가 `claude -p --chrome`을 불러 평소 쓰는 구글 크롬에 새 탭을 열고 묻고 닫는다. 크롬이 켜져 있고, Claude 확장이 설치·로그인돼 있고, 그 크롬에서 meta.ai에 로그인돼 있어야 한다. `claude` CLI는 구독 로그인으로 돈다(`ANTHROPIC_API_KEY`는 넘기지 않는다). 모델은 `META_AI_CLAUDE_MODEL`(기본 `sonnet`).
- **윈도우**: 지금처럼 ego 브라우저(로그인된 meta.ai)로 묻는다.
- `META_AI_BACKEND=claude-chrome|ego`로 바꿀 수 있다. 자동 검색이 실패하면 질문이 복사되고 meta.ai가 열리니 답을 붙여넣으면 된다. 메타 약관은 자동화된 접근을 제한하므로 계정 제한 위험은 사용자가 감수한다.

**🤖 AI 강사 고르기**(강사 칸의 기본): 메타AI · ChatGPT · 에이닷올(ego 브라우저의 로그인된 계정, 한 장씩 차례로)과 제미나이(API, 장당 약 0.04달러)에게 20대 여성 가상 인물(걸그룹 · 아나운서 · 스포츠 선수 · 레이싱 모델 · 의료인)을 초록 배경으로 받아 카드로 보여 준다 (`tools/cast.py`). **선택**한 강사가 영상의 설명자로 처음부터 끝까지 진행하고 목소리는 20대 여성으로 바뀐다. **체인지**를 누르면 그 자리에 다른 인물(직업도 바꿀 수 있다)을 새로 만들고, 원래 강사는 지우지 않는다. 지금까지 만든 강사(그림 · 움직이는 영상)는 모두 **📁 내 강사 보관함**에 남아(`%LOCALAPPDATA%\makelong\cast`) 다음 영상에서도 **선택**만 누르면 그대로 쓰고, 보관함에서 움직이기 · 지우기도 할 수 있다. 에이닷올은 ego 브라우저의 **'makelong 에이닷올 (로그인 유지)'** 창에서 한 번 로그인해 두어야 한다(그 창을 계속 다시 쓴다). 카드의 **🎬 움직이기**는 그 강사를 5초짜리 움직이는 영상으로 만든다 — 제미나이(Omni 1.2 Flash, 720p 초당 약 0.07달러 · 5초 약 0.35달러) 또는 메타AI(ego · 계정에 영상 생성이 열려 있어야 함, 지금은 '이용 불가'로 답함). 초록 배경을 프레임마다 떼어 앞뒤 왕복 반복 영상(.webm)으로 만들고, 그 강사를 고르면 영상 속 강사가 실제로 움직인다. 메타·OpenAI 약관은 자동화된 접근을 제한하므로 계정 제한 위험은 사용자가 감수한다.

원할 때만: 주제 직접 적기, 참조 영상 직접 고르기, 생성 버전 고정, 「장면을 먼저 확인하고 만들기」.

## 🎬 장면 보드 · 구글 Flow 영상 제작 (board.html)
위 메뉴 **🎬 장면 보드 · 구글 Flow**. higsmake 장면 보드와 같은 코드 흐름을 영상 제작 바로 전까지 그대로 쓰고, 마지막만 구글 Flow 로 만든다.

**✨ 새 보드 — 대본부터 넣기**: 「만든 보드」에서 **+ 새 보드**를 고르면 ⓪ 탭 맨 위에 대본 칸이 뜬다. 대본(한 줄에 한 장면이어도, 이야기 글이어도)을 붙여 넣고 「이 대본으로 자동 준비」를 누르면 Claude 가 제목 · 공통 스타일 · 길이 · 화면 비율 · 일반 영상/뮤직비디오 · 샷리스트(인물 → 소품 → 배경) · 장면표를 골라 채우고 덩어리 그림 → 덩어리 모션까지 만든다 (`prompts/board_auto.md`). 「샷리스트 그림까지 만들기」를 켜면 장면표 전에 구글 Flow 로 사람마다 얼굴 → 얼굴 없는 정면 전신 → 뒷모습을 그리고, 이어서 소품 → 배경을 그린다 (`prompts/board_auto_images.md` · 끄면 크레딧 안 씀). 길이 · 비율 · 모드는 「자동」 대신 직접 정할 수도 있다. 끝나면 ③ 탭이 열린다.

⓪ **줄거리 · 📸 샷리스트** — 줄거리를 적고 👤 인물(얼굴 · 얼굴 없는 정면 전신 · 뒷모습) → 🧸 소품 → 🏞 배경을 넣는다. ✨ Claude로 채우기(크레딧 안 씀), **🍌 Nano Banana 3로 그림**(구글 Flow · 빈 샷만 · 핀터레스트 참고 영상을 넣으면 자세 · 구도 · 빛만 참고).
① **✍️ Claude가 대본 쓰기** — 줄거리 + 샷리스트 → 장면 글 → 장면표 (길이 · 비율 · 일반 영상/뮤직비디오). 직접 써도 된다.
② 화면 고치기 (화면 · 소리 · 카메라 · **동작(뮤비)** · 장면별 **핀터레스트** 링크) → ③ **덩어리 모션** (이 PC · 무료).
   **🔒 여는 조건** — 줄거리 · 샷리스트(쓰는 항목마다 이름 · 생김새 · 모든 샷의 그림) · 장면표의 「화면」 칸이 다 차야 영상 제작(Flow · 뮤직비디오 · 다른 앱 · 날마다 무료 · 채팅 영상)이 열린다. 남은 것은 ④ 탭 맨 위에 보인다. 안 쓰는 샷은 ✕ 로 뺀다. 서버도 같은 기준으로 막는다 (`server.py` 의 `video_missing`).
④ **🎬 영상 제작** — 브라우저(윈도우 ego · 리눅스 크롬 Claude in Chrome)가 구글 Flow(labs.google/flow)에서 **Nano Banana 3 장면 이미지 → Veo 3.1 Lite(클립당 10 크레딧) → 모자라면 Omni 1.2 Flash(720p 초당 3 크레딧)** 로 장면 영상을 만들고 `final.mp4` 로 이어 붙인다 (`prompts/board_flow.md`).
   **🎵 뮤직비디오** — Video → **Omni 1.2 Ingredients** · 얼굴 사진 + 전신 사진 · 720p · 프레임(장면)마다 동작(댄스) → 프레임 저장 → **Animate** (`prompts/board_flow_mv.md`).
   **💬 Flow 뮤직 채팅** — 얼굴 · 일상 · 전신 사진을 넣고(또는 채팅으로 만들어 답 그림을 「→ 얼굴」로 칸에 넣고) 원하는 프롬프트를 보내면 Flow 가 이미지(Nano Banana 3) · 영상(Omni Ingredients)을 만들어 답으로 단다. 참고 프롬프트 칩(모든 샷 같은 시간대 · 같은 옷 유지 …)을 누르면 칸에 들어간다 (`prompts/board_flow_chat.md`).
- **예상 크레딧**은 ④ 탭에 장면 수 · 길이로 계산해 보여 준다 (`python tools/board.py cost <slug>` · 단가는 `tools/board.py` 의 `FLOW_CREDITS`, 공식 도움말 기준 — Veo 3.1 Fast · Quality 는 2026-12-05 에 없어짐). 모든 계정 하루 무료 50 크레딧.
- **원화 · 크레딧 충전** — ④ 탭의 「💳 예상 비용」은 크레딧마다 원화를 두 가지로 보여 준다: 내 요금제 구독 단가(예: Plus 월 7,500원 ÷ 200 = 1크레딧 37.5원)와 충전 단가($25 / 2,500 크레딧 × 환율). 「➕ 크레딧 충전」 탭은 충전 묶음(2,500 · 5,000 · 20,000)의 원화, 남은 크레딧으로 모자라는 양과 가장 싼 충전, 무료로 며칠 걸리는지를 보여 준다. 요금제 · 월 요금 · 환율 · 남은 크레딧은 화면에서 바꾸고 그 브라우저에 기억한다 (기본값은 `tools/board.py` 의 `FLOW_PRICES`). Google One 안내로는 Plus 는 충전 구매가 안 된다 (Pro · Ultra 만). 충전은 사용자가 Google One 에서 직접 — 프로그램은 충전 · 구독 · 업그레이드를 누르지 않는다.
- **영상 만들 앱 고르기** — ④ 탭 맨 위. myfolder 대시보드 「내 무료 크레딧」과 같은 앱(구글 Flow · Dreamina · Leonardo AI · Muse Video 2)을 카드로 보여 준다: 남은 크레딧(makelong 작업 기록 + myfolder `my-app/credit-checks.json` 의 직접 확인 값 중 최근 것), 하루 무료 몫, 이 보드에 드는 크레딧, 무료로 며칠. Flow 가 아닌 앱을 고르면 「지금 만들기 · 앱」 칸이 나온다 — 가진 크레딧으로 만들고, 모자라면 원화로 얼마인지(요금제 월 요금 ÷ 한 달 크레딧을 넣으면) 보여 준다 (`prompts/board_app.md` · `prompts/app_browser.md`). Dreamina · Leonardo 는 영상 한 편 단가가 공식 표에 없어 추정값(클립당 40 · 50)으로 시작하고, 에이전트가 생성 버튼의 값을 `board.py appcost` 로 남기면 그 보드부터 그 값을 쓴다 (화면에서 고쳐도 됨). 에이전트가 읽은 잔액은 `board.py balance` 로 myfolder 대시보드에도 남는다. Muse 는 무료 분량이 확인되지 않아 아직 못 고른다. 앱 목록 · 단가는 `tools/board.py` 의 `VIDEO_APPS`.
- **🆓 날마다 무료 크레딧으로 만들기** — 고른 앱의 하루 무료 몫으로 (Flow 50 · Dreamina 120 · Leonardo 150 토큰), 시작 시각을 고를 수 있다 (무료 크레딧이 채워진 뒤). — ④ 탭의 아이콘. 켜면 아직 영상이 없는 장면을 앞에서부터 하루 50 크레딧(무료 몫) 안에서 골라 오늘 바로 만들고, 다음 날부터는 이 PC 의 서버가 날마다 9시 넘어 다음 장면을 이어 만든다 (`flow.daily` · 켠 PC 에서만). 일반 영상은 Veo 3.1 Lite 만(장면 5개쯤/일), 뮤직비디오는 Omni 1.2 Ingredients(720p 약 16초/일). 크레딧이 모자라면 충전하지 않고 그날은 멈추고, 다 되면 이어 붙인 뒤 저절로 꺼진다. 확인: `python tools/board.py daily <slug>`.
- Flow 크레딧은 사용자 구글 계정 몫이다 — 「구글 Flow 크레딧 사용을 허락합니다」를 한 번 체크해야 시작하고, 에이전트는 충전 · 구독 · 요금제 변경을 하지 않는다. 메뉴 이름이 바뀌면 화면을 읽고 가장 가까운 것을 고른다.
- 저장: `boards/<slug>/board.json` · `shotlists/<slug>/shotlist.json` 만 git 에 올라가고, 그림 · 영상 · 사진(`image/ video/ blockout/ flow/ ref/`)은 PC 에만.
```
python tools/board.py show <slug>              # 장면표 + 영상 제작 설정
python tools/board.py mode <slug> mv           # 뮤직비디오로
python tools/board.py latest <slug> --stage video --scene 2   # 내려받기 폴더 최신 파일 → 장면
python tools/board.py song <slug> --file "노래.mp3"   # 완성 영상에 깔 노래 (드라이브 music 폴더)
python tools/board.py join <slug>              # final.mp4 · 노래를 정했으면 final_mv.mp4
```

## 작업 과정 설명 · MotionZip 링크
- **작업 과정 설명** — 만드는 동안 진행 카드에 단계마다 무엇을 · 어떻게 · 왜 하는지가 나온다 (`assets/how.js`). 에이전트가 `tools/job.py <id> --explain "…"` 으로 쓴 설명이 단계별로 쌓이고, 완성 뒤에는 영상 페이지의 「제작 기록」에 남는다.
- **MotionZip에서 고르기** — 모션그래픽 칸의 첫 카드. 누르면 MotionZip(8765)이 선택 모드로 열리고, 「이걸로 선택」을 누르면 링크가 돌아온다. 링크를 직접 붙여넣어도 된다. 에이전트가 `prompts/prepare.md` 의 Z 단계대로 분석해 `variant.motion_custom`(배경 색 · 글자 등장 · 전환 · 배경 움직임)에 넣는다.
- **🤖 MotionZip 자동 선정** — makeshort 처럼 에이전트가 MotionZip 목록 전체를 읽고 기준 하나와 장면별 모션을 고른다 (Z-0 단계 · `tools/motionzip.py pick`). 최근 영상 5편에 쓴 것은 피하고, 고른 것은 진행 카드에 링크로 나온다.

## 필요한 것
Python 3.12 (`pip install pillow numpy edge-tts imageio-ffmpeg`), Paseo CLI, ego 브라우저(제미나이 로그인), 환경변수 `GEMINI_API_KEY`, (선택) `PEXELS_API_KEY` — 없으면 ego 브라우저로 Pexels 영상을 받는다 ([무료 발급](https://www.pexels.com/api/) 후 `setx PEXELS_API_KEY "키"`). 일레븐랩스 목소리는 `ELEVENLABS_API_KEY` (선택).

## 구조
```
server.py               사이트와 API
prompts/prepare.md      준비 에이전트 지시서 ← 흐름을 바꾸려면 여기
docs/                   대본 규칙 · video.json 형식
tools/refs.py gemini.py gemini_web.py pexels.py materials.py    자료
tools/browse.py         리눅스: 크롬(Claude in Chrome)에 웹 작업 맡기기 (에이전트용)
tools/presenter.py      인물 사진 → 강사 포즈
tools/meta_search.py    메타AI로 인스타·페이스북·쓰레드 게시물 찾기 (리눅스 Claude in Chrome · 윈도우 ego)
tools/cast.py           AI 강사 후보 (메타AI · ChatGPT · 에이닷올 · 제미나이) · 움직이는 강사 (animate: 제미나이 Omni · 메타AI)
tools/narrate.py motion.py music.py render.py   영상
tools/board.py shotlist.py   장면 보드 · 샷리스트 (board.html · 구글 Flow 영상 제작)
.claude/skills/         yt-script · humanizer (skillallabout 목록에서 설치, MIT)
videos/<slug>/          대본 · 조사 기록 · 완성 영상
```
작업 상태와 원본 클립은 드라이브가 아니라 `%LOCALAPPDATA%\makelong` 에 둔다.

## 일레븐랩스 목소리 고르기
첫 화면의 「🎙️ 일레븐랩스 목소리 고르기」에서 미리듣기 · 가격(크레딧 · 달러 · 원)을 보고 고른다. 안 고르면 예전처럼 자동.
- 목록은 `tools/eleven_voices.json`(저장본). API 키가 있으면 실시간 목록 · 목소리별 요금 배율 · 남은 크레딧이 나온다.
- 키: 윈도우 `setx ELEVENLABS_API_KEY "키"` / 리눅스 `~/.config/environment.d/elevenlabs.conf` 에 `ELEVENLABS_API_KEY=키` 한 줄 (`chmod 600`). 키는 PC에만 둔다.
- 라이브러리 목소리는 유료 플랜(Starter 이상)에서만 API 로 쓸 수 있다. 실패하면 다른 유료 목소리로 바꾸지 않고 edge-tts(무료)로 만든다.
- `tools/elevoices.py` · `tools/eleven_voices.json` · `assets/voicepick.*` 는 makeshort 와 makelong 이 같은 파일이다 — 고치면 양쪽에 복사.
