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
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from common import FPS, H, VIDEOS, W, ffmpeg, load_video, media, probe_duration, save_video
from motion import build, style_of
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
    st = style_of(video.get("variant") or {})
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


# ───────────── 강사 (인물 사진으로 만든 설명하는 사람) ─────────────
# stage = 오른쪽에 서서 왼쪽 그래픽(prompt·board)을 설명 · full = 가운데 크게 · pip = 오른쪽 아래 둥근 작은 화면 (어떤 그래픽과도)
BOX = {"stage": (720, 960), "full": (900, 990), "pip": (300, 300)}


def cast(video, i):
    """(mode, [(포즈, 파일)], 투명 배경 포즈들) 또는 None."""
    p = video["scenes"][i].get("presenter")
    c = video.get("presenter") or {}
    if not p or not c.get("poses"):
        return None
    mode = p.get("mode") if p.get("mode") in BOX else "stage"
    have = c["poses"]
    pose = p.get("pose") or ("face" if mode == "pip" and "face" in have else next((x for x in ("explain", "front", "face") if x in have), next(iter(have))))
    files = [(x, VIDEOS / video["slug"] / have[x]) for x in ([pose] if isinstance(pose, str) else pose) if x in have]
    files = [(x, f) for x, f in files if f.is_file()]
    if mode == "pip" and any(f.suffix != ".webm" for _, f in files):  # 둥근 작은 화면은 사진 포즈만
        files = [(x, f) for x, f in files if f.suffix != ".webm"]
    elif mode == "pip" and files:  # 움직이는 포즈만 골랐으면 정지 포즈로 바꾼다
        still_pose = next((x for x in ("face", "front", "explain") if x in have and not have[x].endswith(".webm")), None)
        files = [(still_pose, VIDEOS / video["slug"] / have[still_pose])] if still_pose else []
    return (mode, files, set(c.get("keyed") or [])) if files else None


