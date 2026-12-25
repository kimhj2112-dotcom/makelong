"""인물 사진(정면 · 얼굴 · 뒷모습) → 영상에서 설명하는 '강사' 포즈 (투명 배경 PNG).

  python tools/presenter.py <slug> --front 정면.jpg --face 얼굴.jpg [--back 뒷모습.jpg] [--name 김강사] [--ai] [--poses explain,point,...]
      → videos/<slug>/presenter/<포즈>.png  +  video.json 의 "presenter" 칸
  python tools/presenter.py <slug> --ai --poses think,ok        포즈만 더 만들기 (사진은 처음 넣은 것을 다시 쓴다)

--ai  : 제미나이 이미지 모델이 세 사진을 보고 '같은 사람'을 초록 배경 위 강의 포즈로 다시 그린다 → 초록을 빼서 투명하게.
        장당 약 0.04달러 — 대시보드 「제미나이 결제 승인」에서 승인해야 만든다(없으면 종료 코드 3, gemini_gate.py).
        실패한 포즈는 건너뛰고, 전부 실패하면 종료 코드 2.
없으면: 올린 사진을 그대로 쓴다. rembg 가 깔려 있으면 배경을 지우고, 없으면 둥근 사진 카드로 만든다.
포즈 이름: front · face · back (원본 사진) + 아래 POSES (AI).
"""
import argparse
import base64
import io
import json
import shutil
import sys
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

import gemini_gate as gate
from common import SLUG_RE, VIDEOS, load_video, save_video

APPROVED_KEY = ""  # main 이 포즈 묶음을 한 번에 승인받아 넣는다

API = "https://generativelanguage.googleapis.com/v1beta/models/"
MODELS = ["gemini-3.1-flash-image", "gemini-2.5-flash-image", "gemini-3-pro-image"]
POSES = {  # AI 로 만드는 강의 포즈 — 화면 오른쪽에 서서 왼쪽(시청자 기준)의 프롬프트·칠판을 설명한다
    "front": "standing naturally, facing the camera, relaxed hands, warm confident smile",
    "explain": "facing the camera and explaining, one open hand raised at chest height, mouth slightly open as if speaking, friendly expression",
    "point": "body turned slightly to the viewer's left, pointing with the index finger toward the viewer's left side of the frame as if showing a screen, looking at the camera",
    "welcome": "both arms opened wide in a welcoming gesture, big smile, facing the camera",
    "think": "one hand touching the chin, thoughtful expression, eyes looking slightly up",
    "ok": "giving a thumbs up with one hand, confident smile, facing the camera",
    "board": "seen from behind (back view), facing away from the camera toward the viewer's left, one arm raised as if writing on a board",
}
DEFAULT_AI = ["front", "explain", "point", "welcome", "think", "board"]
PROMPT = """The attached photos all show ONE real person ({refs}).
Create a NEW photorealistic image of exactly this same person — identical face, hairstyle, skin tone, body shape and the same outfit — acting as a friendly lecturer in a video tutorial.
Pose: {pose}.
Framing: from the top of the head down to mid-thigh, centered, the whole head and both hands fully inside the frame with empty space around them; nothing cropped at the sides.
Background: perfectly flat, solid pure green (#00FF00) chroma-key background. No floor, no shadow on the background, no gradient, no props.
Soft even studio lighting. No text, no logo, no watermark. Do not change the person's identity, age or clothing. Do not add green to the person or clothing."""


class Fail(RuntimeError):
    pass


def load(path):
    im = Image.open(path)
    return ImageOps.exif_transpose(im).convert("RGB")


def trim(im, pad=0.03):
    """투명한 가장자리를 잘라 낸다 (조금 여유를 남겨)."""
    a = np.asarray(im.getchannel("A"))
    ys, xs = np.nonzero(a > 20)
    if not len(xs):
        return im
    p = int(max(im.size) * pad)
    return im.crop((max(0, xs.min() - p), max(0, ys.min() - p), min(im.width, xs.max() + p + 1), min(im.height, ys.max() + p + 1)))


def key_green(im):
    """초록 배경 → 투명 + 가장자리 초록 번짐 제거 (사람 둘레로 자른다)."""
    out = key_alpha(im)
    if (np.asarray(out.getchannel("A")) > 128).mean() > 0.92:
        raise Fail("초록 배경이 아니라서 사람만 떼어 내지 못했습니다")
    return trim(out)


