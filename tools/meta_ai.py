"""메타 AI · 제미나이에게 묻기 (ego 브라우저 · 로그인된 계정).

  python tools/meta_ai.py --prompt-file q.txt --out videos/<slug>/research/meta_script.md
  python tools/meta_ai.py --site gemini --prompt-file q.txt --out a.md      제미나이 (웹검색이 되는 화면)

종료 코드 2 = 로그인·사람 확인 등으로 막힘 → 작업 공간을 남겨 두니 사용자에게 알린다.
"""
import argparse
import json
import sys
from pathlib import Path

from common import ego

SCRIPT = """
const task = await taskSpace("makelong 질문 " + Date.now());
const page = task.page("p1");
const GEMINI = __GEMINI__;
const BOX = GEMINI ? 'div[contenteditable="true"][role="textbox"]' : 'div[data-testid="composer-input"]';
const last = () => GEMINI ? page.evaluate(() => ({ text: [...document.querySelectorAll("model-response message-content")].pop()?.innerText || "",
  busy: [...document.querySelectorAll("button")].some((b) => /중지|중단/.test(b.ariaLabel || "") && b.getClientRects().length) })) : page.evaluate(() => { const m = [...document.querySelectorAll('[data-testid="assistant-message"]')].pop(); return {
  text: m ? ([...m.querySelectorAll('.ur-markdown')].pop() || m).innerText : "", busy: !!document.querySelector('[data-testid="composer-stop-button"]') }; });
let text = "";
try {
  await page.goto(GEMINI ? "https://gemini.google.com/app" : "https://www.meta.ai/", { timeout: 45000 });
  await page.waitForSelector(BOX, { state: "visible", timeout: 20000 });
  await page.waitForTimeout(1500);
  await page.fill(BOX, __PROMPT__);
  await page.waitForTimeout(600);
  await page.click(GEMINI ? 'button[aria-label="메시지 보내기"]' : 'button[aria-label="보내기"], button[aria-label="Send"]');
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

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt-file", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--site", choices=["meta", "gemini"], default="meta")
    a = ap.parse_args()
    prompt = Path(a.prompt_file).read_text(encoding="utf-8")
    log = ego(SCRIPT.replace("__GEMINI__", "true" if a.site == "gemini" else "false").replace("__PROMPT__", json.dumps(prompt, ensure_ascii=False)), timeout=330)
    line = next((x for x in log.splitlines() if x.startswith("__OUT__")), None)
    if not line:
        print(f"{a.site} 답을 받지 못했습니다:", log[-600:], file=sys.stderr)
        sys.exit(2)
    text = json.loads(line[7:])
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"{a.site} → {out} ({len(text)}자)")
