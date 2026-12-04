# makelong · 롱폼 영상 작업실

`start.bat` 더블클릭 → http://localhost:8773

1. **주제**를 적고 「참조 영상 찾기」 → 제미나이가 찾은 관련 유튜브 영상을 조회수 순으로 5개 보여 준다 (링크 직접 추가 가능, 3개까지 선택).
2. **생성 버전** 5가지(이야기 형식 · 모션그래픽 · 배경음악 · 목소리 · 영상 재료)와 길이를 고르고 「영상 준비하기」.
3. Paseo로 Claude가 실행된다: 제미나이 영상 분석·초안 → 메타 AI(ego 브라우저) 수정 → Claude 검수 → 글쓰기 스킬 → 모션그래픽 → Pexels 영상 수집 → 제미나이 노래 (드라이브 `music` 폴더에 mp3 저장).
4. 준비가 끝나면 **윈도우·브라우저 알림** → 장면을 살펴보고 「영상 생성」 → 1920×1080 영상 · 자막 · 유튜브 챕터.

## 필요한 것
Python 3.12 (`pip install pillow numpy edge-tts imageio-ffmpeg`), Paseo CLI, ego 브라우저(메타 AI 로그인), 환경변수 `GEMINI_API_KEY`. 일레븐랩스 목소리는 `ELEVENLABS_API_KEY` (선택).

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