def key_alpha(im):
    """key_green 에서 자르기만 뺀 것 (영상 프레임은 모두 같은 틀로 잘라야 해서)."""
    rgb = np.asarray(im.convert("RGB")).astype(np.float32)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    dom = g - np.maximum(r, b)  # 초록이 다른 색보다 얼마나 센가
    alpha = 1 - np.clip((dom - 28) / (90 - 28), 0, 1)
    rgb[..., 1] = np.where(dom > 0, np.maximum(r, b) + dom * 0.15 * alpha, g)  # 번짐 줄이기
    a = Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
    out = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert("RGBA")
    out.putalpha(a)
    return out


def cutout(im):
    """rembg 가 있으면 배경을 지운다. 없으면 None."""
    try:
        from rembg import remove
    except ImportError:
        return None
    try:
        return trim(remove(im).convert("RGBA"))
    except Exception:
        return None


def card(im, radius=48, border=10):
    """배경을 못 지울 때 — 흰 테두리 둥근 사진 카드."""
    im = im.copy()
    im.thumbnail((1400, 1400))
    w, h = im.width + border * 2, im.height + border * 2
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius + border, fill=255)
    out.paste(Image.new("RGBA", (w, h), (255, 255, 255, 255)), (0, 0), mask)
    inner = Image.new("L", im.size, 0)
    ImageDraw.Draw(inner).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius, fill=255)
    out.paste(im, (border, border), inner)
    return out


