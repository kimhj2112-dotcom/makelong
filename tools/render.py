"""video.json → 롱폼 영상 (1920×1080 · 30fps)

  python tools/render.py <slug>                       final.mp4 · captions.srt · thumb.jpg · 챕터
  python tools/render.py <slug> --stills              장면마다 스틸 한 장 (준비 단계 확인용) → videos/<slug>/stills/
  python tools/render.py <slug> --stills --scene 3    3번 장면만
"""
import argparse
import math
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from common import FPS, H, VIDEOS, W, ffmpeg, load_video, media, probe_duration, save_video
from motion import STYLES, build
from narrate import SR, captions, scenes_audio

GAP, LEAD, TAIL, SHOT = 0.35, 0.5, 2.5, 6.0


def timeline(video, audio):
    t, out = 0.0, []
    n = len(audio)
    for i, (sig, words) in enumerate(audio):
        pre = LEAD if i == 0 else GAP / 2
        post = TAIL if i == n - 1 else GAP / 2
        if i + 1 < n and video["scenes"][i + 1].get("section"):
            post += 0.45  # 장이 바뀌기 전 숨 고르기
        dur = len(sig) / SR
        start = round(t * FPS) / FPS
        t += pre + dur + post
        end = round(t * FPS) / FPS
        caps = [(a + pre, b + pre, x) for a, b, x in captions(video["scenes"][i]["narration"].strip(), words, dur)]
        out.append({"start": start, "end": end, "dur": end - start, "pre": pre, "caps": caps})
    return out


def footage(video, i):
    """(영상 클립들, 이미지) — video.json footage.clips · footage.image."""
    f = video["scenes"][i].get("footage") or {}
    root = media(video["slug"])
    clips = [root / c["file"] for c in f.get("clips", []) if (root / c["file"]).is_file()]
    img = VIDEOS / video["slug"] / f["image"] if f.get("image") else None
    return clips, img if img and img.is_file() else None


def background(video, i, dur):
    """ffmpeg 입력과 필터 → [bg]. 클립은 6초마다 컷을 바꿔 지루하지 않게."""
    st = STYLES.get((video.get("variant") or {}).get("motion"), STYLES["neon"])
    clips, img = footage(video, i)
    tone = f"eq={st['eq']},vignette=PI/5"
    if clips:
        n = max(1, round(dur / SHOT))
        step, args, flt, used = dur / n, [], [], {}
        for k in range(n):
            c = clips[k % len(clips)]
            length = probe_duration(c)
            ss = used.get(c, 0.0)
            if ss + step > length:
                ss = 0.0
            used[c] = ss + step
            args += ["-stream_loop", "-1", "-ss", f"{ss:.2f}", "-t", f"{step + 0.1:.2f}", "-i", c]
            z = 1.0 if k % 2 == 0 else 1.16  # 같은 클립이 이어져도 화면 크기가 바뀐다
            w, h = int(W * z) // 2 * 2, int(H * z) // 2 * 2
            flt.append(f"[{k}:v]fps={FPS},scale={w}:{h}:force_original_aspect_ratio=increase:flags=fast_bilinear,crop={W}:{H},setsar=1,trim=duration={step:.3f},setpts=PTS-STARTPTS[s{k}]")
        flt.append("".join(f"[s{k}]" for k in range(n)) + f"concat=n={n}:v=1:a=0,tpad=stop_mode=clone:stop_duration=2,{tone}[bg]")
        return args, flt
    if img:  # 천천히 훑는 사진
        w, h = int(W * 1.12), int(H * 1.12)
        return (["-loop", "1", "-framerate", FPS, "-t", f"{dur + 1:.2f}", "-i", img],
                [f"[0:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={W}:{H}:x='(iw-ow)*t/{dur:.2f}':y='(ih-oh)*t/{dur:.2f}',setsar=1,{tone}[bg]"])
    c = st["bg"]
    return (["-f", "lavfi", "-t", f"{dur + 1:.2f}", "-i",
             f"gradients=s=960x540:r={FPS}:n=3:c0={c[0]}:c1={c[1]}:c2={c[2]}:speed=0.012:seed={i + 1}"],
            [f"[0:v]scale={W}:{H},vignette=PI/6,setsar=1[bg]"])


def scene_args(video, tl, i, work):
    sc, win = video["scenes"][i], tl[i]
    ass = build(sc, win["dur"], video.get("variant") or {}, win["caps"], first=i == 0, last=i == len(tl) - 1, new_section=bool(sc.get("section")))
    (work / f"s{i:03d}.ass").write_text(ass, encoding="utf-8")
    args, flt = background(video, i, win["dur"])
    return args, ";".join([*flt, f"[bg]ass=s{i:03d}.ass,format=yuv420p[v]"])


