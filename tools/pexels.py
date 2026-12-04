"""Pexels 공식 API(무료)로 장면에 맞는 영상 모으기 → %LOCALAPPDATA%/makelong/media/<slug>/clips

  python tools/pexels.py <slug>                 footage.query 가 있고 클립이 없는 장면 모두
  python tools/pexels.py <slug> --scene 4       4번 장면만 다음 후보로 바꾸기
  python tools/pexels.py <slug> --scene 4 --query "night train"
  python tools/pexels.py --check                키가 되는지 확인

키는 https://www.pexels.com/api/ 에서 무료로 받아 환경변수 PEXELS_API_KEY 에 둔다 (코드·파일에 적지 않는다).
종료 코드 2 = 키가 없거나 거절됨, 또는 사용 한도 초과.
"""
import argparse
import json
import shutil
import sys
import urllib.error
import urllib.parse
import urllib.request

from common import env_key, ffmpeg, load_video, media, probe_duration, save_video

API = "https://api.pexels.com/videos/search?"
UA = {"User-Agent": "Mozilla/5.0"}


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


def fetch(video, folder):
    """내려받아 1080p 20초로 줄인다."""
    f = best_file(video)
    if not f:
        return None
    raw, dst = folder / f"raw_{video['id']}.mp4", folder / f"{video['id']}.mp4"
    try:
        with urllib.request.urlopen(urllib.request.Request(f["link"], headers=UA), timeout=120) as r, open(raw, "wb") as out:
            shutil.copyfileobj(r, out)
        ffmpeg(["-t", 20, "-i", raw, "-an", "-vf", "fps=30,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", 22, dst])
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
    got = missing = 0
    for n, s in enumerate(scenes, 1):
        f = s.get("footage") or {}
        if (a.scene and n != a.scene) or not f.get("query") or any((root / c["file"]).is_file() for c in f.get("clips", [])):
            continue
        f["clips"] = []
        want = min(2, max(1, int(f.get("count", 1))))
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
    print(f"받은 영상 {got}개" + (f" · 못 찾은 장면 {missing}개" if missing else ""))


if __name__ == "__main__":
    try:
        main()
    except PexelsError as e:
        from job import notify
        notify("Pexels 영상을 받지 못했어요", str(e))
        print(e, file=sys.stderr)
        sys.exit(2)
