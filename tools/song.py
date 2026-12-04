"""영상에 맞는 노래를 제미나이 「음악 만들기」로 만들어 구글 드라이브 music 폴더에 mp3 로 저장 (ego 브라우저 · 로그인된 계정).

  python tools/song.py <slug>          video.json 의 song{title, style, lyrics} 로 생성 → 저장. 이미 만든 곡이 있으면 다시 만들지 않고 저장만
  python tools/song.py <slug> --new    마음에 안 들 때 새로 만들기

종료 코드 2 = 한도 초과·사람 확인 등으로 막힘. Suno 로 만들려면 tools/suno.py (다운로드는 유료).
"""
import json
import re
import shutil
import sys
import time
from pathlib import Path

from common import MUSIC, ego, load_video, probe_duration, save_video

DOWNLOADS = Path.home() / "Downloads"
SCRIPT = """
const song = __SONG__, dir = __DIR__;
const task = await taskSpace("makelong 노래 " + Date.now());
const page = task.page("p1");
const DL = 'button[aria-label="트랙 다운로드"], button[aria-label="Download track"]';
let ok = false;
try {
  await page.cdp("Emulation.setDeviceMetricsOverride", { width: 1400, height: 1500, deviceScaleFactor: 1, mobile: false });
  await page.goto(song.gemini || "https://gemini.google.com/app", { timeout: 45000 });
  if (!song.gemini) {
    await page.waitForSelector('button[aria-label="업로드 및 도구"]', { state: "visible", timeout: 25000 });
    await page.waitForTimeout(1500);
    await page.click('button[aria-label="업로드 및 도구"]');
    await page.waitForSelector('[role=menuitemcheckbox]:has-text("음악 만들기")', { state: "visible", timeout: 8000 });
    await page.click('[role=menuitemcheckbox]:has-text("음악 만들기")');
    await page.waitForTimeout(1500);
    await page.fill('div[contenteditable="true"][role="textbox"]', `아래 가사로 한국어 노래를 만들어 줘. 제목: ${song.title}\n스타일: ${song.style}\n\n${song.lyrics}`);
    await page.waitForTimeout(800);
    await page.click('button[aria-label="메시지 보내기"]');
    for (let i = 0; i < 60; i++) {
      await page.waitForTimeout(5000);
      const r = await page.evaluate((s) => ({ url: location.href, has: !!document.querySelector(s), text: [...document.querySelectorAll("model-response")].pop()?.innerText || "",
        busy: [...document.querySelectorAll("button")].some((b) => /중지|중단/.test(b.ariaLabel || "") && b.getClientRects().length) }), DL);
      if (r.has) { console.log("__URL__" + r.url); break; }
      if (!r.busy && i > 3) throw new Error("곡이 만들어지지 않음: " + r.text.slice(0, 250));
    }
  }
  await page.waitForSelector(DL, { state: "attached", timeout: 30000 });
  await page.waitForTimeout(1500);
  await page.evaluate((s) => [...document.querySelectorAll(s)].pop().scrollIntoView({ block: "center" }), DL);
  await page.waitForTimeout(800);
  await page.click(DL);
  await page.waitForSelector('.cdk-overlay-container button:has-text("MP3")', { state: "visible", timeout: 8000 });
  await page.click('.cdk-overlay-container button:has-text("MP3")');
  // 다운로드 이벤트가 오지 않고 브라우저의 다운로드 폴더에 바로 저장된다 → 파일이 생길 때까지 기다린다
  const fs = await import("node:fs/promises");
  const before = new Set(song.before);
  for (let i = 0; i < 60 && !ok; i++) {
    await page.waitForTimeout(1000);
    const now = (await fs.readdir(dir)).filter((f) => f.endsWith(".mp3") && !before.has(f));
    if (now.length) { ok = true; console.log("__FILE__" + JSON.stringify(now[0])); }
  }
  if (!ok) throw new Error("다운로드 폴더에 mp3 가 생기지 않음");
} catch (e) { console.log("__ERR__" + String(e).slice(0, 400)); }
await task.finish({ keep: [] });
"""


def main():
    video = load_video(sys.argv[1])
    song = video.get("song") or {}
    if not all(song.get(k) for k in ("title", "style", "lyrics")):
        sys.exit("video.json 에 song{title, style, lyrics} 가 필요합니다")
    if "--new" in sys.argv:
        song.pop("gemini", None)
    MUSIC.mkdir(exist_ok=True)
    name = f"{video['date']} {re.sub(r'[^\w가-힣 -]', '', song['title']).strip()}"
    out, n = MUSIC / f"{name}.mp3", 1
    while out.exists():  # 먼저 만든 곡을 덮어쓰지 않는다
        n += 1
        out = MUSIC / f"{name} {n}.mp3"
    before = [p.name for p in DOWNLOADS.glob("*.mp3")]
    log = ego(SCRIPT.replace("__SONG__", json.dumps({**song, "before": before}, ensure_ascii=False))
              .replace("__DIR__", json.dumps(DOWNLOADS.as_posix(), ensure_ascii=False)), timeout=600)
    got = None
    for line in log.splitlines():
        if line.startswith("__URL__"):
            song["gemini"] = line[7:].strip()
        elif line.startswith("__FILE__"):
            got = DOWNLOADS / json.loads(line[8:])
    if got and got.is_file():
        time.sleep(1)
        shutil.move(got, out)
    done = out.is_file() and probe_duration(out) > 5
    if done:
        song["files"] = [*song.get("files", []), out.name]
    video = load_video(video["slug"])
    video["song"] = song
    save_video(video)
    if not done:
        print("제미나이 노래를 저장하지 못했습니다:", log[-500:], file=sys.stderr)
        sys.exit(2)
    print(f"저장: {out} ({probe_duration(out):.0f}초)")


if __name__ == "__main__":
    main()