def pip_image(fp, keyed, accent, out):
    """둥근 작은 화면 — 머리와 어깨가 보이게 자른다."""
    from PIL import Image, ImageDraw
    im = Image.open(fp).convert("RGBA")
    w, h = im.size
    side = min(w, int(h * 0.62)) if keyed else min(w, h)
    top = 0 if keyed else int((h - side) * 0.25)
    im = im.crop(((w - side) // 2, top, (w - side) // 2 + side, top + side)).resize((272, 272))
    a = accent.lstrip("#")
    ring = tuple(int(a[k:k + 2], 16) for k in (0, 2, 4)) + (255,)
    can = Image.new("RGBA", (300, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(can)
    d.ellipse((0, 0, 299, 299), fill=ring)
    d.ellipse((12, 12, 287, 287), fill=(18, 18, 28, 255))
    mask = Image.new("L", (272, 272), 0)
    ImageDraw.Draw(mask).ellipse((2, 2, 269, 269), fill=255)
    if keyed:
        mask = Image.fromarray(np.minimum(np.asarray(mask), np.asarray(im.getchannel("A"))))
    can.paste(im, (14, 14), mask)
    can.save(out)
    return out


def presenter(video, tl, i, n0, work):
    """ffmpeg 입력 · 준비 필터 · 겹치기(base→out) 함수 · 그래픽 위에 얹는지. 강사가 없으면 None."""
    info = cast(video, i)
    if not info:
        return None
    mode, files, keyed = info
    win = tl[i]
    dur, caps = win["dur"], win["caps"]
    if mode == "pip":
        accent = (video.get("variant") or {}).get("accent", "#ff3d6e")
        files = [(x, pip_image(f, x in keyed, accent, work / f"pip_{i:03d}_{x}.png")) for x, f in files]
    # 문장(자막 한 줄)마다 포즈를 바꿔 말하는 느낌을 준다
    cuts = [0.0] + ([c[0] for c in caps[1:]] if len(files) > 1 else []) + [dur + 1]
    segs = [(a, b, k % len(files)) for k, (a, b) in enumerate(zip(cuts, cuts[1:])) if b > a]
    uses = {}
    for _, _, j in segs:
        uses[j] = uses.get(j, 0) + 1
    args, prep, n = [], [], n0
    bw, bh = BOX[mode]
    for j, (x, f) in enumerate(files):
        if j not in uses:
            continue
        moving = Path(f).suffix == ".webm"  # 움직이는 강사 (배경 뺀 왕복 반복 영상)
        args += (["-c:v", "libvpx-vp9", "-stream_loop", "-1", "-t", f"{dur + 1:.2f}", "-i", f] if moving else ["-loop", "1", "-framerate", FPS, "-t", f"{dur + 1:.2f}", "-i", f])
        card = mode != "pip" and x not in keyed
        w, h = (int(bw * 0.82), int(bh * 0.78)) if card else (bw, bh)
        lab = [f"p{j}_{k}" for k in range(uses[j])]
        prep.append(f"[{n}:v]" + (f"fps={FPS}," if moving else "") + f"scale=w={w}:h={h}:force_original_aspect_ratio=decrease,format=rgba"
                    + (f",split={uses[j]}" if uses[j] > 1 else "") + "".join(f"[{x}]" for x in lab))
        uses[j] = lab
        n += 1
    prev = cast(video, i - 1) if i else None
    enter = not prev or prev[0] != mode
    # 정지 사진은 움직이지 않는다 — overlay 는 정수 픽셀로만 놓여서, 작은 끄덕임·숨쉬기가 1px씩 튀며 떨려 보였다.
    # 말하는 느낌은 자막 줄마다 바뀌는 포즈가 낸다. 들어올 때 밀려오는 움직임(slide)만 남긴다.
    bob = "0"
    slide = "+520*pow(max(0,1-t/0.45),2)" if enter else ""
    pos = {"stage": (f"W-w-50{slide}", f"H-h+24+{bob}"), "full": ("(W-w)/2", f"H-h+24+{bob}" + ("+380*pow(max(0,1-t/0.45),2)" if enter else "")),
           "pip": (f"W-w-46{slide}", f"585+({bob})/2")}[mode]
    pos_card = (f"W-w-70{slide}", f"(H-h)/2-50+{bob}")

    def chain(base, out):
        cur, parts = base, []
        for k, (a, b, j) in enumerate(segs):
            x, y = pos_card if mode != "pip" and files[j][0] not in keyed else pos
            nxt = out if k == len(segs) - 1 else f"[pv{k}]"
            parts.append(f"{cur}[{uses[j].pop(0)}]overlay=x='{x}':y='{y}':enable='between(t,{a:.2f},{b:.2f})'{nxt}")
            cur = nxt
        return ";".join(parts)

    return args, prep, chain, mode == "pip"


def scene_args(video, tl, i, work):
    sc, win = video["scenes"][i], tl[i]
    ass = build(sc, win["dur"], video.get("variant") or {}, win["caps"], first=i == 0, last=i == len(tl) - 1, new_section=bool(sc.get("section")))
    (work / f"s{i:03d}.ass").write_text(ass, encoding="utf-8")
    args, flt = background(video, i, win["dur"])
    p = presenter(video, tl, i, sum(1 for x in args if x == "-i"), work)
    if not p:
        return args, ";".join([*flt, f"[bg]ass=s{i:03d}.ass,format=yuv420p[v]"])
    pargs, prep, chain, over = p
    if over:  # 작은 화면은 그래픽 위에
        tail = [f"[bg]ass=s{i:03d}.ass[g]", chain("[g]", "[gp]"), "[gp]format=yuv420p[v]"]
    else:  # 서 있는 강사는 그래픽·자막 아래에
        tail = [chain("[bg]", "[bp]"), f"[bp]ass=s{i:03d}.ass,format=yuv420p[v]"]
    return args + pargs, ";".join([*flt, *prep, *tail])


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
        n = len(video["scenes"])
        say("내레이션 만드는 중", status="voice", explain=f"장면 {n}개의 대본을 한 장면씩 목소리로 바꿉니다. 낱말마다 말하는 시각을 함께 받아 두었다가 자막을 말소리에 맞춰 띄우는 데 씁니다. 이미 만든 장면의 목소리는 다시 만들지 않습니다.")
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
    say(f"장면 0/{n} 렌더", status="rendering", explain=f"장면 {n}개를 두 개씩 동시에 1920×1080 영상으로 그립니다. 실사 영상이나 움직이는 배경을 깔고, 모션그래픽과 자막을 그 위에 얹습니다. 예상 길이는 {stamp(tl[-1]['end'])}입니다.")
    done = 0
    with ThreadPoolExecutor(2) as ex:
        for _ in ex.map(lambda i: render_scene(video, tl, i, work), range(n)):
            done += 1
            say(f"장면 {done}/{n} 렌더")
    say("소리 섞고 합치는 중", explain="내레이션이 나올 때 배경음악을 자동으로 낮추고, 챕터가 바뀌는 곳에 효과음을 넣습니다. 장면을 차례로 이어 붙인 뒤 소리 크기를 유튜브 기준(-14 LUFS)에 맞추고 자막 파일과 썸네일도 만듭니다.")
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