def render_scene(video, tl, i, work):
    args, flt = scene_args(video, tl, i, work)
    ffmpeg([*args, "-filter_complex", flt, "-map", "[v]", "-frames:v", round(tl[i]["dur"] * FPS), "-r", FPS,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-video_track_timescale", "15360", f"s{i:03d}.mp4"], cwd=work)


def still(video, tl, i, work, out):
    args, flt = scene_args(video, tl, i, work)
    at = min(tl[i]["dur"] - 0.5, max(1.5, tl[i]["dur"] * 0.8))
    ffmpeg([*args, "-filter_complex", flt + f";[v]trim=start={at:.2f},scale=1280:-2[o]", "-map", "[o]", "-frames:v", 1, "-q:v", 4, out], cwd=work)


def mix(video, audio, tl, work):
    from music import synth_bgm, whoosh
    total = int(tl[-1]["end"] * SR)
    narr = np.zeros(total, np.float32)
    for (sig, _), w in zip(audio, tl):
        a = int((w["start"] + w["pre"]) * SR)
        sig = sig / (np.abs(sig).max() or 1) * 0.9
        narr[a:a + len(sig)] += sig[: total - a]
    var = video.get("variant") or {}
    loop = synth_bgm(96, var.get("music", "ambient"), seed=int(var.get("seed", 7)))
    n = len(loop)
    x = SR * 3  # 이음매를 겹쳐서 부드럽게
    ramp = np.linspace(0, 1, x, dtype=np.float32)
    bgm = np.zeros(total + n, np.float32)
    piece = loop.copy()
    piece[:x] *= ramp
    piece[-x:] *= ramp[::-1]
    for a in range(0, total, n - x):
        bgm[a:a + n] += piece
    bgm = bgm[:total]
    bgm *= 0.13 / (np.abs(bgm).max() or 1)
    k = SR // 5  # 말할 때 배경음을 낮춘다
    cs = np.cumsum(np.abs(narr), dtype=np.float64)
    env = np.zeros(total, np.float32)
    env[k:] = (cs[k:] - cs[:-k]) / k
    bgm *= 1 - 0.5 * np.clip(env / 0.06, 0, 1)
    f = min(total, SR * 2)
    bgm[-f:] *= np.linspace(1, 0, f, dtype=np.float32)
    wh = whoosh() * 0.8
    for i, w in enumerate(tl[1:], 1):
        if video["scenes"][i].get("section"):
            a = max(0, int((w["start"] - 0.15) * SR))
            bgm[a:a + len(wh)] += wh[: total - a]
    out = np.clip(narr + bgm, -0.98, 0.98)
    (work / "audio.f32").write_bytes(out.astype("<f4").tobytes())


def stamp(x, srt=False):
    if srt:
        ms = round(x * 1000)
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    return f"{int(x // 60):02d}:{int(x % 60):02d}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--stills", action="store_true")
    ap.add_argument("--scene", type=int)
    ap.add_argument("--job", help="진행 상황을 적을 작업 id")
    a = ap.parse_args()
    video = load_video(a.slug)
    out = VIDEOS / a.slug
    work = media(a.slug) / "work"
    work.mkdir(exist_ok=True)

    def say(note, **kw):
        print(note, flush=True)
        if a.job:
            from job import update
            update(a.job, progress=note, **kw)

    t0 = time.time()
    if not a.stills:
        say("내레이션 만드는 중", status="voice")
    audio = scenes_audio(video, log=lambda m: print(m, flush=True))
    tl = timeline(video, audio)
    n = len(tl)
    if a.stills:
        (out / "stills").mkdir(exist_ok=True)
        todo = [a.scene - 1] if a.scene else range(n)
        with ThreadPoolExecutor(2) as ex:
            list(ex.map(lambda i: still(video, tl, i, work, out / "stills" / f"s{i + 1:03d}.jpg"), todo))
        if not a.scene:
            for old in (out / "stills").glob("s*.jpg"):
                if int(old.stem[1:]) > n:
                    old.unlink()
        video["estimate"] = round(tl[-1]["end"], 1)
        save_video(video)
        print(f"스틸 {len(todo)}장 · 예상 길이 {stamp(tl[-1]['end'])}")
        return
    say(f"장면 0/{n} 렌더", status="rendering")
    done = 0
    with ThreadPoolExecutor(2) as ex:
        for _ in ex.map(lambda i: render_scene(video, tl, i, work), range(n)):
            done += 1
            say(f"장면 {done}/{n} 렌더")
    say("소리 섞고 합치는 중")
    mix(video, audio, tl, work)
    (work / "list.txt").write_text("".join(f"file s{i:03d}.mp4\n" for i in range(n)), encoding="utf-8")
    ffmpeg(["-f", "concat", "-i", "list.txt", "-f", "f32le", "-ar", SR, "-ac", 1, "-i", "audio.f32", "-map", "0:v", "-map", "1:a",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-14:TP=-1.5", "-ar", 48000, "-movflags", "+faststart", "final.mp4"], cwd=work)
    shutil.copyfile(work / "final.mp4", out / "final.mp4")
    k, lines = 0, []
    for w in tl:
        for c0, c1, txt in w["caps"]:
            k += 1
            lines.append(f"{k}\n{stamp(w['start'] + c0, True)} --> {stamp(w['start'] + c1, True)}\n{txt}\n")
    (out / "captions.srt").write_text("\n".join(lines), encoding="utf-8")
    ffmpeg(["-ss", f"{min(3.0, tl[0]['dur'] * 0.7):.2f}", "-i", "final.mp4", "-frames:v", 1, "-q:v", 3, out / "thumb.jpg"], cwd=work)
    video = load_video(a.slug)  # 렌더하는 동안 고친 내용을 덮어쓰지 않게 다시 읽는다
    video["render"] = {"duration": round(tl[-1]["end"], 2), "size": f"{W}x{H}", "timeline": [{"start": w["start"], "end": w["end"]} for w in tl],
                       "chapters": [f"{stamp(0 if i == 0 else w['start'])} {s['section']}" for i, (s, w) in enumerate(zip(video["scenes"], tl)) if s.get("section")],
                       "took": round(time.time() - t0)}
    save_video(video)
    for f in work.iterdir():
        f.unlink()
    say(f"완성 {stamp(tl[-1]['end'])} · 렌더 {math.ceil((time.time() - t0) / 60)}분", status="done")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        if "--job" in sys.argv:
            from job import update
            update(sys.argv[sys.argv.index("--job") + 1], status="failed", note=str(e)[-500:])
        raise
