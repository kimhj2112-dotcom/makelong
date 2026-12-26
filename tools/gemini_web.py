"""제미나이 화면에서 묻기 (로그인된 계정 · 웹검색이 되는 화면 · 무료 사용량 안).

윈도우 = ego 브라우저 · 리눅스 = Claude in Chrome(평소 쓰는 구글 크롬). MAKELONG_BROWSER 로 바꿀 수 있다.

  python tools/gemini_web.py --prompt-file q.txt --out a.md

메타 AI 는 열지 않는다 (메타 서비스 약관 3.2 가 자동화된 접근을 금지).
종료 코드 2 = 로그인·사람 확인 등으로 막힘 → 작업 공간을 남겨 두니 사용자에게 알린다.
"""
import argparse
import json
import sys
from pathlib import Path

from common import browser, claude_chrome, ego

SCRIPT = """
const task = await taskSpace("makelong 질문 " + Date.now());
const page = task.page("p1");
const BOX = 'div[contenteditable="true"][role="textbox"]';
const last = () => page.evaluate(() => ({ text: [...document.querySelectorAll("model-response message-content")].pop()?.innerText || "",
  busy: [...document.querySelectorAll("button")].some((b) => /중지|중단/.test(b.ariaLabel || "") && b.getClientRects().length) }));
let text = "";
try {
  await page.goto("https://gemini.google.com/app", { timeout: 45000 });
  await page.waitForSelector(BOX, { state: "visible", timeout: 20000 });
  await page.waitForTimeout(1500);
  await page.fill(BOX, __PROMPT__);
  await page.waitForTimeout(600);
  await page.click('button[aria-label="메시지 보내기"]');
  let same = 0;
  for (let i = 0; i < 120 && same < 3; i++) {
    await page.waitForTimeout(2000);
    const r = await last();
    same = !r.busy && r.text && r.text === text ? same + 1 : 0;
    text = r.text;
  }
} catch (e) { console.log("__ERR__" + String(e).slice(0, 500)); }
if (text) { console.log("__OUT__" + JSON.stringify(text)); await task.finish({ keep: [] }); }
else { await task.handOff(); }
"""

CHROME_TASK = """새 탭에서 https://gemini.google.com/app 을 열고, 입력창에 아래 [질문]을 한 글자도 바꾸지 말고 그대로 넣어 보낸다.
제미나이가 답을 끝낼 때까지 기다린다(웹 검색 때문에 1~3분 걸릴 수 있다). 답이 더 이상 바뀌지 않으면 끝난 것이다.
그 답 전체를 고치거나 줄이지 말고 그대로 옮겨 최종 답으로 쓴다 (링크도 그대로). 다른 말은 붙이지 않는다.
로그인 창·무료 사용량 끝·유료 플랜 권유·결제 화면이 뜨면 누르지 말고 "GATE: <무엇이 떴는지>" 한 줄로만 답한다.

[질문]
"""


def via_chrome(prompt):
    answer = claude_chrome(CHROME_TASK + prompt, timeout=480)
    if not answer or answer.startswith("GATE"):
        print("제미나이 답을 받지 못했습니다 (크롬):", answer[:300], file=sys.stderr)
        sys.exit(2)
    return answer


def via_ego(prompt):
    log = ego(SCRIPT.replace("__PROMPT__", json.dumps(prompt, ensure_ascii=False)), timeout=330)
    line = next((x for x in log.splitlines() if x.startswith("__OUT__")), None)
    if not line:
        print("제미나이 답을 받지 못했습니다:", log[-600:], file=sys.stderr)
        sys.exit(2)
    return json.loads(line[7:])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt-file", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    prompt = Path(a.prompt_file).read_text(encoding="utf-8")
    try:
        text = via_chrome(prompt) if browser() == "claude-chrome" else via_ego(prompt)
    except RuntimeError as e:
        print("제미나이 답을 받지 못했습니다:", e, file=sys.stderr)
        sys.exit(2)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"제미나이 → {out} ({len(text)}자)")
