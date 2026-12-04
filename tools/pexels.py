"""Pexels 에서 장면에 맞는 영상 모으기 → %LOCALAPPDATA%/makelong/media/<slug>/clips

  python tools/pexels.py <slug>                 footage.query 가 있고 클립이 없는 장면 모두
  python tools/pexels.py <slug> --scene 4       4번 장면만 다음 후보로 바꾸기
  python tools/pexels.py <slug> --scene 4 --query "lonely office night"

https://www.pexels.com/ko-kr/videos/ 를 ego 브라우저로 열어 검색하고, 사이트의 다운로드 버튼으로 받는다.
종료 코드 2 = 사람 확인(캡차) 등으로 막힘 → 작업 공간을 사용자에게 넘긴다.
"""
import argparse
import json
import sys
from urllib.parse import quote

from common import ego, ffmpeg, load_video, media, probe_duration, save_video

SCRIPT = """
const jobs = __JOBS__;
const task = __SPACE__ ? await takeOver(__SPACE__) : await taskSpace("makelong Pexels " + Date.now());
const page = (await task.pages())[0] ?? (await task.newPage());
let blocked = false;
async function takeOver(id) { const e = (await listTaskSpaces()).find((s) => s.id === id); return e?.ownership === "agentDelegatedToUser" ? takeOverTaskSpace(id) : taskSpace(id); }
const seen = new Set(__SEEN__);
for (const job of jobs) {
  try {
    await page.goto(job.url, { timeout: 45000 });
    await page.waitForSelector('article a[href*="/download/video/"] >> nth=0', { state: "attached", timeout: 15000 });
  } catch (e) {
    const t = await page.title().catch(() => "");
    console.log("__ERR__" + JSON.stringify({ scene: job.scene, error: t + " " + String(e).slice(0, 160) }));
    if (/just a moment|잠시만|verify|robot|확인/i.test(t)) { blocked = true; break; }
    continue;
  }
  for (let k = 0; k < job.count; k++) {
    const href = await page.evaluate((seen) => [...document.querySelectorAll('article a[href*="/download/video/"]')].map(a => a.href)
      .find(h => !seen.includes(h.match(/video\\/(\\d+)/)?.[1])) || null, [...seen]);
    if (!href) { console.log("__ERR__" + JSON.stringify({ scene: job.scene, error: "새 후보 없음" })); break; }
    const id = href.match(/video\\/(\\d+)/)[1];
    seen.add(id);
    try {
      const wait = page.waitForEvent("download", { timeout: 30000 });
      wait.catch(() => {});
      await page.evaluate((id) => [...document.querySelectorAll('article a[href*="/download/video/"]')].find(a => a.href.includes("/" + id + "/")).click(), id);
      const d = await wait;
      const file = job.dir + "/raw_" + id + ".mp4";
      await d.saveAs(file);
      console.log("__OK__" + JSON.stringify({ scene: job.scene, id, file }));
    } catch (e) { console.log("__ERR__" + JSON.stringify({ scene: job.scene, error: String(e).slice(0, 200) })); }
  }
}
if (blocked) await task.handOff(); else if (__LAST__) await task.finish({ keep: [] });
console.log("__SPACE_ID__" + task.spaceId);
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--scene", type=int)
    ap.add_argument("--query")
    ap.add_argument("--space", type=int, default=0, help="사용자가 권한 창을 처리한 뒤, 멈췄던 ego 작업 공간 번호에서 이어서")
    a = ap.parse_args()
    video = load_video(a.slug)
    folder = media(a.slug) / "clips"
    folder.mkdir(exist_ok=True)
    seen, jobs = [], []
    for i, sc in enumerate(video["scenes"]):
        f = sc.get("footage") or {}
        seen += [c["id"] for c in f.get("clips", [])] + f.get("rejected", [])
        if a.scene:
            if i != a.scene - 1:
                continue
            f = sc.setdefault("footage", f)
            f["query"] = a.query or f.get("query")
            f.setdefault("rejected", []).extend(c["id"] for c in f.get("clips", []))
            f["clips"] = []
        if not f.get("query") or any((media(a.slug) / c["file"]).is_file() for c in f.get("clips", [])):
            continue
        f["clips"] = []
        jobs.append({"scene": i, "count": min(2, max(1, int(f.get("count", 1)))), "dir": folder.as_posix(),
                     "url": f"https://www.pexels.com/ko-kr/search/videos/{quote(f['query'])}/?orientation=landscape"})
    if not jobs:
        return print("받을 영상이 없습니다")
    ok, errors, space = 0, [], a.space
    for k in range(0, len(jobs), 5):  # 다섯 장면씩 (한 번에 오래 걸리지 않게)
        try:
            log = ego(SCRIPT.replace("__JOBS__", json.dumps(jobs[k:k + 5], ensure_ascii=False)).replace("__SEEN__", json.dumps(seen))
                      .replace("__SPACE__", str(space)).replace("__LAST__", "true" if k + 5 >= len(jobs) else "false"), timeout=900)
        except RuntimeError as e:
            if "permission prompt" not in str(e) and "user now controls" not in str(e):
                raise
            from job import notify
            notify("Pexels 영상 수집이 멈췄어요", "ego 브라우저에 뜬 권한 창을 확인해 주세요")
            print("ego 브라우저에 권한 확인 창이 떴습니다. 사용자가 직접 처리해야 합니다 (우회·재시도 금지).", file=sys.stderr)
            sys.exit(2)
        for line in log.splitlines():
            if line.startswith("__SPACE_ID__"):
                space = int(line[12:])
            if line.startswith("__ERR__"):
                errors.append(json.loads(line[7:]))
            if not line.startswith("__OK__"):
                continue
            r = json.loads(line[6:])
            raw, dst = folder / f"raw_{r['id']}.mp4", folder / f"{r['id']}.mp4"
            ffmpeg(["-t", 20, "-i", raw, "-an", "-vf", "fps=30,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", 22, dst])  # 4K 원본은 1080p 20초로 줄인다
            raw.unlink()
            video["scenes"][r["scene"]]["footage"]["clips"].append(
                {"id": r["id"], "file": f"clips/{r['id']}.mp4", "source": f"https://www.pexels.com/ko-kr/video/{r['id']}/", "sec": round(probe_duration(dst), 1)})
            seen.append(r["id"])
            ok += 1
        save_video(video)
        print(f"받은 영상 {ok}개", flush=True)
        if any("robot" in e["error"] or "잠시만" in e["error"] or "moment" in e["error"] for e in errors):
            break
    for e in errors:
        print(f" - {e['scene'] + 1}번 장면: {e['error']}", file=sys.stderr)
    if not ok:
        sys.exit(2)


if __name__ == "__main__":
    main()
