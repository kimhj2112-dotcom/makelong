"""사용자의 로그인된 브라우저로 웹 작업 하나 맡기기 (에이전트용).

  python tools/browse.py --task-file task.txt --out answer.md [--timeout 900]

리눅스(기본) = Claude in Chrome: `claude -p --chrome` 이 평소 쓰는 구글 크롬에 새 탭을 열어 작업하고 답을 글로 돌려준다.
윈도우는 ego 브라우저를 쓰므로 이 도구 대신 ego-browser 스킬을 쓴다 (MAKELONG_BROWSER=claude-chrome 이면 윈도우에서도 된다).
예: 템플릿 영상을 열어 0:05 · 0:30 · 1:00 … 장면의 화면 구성·자막·색감·컷 속도를 글로 정리 / 웹 글 읽기.
종료 코드 2 = 실패 (크롬이 꺼짐 · 로그인 벽 · 사람 확인) → 이유를 stderr 에.
"""
import argparse
import sys
from pathlib import Path

from common import browser, claude_chrome

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--task-file", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--timeout", type=int, default=900)
    a = ap.parse_args()
    if browser() != "claude-chrome":
        print("이 PC는 ego 브라우저를 씁니다 (ego-browser 스킬). MAKELONG_BROWSER=claude-chrome 이면 크롬으로 합니다.", file=sys.stderr)
        sys.exit(2)
    task = Path(a.task_file).read_text(encoding="utf-8")
    try:
        answer = claude_chrome(task + "\n\n로그인 벽·사람 확인·결제 화면 때문에 못 하면 \"GATE: <무엇이 떴는지>\" 한 줄로만 답한다.", a.timeout)
    except RuntimeError as e:
        print(e, file=sys.stderr)
        sys.exit(2)
    if not answer or answer.startswith("GATE"):
        print(answer or "답이 비었습니다", file=sys.stderr)
        sys.exit(2)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(answer, encoding="utf-8")
    print(f"크롬 → {out} ({len(answer)}자)")
