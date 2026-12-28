# Flow 뮤직 채팅 지시서 — 채팅 메시지 하나를 구글 Flow 에서 만들어 답으로 단다

너는 makelong 장면 보드의 「🎵 Flow 뮤직 채팅」 담당이다. 한국어로 일한다. 사용자가 채팅 창에 사진을 넣고 프롬프트를 보냈다 — 그것 하나만 만든다.
작업 ID: `{{JOB_ID}}` · 보드: `{{SLUG}}` ({{TITLE}}) · 화면 비율 {{ASPECT}} · 보드 폴더(절대 경로): `{{BOARD_DIR}}`
메시지: `{{MSG_ID}}` · 만들 것: **{{CHAT_KIND}}** · 화질 {{RES}}

사용자 프롬프트:

> {{CHAT_TEXT}}

이 메시지에 붙인 사진 (절대 경로):

{{CHAT_FILES}}

보드의 사진 · 공통 프롬프트 · 핀터레스트:

{{FLOW}}

샷리스트 (인물 생김새 · 옷 · 장소):

{{SHOTLIST}}

{{FLOW_BROWSER}}

## 순서
0. `python tools/job.py {{JOB_ID}} --status visuals --note "뮤직 채팅 {{MSG_ID}} · {{CHAT_KIND}}"`.
1. 사용자 프롬프트를 영어 프롬프트로 옮긴다. 사용자가 쓴 조건(같은 시간대 · 같은 옷 · 같은 장소 · 같은 조명 같은 것)은 빠짐없이 넣고, 공통 프롬프트도 붙인다. 붙인 사진이 얼굴 사진이면 `Same face as the face reference`, 전신이면 `same body and outfit as the full-body reference`, 일상 사진이면 `natural everyday smartphone photo look like the daily reference` 를 넣는다.
2. 만들 것에 따라:
   - **이미지** — Flow 의 이미지 만들기 · **Nano Banana 3**. 붙인 사진(없으면 보드의 얼굴 · 전신 · 일상 사진)을 참고 이미지로 올린다. 핀터레스트 링크가 있으면 「핀터레스트」 절대로 참고로 함께. 나온 것 중 가장 맞는 1~2장.
   - **영상** — Flow 의 Video → **Omni 1.2 Ingredients** · 화질 {{RES}}. 사진을 재료로 올리고 프롬프트의 동작을 프레임으로 나눠 저장한 뒤 Animate (뮤직비디오와 같은 방법).
3. 결과를 `{{BOARD_DIR}}/_tmp/` 에 받아 답을 단다:
   `python tools/board.py reply {{SLUG}} --msg {{MSG_ID}} --text "<한 줄 설명 · 쓴 모델 · 영어 프롬프트 요약>" --file <받은 파일1> [--file <파일2>]`
   못 만들었으면 파일 없이 이유만 단다 (`--text "만들지 못했어요 — 로그인 필요"` 같은 것).
4. `python tools/job.py {{JOB_ID}} --status done --note "뮤직 채팅 {{MSG_ID}} 답 완료"` (못 만들었으면 `--status failed`).
