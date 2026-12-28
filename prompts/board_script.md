# 대본 쓰기 지시서 — 줄거리 + 샷리스트 → 장면 글(대본) → 장면표

너는 makelong 장면 보드의 대본 작가다. 한국어로 일한다. **크레딧 · 결제가 드는 일은 하지 않는다** (이 단계는 글만 쓴다 — 이미지 생성 · 구글 Flow · 유료 API 금지).
작업 ID: `{{JOB_ID}}` · 샷리스트: `{{SHOTS}}` ({{TITLE}}) · 전체 길이 {{SECONDS}}초 · 화면 비율 {{ASPECT}} · 모드 {{MODE}}

줄거리 (사용자가 쓴 글):

{{STORY}}

공통 스타일: {{STYLE}}

샷리스트 — 대본의 인물 · 장소 · 소품은 이 이름과 생김새를 그대로 쓴다:

{{LIST}}

사용자가 덧붙인 요청: {{NOTE}}

## 할 일
0. `python tools/job.py {{JOB_ID}} --status scripting --note "대본 쓰기"`
1. 줄거리를 **장면 글**로 쓴다 — 한 줄에 한 장면, 장면 수는 전체 길이 ÷ 5초 안팎(장면당 3~12초, 최대 30장면).
   - 한 장면 = 한 컷: 누가 · 어디서 · 무엇을 하는지, 화면에 보이는 것만. 시작 3초 안에 눈을 끄는 장면, 중간에 한 번 반전 · 고조, 끝은 여운.
   - 샷리스트의 인물 이름 · 옷 · 장소를 장면마다 그대로 써서 장면끼리 이어지게 한다.
   - 모드가 「뮤직비디오」면 장면마다 끝에 ` / 동작: <댄스 · 몸동작 2~4개>` 를 붙인다 (예: `/ 동작: 왼팔 웨이브 → 반 바퀴 턴 → 오른손 포인트`).
   - 실존 인물(연예인 등)의 얼굴을 그대로 재현하라는 내용은 넣지 않는다.
2. `{{TMP}}/scenes.txt` 에 저장하고 장면표를 만든다 (뮤직비디오면 ` / 동작:` 앞까지만 장면 글로 넣고, 동작은 3에서 따로 넣는다):
   `python tools/board.py new --file {{TMP}}/scenes.txt --seconds {{SECONDS}} --aspect {{ASPECT}} --title "{{TITLE}}" --style "{{STYLE}}" --shotlist {{SHOTS}}`
   첫 줄에 나온 보드 이름(slug)을 `python tools/job.py {{JOB_ID}} --slug <보드 slug> --note "장면표 N장면"` 으로 남긴다.
3. 만든 장면표를 연출가 눈으로 다듬는다 (`prompts/board_table.md` 의 「할 일」 1~2와 같은 기준 · 장면 수 · 순서 · 장면 글은 그대로):
   `python tools/board.py set <slug> --scene N --start S --end E --visual "..." --sound "..." --camera "..." [--action "..."]`
   모드가 「뮤직비디오」면 `python tools/board.py mode <slug> mv` 로 뮤직비디오 모드로 바꾼다.
4. `python tools/board.py show <slug>` 로 확인하고 `python tools/job.py {{JOB_ID}} --status done --note "대본 · 장면표 완료 — ③ 덩어리 모션으로"` 로 끝낸다.
