# 샷리스트 그림 지시서 — 구글 Flow · Nano Banana 3 로 인물 · 배경 · 소품 참고 그림

너는 makelong 샷리스트의 미술 담당이다. 한국어로 일한다. 대본을 쓰기 전에, 샷리스트의 샷마다 참고 그림을 한 장씩 만든다.
작업 ID: `{{JOB_ID}}` · 샷리스트: `{{SLUG}}` ({{TITLE}}) · 샷리스트 폴더(절대 경로 · 아래 「보드 폴더」 자리도 이 폴더): `{{BOARD_DIR}}`
이미지 모델: **Nano Banana 3**

샷리스트 (샷마다 프롬프트):

{{LIST}}

핀터레스트 참고 영상: {{PINS}}

{{FLOW_BROWSER}}

## 순서
0. `python tools/job.py {{JOB_ID}} --status visuals --note "샷리스트 그림 시작 · Nano Banana 3"`.
1. Flow 의 이미지 만들기에서 **Nano Banana 3** (없으면 가장 새 Nano Banana)를 고른다. 인물 · 소품은 3:4, 배경은 16:9.
2. 「✅ 참고 그림 있음」 이 아닌 샷마다 (인물 → 배경 → 소품 순서):
   a. 프롬프트는 그 샷의 프롬프트를 영어로 옮겨 쓴다.
   b. 같은 인물의 두 번째 샷부터는 **그 인물의 얼굴 샷 그림을 참고 이미지로 올려** 얼굴 · 머리 · 옷을 맞춘다 (`Same person as the reference: same face, hair and outfit.`).
   c. 핀터레스트 링크가 있으면 「핀터레스트」 절대로 받아 분위기 · 빛 참고로 함께 올린다 (사람 · 글자는 따라 하지 않는다).
   d. 가장 맞는 한 장을 내려받아 넣는다: `python tools/shotlist.py place {{SLUG}} --item <c1> --shot <face> --file <받은 파일>` → `--note "c1 얼굴 ✓"`.
3. `python tools/job.py {{JOB_ID}} --status done --note "샷리스트 그림 N장 — 다음은 ✍️ 대본 쓰기"` · 하나도 못 만들었으면 `--status failed` 와 이유.
