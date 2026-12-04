# makelong · 롱폼 영상 작업실

`start.bat` 더블클릭 → http://localhost:8773

**🎬 롱폼 만들기**를 한 번 누르면 끝까지 이어진다 (3분 영상에 30분쯤).

주제 선정(제미나이 · 메타 AI) → 유튜브 참조 영상 → 제미나이 분석·초안 → 메타 AI 수정 → Claude 검수 → 글쓰기 스킬 → 모션그래픽 → Pexels 영상 → 제미나이 노래(드라이브 `music`) → 1920×1080 영상 · 자막 · 챕터 → 윈도우 알림.

원할 때만: 주제 직접 적기, 참조 영상 직접 고르기, 생성 버전 고정, 「장면을 먼저 확인하고 만들기」.

## 필요한 것
Python 3.12 (`pip install pillow numpy edge-tts imageio-ffmpeg`), Paseo CLI, ego 브라우저(메타 AI 로그인), 환경변수 `GEMINI_API_KEY`, `PEXELS_API_KEY` ([무료 발급](https://www.pexels.com/api/) 후 `setx PEXELS_API_KEY "키"`). 일레븐랩스 목소리는 `ELEVENLABS_API_KEY` (선택).

## 구조
```
server.py               사이트와 API
prompts/prepare.md      준비 에이전트 지시서 ← 흐름을 바꾸려면 여기
docs/                   대본 규칙 · video.json 형식
tools/refs.py gemini.py meta_ai.py pexels.py    자료
tools/narrate.py motion.py music.py render.py   영상
.claude/skills/         yt-script · humanizer (skillallabout 목록에서 설치, MIT)
videos/<slug>/          대본 · 조사 기록 · 완성 영상
```
작업 상태와 원본 클립은 드라이브가 아니라 `%LOCALAPPDATA%\makelong` 에 둔다.
