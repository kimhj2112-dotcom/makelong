"""Pexels 에서 장면에 맞는 영상 모으기 → %LOCALAPPDATA%/makelong/media/<slug>/clips

  python tools/pexels.py <slug>                 footage.query 가 있고 클립이 없는 장면 모두
  python tools/pexels.py <slug> --scene 4       4번 장면만 다음 후보로 바꾸기
  python tools/pexels.py <slug> --scene 4 --query "night train"
  python tools/pexels.py --check                키가 되는지 확인

환경변수 PEXELS_API_KEY 가 있으면 공식 API, 없으면 ego 브라우저로 사이트의 다운로드 버튼을 눌러 받는다.
브라우저에 권한 창·사람 확인이 뜨면 우회하지 않고 종료 코드 2. 사용자가 처리한 뒤 --space <번호> 로 이어서.
"""
import argparse
import json
import shutil
import sys
import urllib.error
import urllib.parse
import urllib.request

from common import ego, env_key, ffmpeg, load_video, media, probe_duration, save_video

API = "https://api.pexels.com/videos/search?"
UA = {"User-Agent": "Mozilla/5.0"}


SCRIPT = """
const jobs = __JOBS__;
const task = __SPACE__ ? await takeOver(__SPACE__) : await taskSpace("makelong Pexels " + Date.now());
const page = (await task.pages())[0] ?? (await task.newPage());
let blocked = false;
async function takeOver(id) { const e = (await listTaskSpaces()).find((s) => s.id === id); return e?.ownership === "agentDelegatedToUser" ? takeOverTaskSpace(id) : taskSpace(id); }
const seen = new Set(__SEEN__);
for (const job of jobs) {
  try {
    // 목록만 뜨면 되므로 광고·추적 스크립트까지 다 불릴 때를 기다리지 않는다
    await page.goto(job.url, { timeout: 20000 }).catch((e) => { if (!/navigation committed/.test(String(e))) throw e; });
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


class PexelsError(RuntimeError):
    pass


def search(query):
    key = env_key("PEXELS_API_KEY")
    if not key:
        raise PexelsError("PEXELS_API_KEY 가 없습니다 (https://www.pexels.com/api/ 에서 무료 발급)")
    url = API + urllib.parse.urlencode({"query": query, "orientation": "landscape", "per_page": 20})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={**UA, "Authorization": key}), timeout=40) as r:
            return json.load(r)["videos"]
    except urllib.error.HTTPError as e:
        raise PexelsError({401: "PEXELS_API_KEY 가 맞지 않습니다", 403: "PEXELS_API_KEY 가 거절됐습니다",
                           429: "Pexels 무료 사용 한도를 넘었습니다"}.get(e.code, f"Pexels 오류 {e.code}")) from None


def best_file(video):
    """1080p 이상 중 가장 작은 파일 (없으면 가장 큰 것)."""
    files = [f for f in video["video_files"] if f.get("width") and f.get("file_type") == "video/mp4"]
    big = [f for f in files if f["width"] >= 1920]
    return min(big, key=lambda f: f["width"]) if big else max(files, key=lambda f: f["width"], default=None)


def shrink(raw, dst):
    """4K 원본은 1080p 20초로 줄인다."""
    ffmpeg(["-t", 20, "-i", raw, "-an", "-vf", "fps=30,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", 22, dst])


def from_browser(video, todo, seen, folder, space):
    """ego 브라우저(로그인된 Pexels)로 받기. 다섯 장면씩."""
    got = 0
    jobs = [{"scene": n - 1, "count": want, "dir": folder.as_posix(),
             "url": f"https://www.pexels.com/ko-kr/search/videos/{urllib.parse.quote(q)}/?orientation=landscape"} for n, q, want in todo]
    for k in range(0, len(jobs), 5):
        script = (SCRIPT.replace("__JOBS__", json.dumps(jobs[k:k + 5], ensure_ascii=False)).replace("__SEEN__", json.dumps(sorted(seen)))
                  .replace("__SPACE__", str(space)).replace("__LAST__", "true" if k + 5 >= len(jobs) else "false"))
        stop = ""
        try:
            log = ego(script, timeout=900)
        except RuntimeError as e:
            log = str(e)
            if "permission prompt" not in log and "user now controls" not in log:
                raise
            stop = "ego 브라우저에 권한 창이 떴습니다. 허용한 뒤 다시 실행해 주세요"
        for line in log.splitlines():
            if line.startswith("__SPACE_ID__"):
                space = int(line[12:])
            elif line.startswith("__ERR__"):
                e = json.loads(line[7:])
                print(f" - {e['scene'] + 1}번 장면: {e['error']}", file=sys.stderr)
            elif line.startswith("__OK__"):
                d = json.loads(line[6:])
                raw, dst = folder / f"raw_{d['id']}.mp4", folder / f"{d['id']}.mp4"
                shrink(raw, dst)
                raw.unlink()
                seen.add(d["id"])
                video["scenes"][d["scene"]]["footage"]["clips"].append(
                    {"id": d["id"], "file": f"clips/{dst.name}", "source": f"https://www.pexels.com/ko-kr/video/{d['id']}/", "sec": round(probe_duration(dst), 1)})
                got += 1
        save_video(video)
        print(f"받은 영상 {got}개", flush=True)
        if stop:
            raise PexelsError(stop)
    return got


def fetch(video, folder):
    """내려받아 줄인다."""
    f = best_file(video)
    if not f:
        return None
    raw, dst = folder / f"raw_{video['id']}.mp4", folder / f"{video['id']}.mp4"
    try:
        with urllib.request.urlopen(urllib.request.Request(f["link"], headers=UA), timeout=120) as r, open(raw, "wb") as out:
            shutil.copyfileobj(r, out)
        shrink(raw, dst)
    finally:
        raw.unlink(missing_ok=True)
    return {"id": str(video["id"]), "file": f"clips/{dst.name}", "source": video["url"], "by": (video.get("user") or {}).get("name", ""),
            "sec": round(probe_duration(dst), 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug", nargs="?")
    ap.add_argument("--scene", type=int)
    ap.add_argument("--query")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--space", type=int, default=0, help="권한 창 때문에 멈췄던 ego 작업 공간 번호")
    a = ap.parse_args()
    if a.check:
        return print(f"Pexels 키 정상 · 시험 검색 {len(search('office'))}개")
    if not a.slug:
        ap.error("slug 가 필요합니다")
    video = load_video(a.slug)
    root = media(a.slug)
    (root / "clips").mkdir(exist_ok=True)
    scenes = video["scenes"]
    if a.scene:
        f = scenes[a.scene - 1].setdefault("footage", {})
        f["query"] = a.query or f.get("query")
        f.setdefault("rejected", []).extend(c["id"] for c in f.get("clips", []))
        f["clips"] = []
    seen = {i for s in scenes for f in [s.get("footage") or {}] for i in [*(c["id"] for c in f.get("clips", [])), *f.get("rejected", [])]}
    got, missing, todo, api = 0, 0, [], bool(env_key("PEXELS_API_KEY"))
    for n, s in enumerate(scenes, 1):
        f = s.get("footage") or {}
        if (a.scene and n != a.scene) or not f.get("query") or any((root / c["file"]).is_file() for c in f.get("clips", [])):
            continue
        f["clips"] = []
        want = min(2, max(1, int(f.get("count", 1))))
        if not api:
            todo.append((n, f["query"], want))
            continue
        for v in search(f["query"]):
            if len(f["clips"]) >= want:
                break
            if str(v["id"]) in seen or v.get("duration", 0) < 4:
                continue
            seen.add(str(v["id"]))
            try:
                clip = fetch(v, root / "clips")
            except (OSError, RuntimeError) as e:
                print(f" - {n}번 장면: {v['id']} 건너뜀 ({str(e)[:120]})", file=sys.stderr)
                continue
            if clip:
                f["clips"].append(clip)
                got += 1
        if not f["clips"]:
            missing += 1
            print(f" - {n}번 장면: '{f['query']}' 영상을 찾지 못했습니다", file=sys.stderr)
        save_video(video)
        print(f"{n}번 장면: {f['query']} · {len(f['clips'])}개", flush=True)
    if todo:
        got = from_browser(video, todo, seen, root / "clips", a.space)
        missing = sum(not scenes[n - 1]["footage"]["clips"] for n, _, _ in todo)
        if not got:
            sys.exit(2)
    print(f"받은 영상 {got}개" + (f" · 못 찾은 장면 {missing}개" if missing else ""))


if __name__ == "__main__":
    try:
        main()
    except PexelsError as e:
        from job import notify
        notify("Pexels 영상을 받지 못했어요", str(e))
        print(e, file=sys.stderr)
        sys.exit(2)
