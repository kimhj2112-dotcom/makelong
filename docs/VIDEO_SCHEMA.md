# video.json 형식 — `videos/<slug>/video.json`

```json
{
  "slug": "2026-12-04-ai-jobs", "date": "2026-12-04", "topic": "주제", "title": "유튜브 제목", "minutes": 8,
  "variant": { "…": "지시서의 JSON 그대로" },
  "refs": [{ "url": "참조 영상", "learned": "배운 구성" }],
  "scenes": [{
    "section": "장이 시작되는 장면에만 (유튜브 챕터가 된다)",
    "narration": "읽을 글 50~130자",
    "graphic": { "type": "counter", "value": "47%", "label": "설명", "keyword": "강조할 단어", "source": "자료 이름" },
    "footage": { "query": "empty office", "count": 1 }
  }],
  "ref_graphics": [{ "at": "1:20", "original": "참조 영상의 그래픽", "ours": "바꾼 내용", "scene": 7 }],
  "song": { "title": "첫 칸", "style": "Korean indie pop, warm female vocal, 112 bpm", "lyrics": "[Verse]\n…" },
  "description": "유튜브 설명", "hashtags": ["#…"], "sources": [{ "title": "", "url": "" }], "notes": []
}
```
`footage.clips` · `estimate` · `render` 는 도구가 채운다. 직접 만든 사진은 `footage.image: "images/a.png"`.
`footage` 가 없으면 움직이는 그라데이션 배경. `graphic` 이 없으면 영상과 자막만. 8초가 넘는 영상 장면은 `count: 2`.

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

`keyword` 는 화면 글자 안에 있는 단어일 때 노란색이 된다. 수치 그래픽에는 `source` 를 꼭 넣는다.