def image_api(parts, aspect="3:4"):
    """제미나이 이미지 모델 → (PIL 그림, 모델). 실패하면 Fail. 이미지는 유료라 승인된 결제 키로만 (gate.NeedApproval)."""
    try:
        key = APPROVED_KEY or gate.paid_key("makelong", "제미나이 이미지 1장", "약 0.04달러")
    except gate.NoKey as e:
        raise Fail(str(e)) from None
    body = {"contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": aspect}}}
    errors = []
    for model in MODELS:
        req = urllib.request.Request(f"{API}{model}:generateContent", data=json.dumps(body).encode(),
                                     headers={"x-goog-api-key": key, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=240) as r:
                d = json.load(r)
            cand = (d.get("candidates") or [{}])[0]
            for p in cand.get("content", {}).get("parts", []):
                if (p.get("inlineData") or {}).get("data"):
                    return Image.open(io.BytesIO(base64.b64decode(p["inlineData"]["data"]))).convert("RGB"), model
            errors.append(f"{model}: 그림 없음 ({cand.get('finishReason') or d.get('promptFeedback', {}).get('blockReason')})")
        except urllib.error.HTTPError as e:
            errors.append(f"{model} {e.code}")
            if e.code in (401, 403):
                break
        except OSError as e:
            errors.append(f"{model} {type(e).__name__}")
    raise Fail(" / ".join(errors))


def gemini(photos, pose):
    names = {"front": "a front view", "face": "a face close-up", "back": "a back view"}
    parts = []
    for slot, fp in photos.items():
        im = load(fp)
        im.thumbnail((1024, 1024))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=90)
        parts.append({"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(buf.getvalue()).decode()}})
    parts.append({"text": PROMPT.format(refs=", ".join(names[s] for s in photos), pose=POSES[pose])})
    return image_api(parts)


def green_bg(im):
    """가장자리가 거의 초록이면 초록 배경 사진 (AI 강사 후보)."""
    a = np.asarray(im.convert("RGB")).astype(np.int16)
    edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    return float(((edge[:, 1] - np.maximum(edge[:, 0], edge[:, 2])) > 60).mean()) > 0.7


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--front")
    ap.add_argument("--face")
    ap.add_argument("--back")
    ap.add_argument("--move", help="움직이는 강사 영상 (cast.py animate 가 만든 배경 뺀 .webm) → 'move' 포즈")
    ap.add_argument("--name", default="")
    ap.add_argument("--ai", action="store_true", help="제미나이로 강의 포즈 만들기 (장당 약 0.04달러)")
    ap.add_argument("--poses", default="", help=f"AI 포즈 (기본 {','.join(DEFAULT_AI)}) · 고를 수 있는 것: {','.join(POSES)}")
    a = ap.parse_args()
    if not SLUG_RE.match(a.slug):
        sys.exit(f"slug 형식이 아닙니다: {a.slug}")
    video = load_video(a.slug)
    out = VIDEOS / a.slug / "presenter"
    (out / "src").mkdir(parents=True, exist_ok=True)
    cast = video.get("presenter") or {}
    poses = dict(cast.get("poses") or {})

    # 1) 원본 사진 — 다음에 포즈만 더 만들 때 다시 쓰도록 src/ 에 둔다
    photos = {}
    for slot in ("front", "face", "back"):
        src = getattr(a, slot)
        if src:
            if not Path(src).is_file():
                sys.exit(f"사진이 없습니다: {src}")
            dest = out / "src" / f"{slot}.jpg"
            load(src).save(dest, quality=92)
            photos[slot] = dest
        elif (out / "src" / f"{slot}.jpg").is_file():
            photos[slot] = out / "src" / f"{slot}.jpg"
    if not photos:
        sys.exit("사진이 하나도 없습니다 (--front · --face · --back)")
    keyed = set(cast.get("keyed") or [])  # 배경이 투명한 포즈 (아니면 사진 카드)
    for slot, fp in photos.items():
        if not getattr(a, slot) and slot in poses:
            continue
        im = load(fp)
        c = None
        if green_bg(im):  # 초록 배경(AI 강사 후보)은 바로 떼어 낸다
            try:
                c = key_green(im)
            except Fail:
                c = None
        c = c or cutout(im)
        if c is None:
            c = card(im)
            keyed.discard(slot)
        else:
            keyed.add(slot)
        c.save(out / f"{slot}.png")
        poses[slot] = f"presenter/{slot}.png"
        print(f"{slot}: 원본 사진 → {'배경 지움' if slot in keyed else '사진 카드 (rembg 가 없어 배경을 못 지움)'}")

    if a.move:  # 움직이는 강사 — 배경이 투명한 왕복 반복 영상
        if not Path(a.move).is_file() or Path(a.move).suffix != ".webm":
            sys.exit(f"움직이는 강사 영상(.webm)이 없습니다: {a.move}")
        shutil.copyfile(a.move, out / "move.webm")
        poses["move"] = "presenter/move.webm"
        keyed.add("move")
        print("move: 움직이는 강사 영상 (배경 뺀 반복)")

    # 2) AI 강의 포즈
    made, failed, model, want = [], [], "", []
    if a.ai:
        want = [p.strip() for p in (a.poses or ",".join(DEFAULT_AI)).split(",") if p.strip()]
        bad = [p for p in want if p not in POSES]
        if bad:
            sys.exit(f"없는 포즈: {', '.join(bad)} (고를 수 있는 것: {', '.join(POSES)})")
        global APPROVED_KEY
        try:  # 돈이 드니 포즈 묶음을 한 번에 승인받는다
            APPROVED_KEY = gate.paid_key("makelong", f"강사 AI 포즈 {len(want)}장 ({a.slug})", f"약 {0.04 * len(want):.2f}달러",
                                         detail=f"{a.slug}:{','.join(want)}")
        except (gate.NeedApproval, gate.NoKey) as e:
            print(e)
            sys.exit(3)
        for pose in want:
            try:
                im, model = gemini(photos, pose)
                im.save(out / "src" / f"ai_{pose}.png")
                key_green(im).save(out / f"{pose}.png")
                poses[pose] = f"presenter/{pose}.png"
                made.append(pose)
                keyed.add(pose)
                print(f"{pose}: AI 포즈 ({model})")
            except Fail as e:
                failed.append(pose)
                print(f"{pose}: 실패 — {e}", file=sys.stderr)

    video = load_video(a.slug)  # 그동안 바뀐 내용을 덮어쓰지 않게
    video["presenter"] = {**cast, "name": a.name or cast.get("name", ""), "poses": poses, "keyed": sorted(keyed),
                          "ai": sorted(set(cast.get("ai", [])) | set(made)), **({"model": model} if model else {})}
    save_video(video)
    print(json.dumps({"poses": sorted(poses), "keyed": sorted(keyed), "ai_made": made, "ai_failed": failed}, ensure_ascii=False))
    if want and not made:
        sys.exit(2)


if __name__ == "__main__":
    main()
