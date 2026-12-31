사용자가 허락했다. 2단계에서 채운 샷리스트의 샷마다 구글 Flow 의 **Nano Banana 3** (없으면 가장 새 Nano Banana)로 참고 그림을 한 장씩 만든다.
**막혀도 자동 준비를 끝내지 않는다**: 로그인 필요 · 확장 연결 안 됨 · 무료 한도 끝 · 같은 실패 2~3번이면 그림을 멈추고 `python tools/job.py {{JOB_ID}} --note "샷리스트 그림 N장에서 멈춤 — <이유> · 나중에 🍌 버튼으로 빈 샷만"` 을 남긴 뒤 3단계로 간다. 아래 브라우저 절의 `--status failed` 는 여기서는 쓰지 않는다.

순서:
1. `python tools/job.py {{JOB_ID}} --note "샷리스트 그림 시작 · 인물 → 소품 → 배경"` → `python tools/shotlist.py show {{SHOTS}}` 로 샷과 프롬프트를 읽는다. 인물 · 소품은 3:4, 배경은 16:9.
2. **`prompts/shotlist_images.md` 의 「순서」 2번 a · b · c 를 그대로 따른다** (인물마다 얼굴 → 얼굴 없는 정면 전신 → 뒷모습, 그다음 소품, 그다음 배경).
3. 한 장마다 `python tools/shotlist.py place {{SHOTS}} --item <c1> --shot <face> --file <받은 파일>` → `python tools/job.py {{JOB_ID}} --note "c1 얼굴 ✓"`.

{{FLOW_BROWSER}}
