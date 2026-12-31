# video.json 형식 — `videos/<slug>/video.json`

```json
{
  "slug": "2026-12-04-ai-jobs", "date": "2026-12-04", "topic": "주제", "title": "유튜브 제목", "minutes": 8,
  "variant": { "…": "지시서의 JSON 그대로", "template_overrides": { "motion": "템플릿 때문에 바꾼 값만 (선택)" } },
  "template": { "url": "템플릿 링크 (있을 때만)", "aspects": ["structure", "pace"], "summary": "분석 요약 2줄" },
  "motionzip": { "url": "MotionZip 링크 (고른 경우만)", "title": "이름", "summary": "무엇을 어떻게 옮겼는지" },
  "plan": { "summary": "한 줄 기획 (참고 자료가 있을 때)", "materials": [{ "name": "파일 이름·링크", "used": "어디에 어떻게 썼는지" }] },
  "presenter": { "name": "강사 이름", "poses": { "front": "presenter/front.png", "explain": "presenter/explain.png" }, "keyed": ["explain"] },
  "refs": [{ "url": "참조 영상", "learned": "배운 구성" }],
  "scenes": [{
    "section": "장이 시작되는 장면에만 (유튜브 챕터가 된다)",
    "narration": "읽을 글 50~130자",
    "graphic": { "type": "counter", "value": "47%", "label": "설명", "keyword": "강조할 단어", "source": "자료 이름" },
    "footage": { "query": "empty office", "count": 1 },
    "presenter": { "mode": "stage", "pose": ["point", "explain"] }
  }],
  "ref_graphics": [{ "at": "1:20", "original": "참조 영상의 그래픽", "ours": "바꾼 내용", "scene": 7 }],
  "song": { "title": "첫 칸", "style": "Korean indie pop, warm female vocal, 112 bpm", "lyrics": "[Verse]\n…" },
  "description": "유튜브 설명", "hashtags": ["#…"], "sources": [{ "title": "", "url": "" }], "notes": []
}
```
`footage.clips` · `estimate` · `render` 는 도구가 채운다. 직접 만든 사진은 `footage.image: "images/a.png"`.
사용자가 준 사진·영상: `materials.py image` → `footage.image`, `materials.py cut` → `footage.clips: [{"file": "user/x.mp4", "by": "사용자 제공"}]` (`query` 없이).
`footage` 가 없으면 움직이는 그라데이션 배경. `graphic` 이 없으면 영상과 자막만. 8초가 넘는 영상 장면은 `count: 2`.

## 모션그래픽 덮어쓰기 (`variant.motion_custom`)
MotionZip 링크를 참조할 때 기본 스타일(`variant.motion`) 위에 덮어쓴다. 넣은 칸만 바뀐다. `check.py` 가 값을 검사한다.
| 칸 | 값 |
|---|---|
| `bg` | 배경 그라데이션 어두운 색 3개 `["#101830", "#28104a", "#081020"]` |
| `panel` | 글자 뒤 판 색 (어두운 색) |
| `font` | `sans` · `serif` |
| `enter` | 글자 등장: `pop` · `slam` · `slide` · `glitch` · `fadeup` |
| `trans` | 챕터 전환: `wipe` · `slide` · `block` · `cut` · `fade` |
| `effect` | 배경 움직임: `particles` · `grid` · `scan` · `shapes` · `rays` · `none` |

장면 하나만 바꾸려면 장면에 `"motion": {"effect": "particles", "enter": "slam", "trans": "block"}` (이 세 칸만). 자동 선정이면 `motionzip` 은 `{"auto": true, "picks": [{"id", "title", "why"}], "summary"}`.

## 강사 (`presenter`)
`tools/presenter.py` 가 `presenter` 칸(포즈 → PNG)을 채운다. `keyed` 는 배경이 투명한 포즈, 나머지는 둥근 사진 카드로 보인다. `move` 포즈(`presenter/move.webm`, `--move`)는 배경을 뺀 움직이는 강사 영상으로, 장면 길이만큼 반복해 겹친다 (`pip` 에서는 정지 포즈로 바뀐다).
장면의 `presenter.mode`:
| mode | 화면 | 같이 쓰는 그래픽 |
|---|---|---|
| `stage` | 오른쪽에 서서 설명 (그래픽·자막은 왼쪽으로 비켜섬) | `prompt` · `board` · `lower` · 없음 |
| `full` | 가운데 크게 (인사·마무리) | `lower` · 없음 |
| `pip` | 오른쪽 아래 둥근 작은 화면 | 아무거나 |
`pose` 가 목록이면 자막 한 줄마다 번갈아 바뀐다. 말하는 동안 살짝 끄덕이고, 강사가 처음 나오는 장면에서는 옆에서 밀려 들어온다.


## graphic 종류
| type | 필드 | 쓰임 |
|---|---|---|
| `title` | text, kicker?, sub? | 오프닝 큰 제목 |
| `chapter` | text, no? | 장 시작 |
| `lower` | text | 영상 위 짧은 문구 |
| `counter` | value("3,200만 명"), label | 숫자 하나가 올라감 |
| `bars` | title, items[{label, value}], unit | 비교 막대 (6개까지) |
| `line` | title, points[{label, value}], unit | 변화 추세 (10개까지) |
| `ring` | value(0~100), label | 비율 |
| `versus` | a{name, value}, b{name, value} | 맞비교 |
| `list` | title, items["…"] | 말하는 동안 차례로 (5개까지) |
| `timeline` | title, items[{when, text}] | 연표 (5개까지) |
| `flow` | title?, steps["…"] | 과정 (4개까지) |
| `quote` | text, by | 인용 |
| `subscribe` | text? | 마지막 장면 |
| `prompt` | text, tool?, title?, result?, result_label?, keyword? | 프롬프트 카드 — 글자가 한 자씩 쳐지고 결과가 이어서 (강사 `stage` 와 짝) |
| `board` | title, items["…"]? | 강의 칠판 — 제목과 요점이 차례로 (5개까지) |

`keyword` 는 화면 글자 안에 있는 단어일 때 노란색이 된다. 수치 그래픽에는 `source` 를 꼭 넣는다.
