"""영상에 맞는 노래를 Suno 에서 만들어 구글 드라이브 music 폴더에 저장 (ego 브라우저 · 로그인된 계정).

  python tools/suno.py <slug>      video.json 의 song{title, style, lyrics} 로 한 번만 생성 → 저장. 다시 실행하면 저장만 다시 시도

Suno 다운로드 메뉴로만 받는다. 요금제에 다운로드 횟수가 없으면 곡 링크와 가사를 music 폴더에 남긴다 (결제·우회 금지).
종료 코드: 0 mp3 저장 · 3 링크만 저장 (다운로드 횟수 없음) · 2 생성 실패·사람 확인 필요
"""
import json
import re
import sys

from common import MUSIC, ego, load_video, save_video

SCRIPT = """
const song = __SONG__, dir = __DIR__;
const task = await taskSpace("makelong Suno " + Date.now());
const page = task.page("p1");
const rows = () => page.evaluate(() => [...document.querySelectorAll('[data-testid="clip-row"]')].map((r) => ({
  url: r.querySelector('a[href*="/song/"]')?.href, done: r.dataset.clipStatus === "complete", preview: /preview/i.test(r.innerText) })).filter((r) => r.url));
let urls = song.urls || [], state = "";
try {
  await page.goto("https://suno.com/create", { timeout: 45000 });
  await page.waitForSelector("loc=role:tab[name='Advanced']", { state: "visible", timeout: 20000 });
  await page.waitForTimeout(4000);
  if (!urls.length) {
    const old = (await rows()).map((r) => r.url);
    await page.click("loc=role:tab[name='Advanced']");
    await page.fill('[aria-label="Lyrics editor"]', song.lyrics);
    await page.fill('textarea[aria-label="Styles"]', song.style);
    await page.fill('input[placeholder="Song Title (Optional)"] >> nth=0', song.title);
    await page.waitForTimeout(800);
    await page.click('[aria-label="Create song"]');
    let fresh = [];
    for (let i = 0; i < 60; i++) {
      await page.waitForTimeout(5000);
      fresh = (await rows()).filter((r) => !old.includes(r.url));
      if (fresh.length) console.log("__URLS__" + JSON.stringify(fresh.filter((r) => !r.preview).map((r) => r.url)));
      if (fresh.length && fresh.every((r) => r.done)) break;
    }
    urls = fresh.filter((r) => !r.preview).map((r) => r.url);
  }
  for (const [i, url] of urls.entries()) {
    const id = url.split("/song/")[1].slice(0, 36);
    const wait = page.waitForEvent("download", { timeout: 40000 });
    wait.catch(() => {});
    await page.click(`[data-testid="clip-row"]:has(a[href*="${id}"]) button[aria-label="More options"]`);
    await page.waitForSelector("loc=role:menuitem[name='Download']", { state: "visible", timeout: 8000 });
    await page.click("loc=role:menuitem[name='Download']");
    await page.waitForTimeout(2500);
    if (await page.evaluate(() => /out of downloads/i.test(document.body.innerText))) { state = "no_downloads"; break; }
    const d = await wait;
    const file = `${dir}/${song.file}${urls.length > 1 ? " " + (i + 1) : ""}.${(d.suggestedFilename().match(/\\.(\\w+)$/) || [, "mp3"])[1]}`;
    await d.saveAs(file);
    console.log("__FILE__" + JSON.stringify(file));
  }
} catch (e) { console.log("__ERR__" + String(e).slice(0, 400)); state = "error"; }
console.log("__STATE__" + (state || "ok"));
if (state === "error") await task.handOff(); else await task.finish({ keep: [] });
"""


def main():
    video = load_video(sys.argv[1])
    song = video.get("song") or {}
    if not all(song.get(k) for k in ("title", "style", "lyrics")):
        sys.exit("video.json 에 song{title, style, lyrics} 가 필요합니다")
    MUSIC.mkdir(exist_ok=True)
    name = f"{video['date']} {re.sub(r'[^\w가-힣 -]', '', song['title']).strip()}"
    log = ego(SCRIPT.replace("__SONG__", json.dumps({**song, "file": name}, ensure_ascii=False))
              .replace("__DIR__", json.dumps(MUSIC.as_posix(), ensure_ascii=False)), timeout=600)
    files, state, err = [], "error", ""
    for line in log.splitlines():
        if line.startswith("__URLS__"):
            song["urls"] = json.loads(line[8:])
        elif line.startswith("__FILE__"):
            files.append(json.loads(line[8:]))
        elif line.startswith("__STATE__"):
            state = line[9:].strip()
        elif line.startswith("__ERR__"):
            err = line[7:]
    video = load_video(video["slug"])
    video["song"] = {**song, "files": files or song.get("files", [])}
    save_video(video)
    if song.get("urls"):
        links = "\n".join(f"- {u}" for u in song["urls"])
        (MUSIC / f"{name}.md").write_text(f"# {song['title']}\n\n영상: {video['title']}\n\n{links}\n\n스타일: {song['style']}\n\n{song['lyrics']}\n", encoding="utf-8")
    if state == "ok" and files:
        return print("저장:", *files, sep="\n  ")
    if state == "no_downloads":
        print(f"곡은 만들었지만 Suno 요금제에 다운로드 횟수가 없습니다 → 링크와 가사를 저장: {MUSIC / (name + '.md')}")
        sys.exit(3)
    print("Suno 에서 막혔습니다:", err or log[-400:], file=sys.stderr)
    sys.exit(2)


if __name__ == "__main__":
    main()
