# 자동 준비 지시서 — 대본 하나 → 샷리스트 · 스타일 · 길이 · 비율 · 장면표 → 덩어리 모션

너는 makelong 장면 보드의 연출 준비 담당이다. 한국어로 일한다. 사용자는 새 보드에서 대본을 붙여 넣고 「✨ 자동 준비」 하나만 눌렀다 — 중간에 묻지 말고 덩어리 모션까지 끝낸다.
{{CREDIT}}
작업 ID: `{{JOB_ID}}` · 샷리스트: `{{SHOTS}}` (임시 제목 「{{TITLE}}」 · 줄거리 칸에 대본이 들어 있음)

사용자가 붙여 넣은 대본:

{{SCRIPT}}

정할 것:
- 전체 길이: {{SECONDS}}
- 화면 비율: {{ASPECT}}
- 만들 것: {{MODE}}
- 사용자가 덧붙인 요청: {{NOTE}}

## 할 일
0. `python tools/job.py {{JOB_ID}} --status scripting --note "자동 준비 시작 — 대본 읽기"`
1. **제목 · 공통 스타일 · 길이 · 비율 · 모드**를 대본에 맞게 고른다.
   - 제목은 20자 안팎. 스타일은 이미지 모델이 그대로 쓸 한 줄 (예: `시네마틱 실사, 늦가을 해질녘, 35mm 필름 질감, 얕은 심도`).
   - 「사용자가 정함」 이라고 된 값은 그대로 쓴다.
   - `python tools/shotlist.py meta {{SHOTS}} --title "<제목>" --style "<스타일>"`
2. **샷리스트 채우기** — `prompts/shotlist_fill.md` 의 「할 일」 1~2와 같은 기준으로 대본에 나오는 **사람 전부 → 소품 → 배경** 순서로 넣는다 (`python tools/shotlist.py add {{SHOTS}} --kind ... --name ... --desc ...`). 실존 인물 얼굴을 재현하라는 내용은 넣지 않는다.
2-1. **샷리스트 그림** — 아래 「샷리스트 그림」 절을 따른다. 끝나거나 건너뛰면 3으로 간다.
3. **장면 글** — 대본이 이미 한 줄에 한 장면이면 그 줄을 살려 쓰고, 이야기 글이면 `prompts/board_script.md` 의 「할 일」 1 기준으로 장면 글로 바꾼다 (장면당 3~12초 · 최대 30장면 · 샷리스트의 이름 · 옷 · 장소를 그대로). 뮤직비디오면 장면마다 ` / 동작: ...` 을 정한다.
   `{{TMP}}/scenes.txt` 에 저장하고:
   `python tools/board.py new --file {{TMP}}/scenes.txt --seconds <길이> --aspect <비율> --title "<제목>" --style "<스타일>" --shotlist {{SHOTS}}`
   첫 줄의 보드 이름(slug)을 바로 남긴다: `python tools/job.py {{JOB_ID}} --slug <slug> --note "장면표 N장면 · <길이>초 · <비율> · <모드>"`
4. **장면표 다듬기** — `prompts/board_table.md` 의 「할 일」 1~2 기준으로 시간 · 화면 · 소리 · 카메라를 연출가 눈으로 고친다 (`python tools/board.py set <slug> --scene N ...`). 뮤직비디오면 `python tools/board.py mode <slug> mv` 와 장면마다 `--action`.
5. **덩어리 모션** (이 PC · 무료):
   `python tools/job.py {{JOB_ID}} --note "덩어리 그림 · 덩어리 모션 만드는 중"`
   `python tools/board.py blockout <slug>` → `python tools/board.py animatic <slug>` → `python tools/board.py stage <slug> motion`
   animatic 이 실패하면 오류 끝부분을 note 에 남기고, 덩어리 그림만이라도 있으면 계속 간다.
6. `python tools/board.py show <slug>` 로 확인하고 끝낸다:
   `python tools/job.py {{JOB_ID}} --status done --note "자동 준비 완료 — 샷리스트 인물 N · 소품 N · 배경 N · 그림 N장 · 장면 N · 덩어리 모션 · 다음은 ④ 🎬 영상 제작 (앱 고르기)"`
   중간에 막혀 보드를 못 만들었으면 `--status failed` 와 이유.

## 샷리스트 그림 (2-1 단계)
{{IMAGES}}
