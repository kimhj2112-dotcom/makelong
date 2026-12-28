"""눈 내리는 서울 — 3분 뮤직비디오 덩어리 모션(애니매틱) 렌더러.

최종 영상이 아니라 구도 · 카메라 · 동선 · 표정 · 눈과 바람의 타이밍만 보는 블록 애니메이션.
장면 시간은 board.json 에서 읽는다 (장면 보드에서 시간을 고치면 그대로 따라감). 노래를 깔아 박자와 맞춰 본다.
유료 모델 · 외부 API를 쓰지 않는다 (Pillow + numpy + imageio-ffmpeg 만).

    python boards/2026-12-28-snow-seoul-mv/animatic.py            # animatic.mp4 (1280×720) + storyboard.png
    python boards/2026-12-28-snow-seoul-mv/animatic.py --draft    # animatic_draft.mp4 (640×360) 빠른 확인
    python boards/2026-12-28-snow-seoul-mv/animatic.py --stills   # 장면마다 덩어리 그림 blockout/sceneN.png (장면 보드 칸 채움)
    python boards/2026-12-28-snow-seoul-mv/animatic.py --only 12  # 한 장면만 (확인용, animatic_s12.mp4)

노래: 환경변수 MV_SONG 이 있으면 그 파일, 없으면 구글 드라이브 music 폴더의 「2026-12-06 StyleKorean winter.mp3」.
"""
import json, math, os, random, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import imageio_ffmpeg

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SONG_NAME = "2026-12-06 StyleKorean winter.mp3"
DRAFT = "--draft" in sys.argv
STILLS = "--stills" in sys.argv
ONLY = int(sys.argv[sys.argv.index("--only") + 1]) if "--only" in sys.argv else 0
SC = 1 / 3 if DRAFT else 2 / 3
W, H = int(1920 * SC), int(1080 * SC)
FPS = 24
BAR = 84  # 위아래 레터박스(글자 자리) — 1920 기준


def song_path():
    if os.environ.get("MV_SONG"):
        return Path(os.environ["MV_SONG"])
    if os.name == "nt":
        return Path("G:/내 드라이브/music") / SONG_NAME
    return Path.home() / "GoogleDrive" / "music" / SONG_NAME


FONT_FILES = ["/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", "C:/Windows/Fonts/malgunbd.ttf", "C:/Windows/Fonts/malgun.ttf"]


def font(px):
    for f in FONT_FILES:
        try:
            return ImageFont.truetype(f, max(8, int(px)), index=1 if f.endswith(".ttc") else 0)
        except OSError:
            continue
    return ImageFont.load_default()


F_MID, F_SMALL = font(28 * SC), font(22 * SC)

# ── 색 ──────────────────────────────────────────
SKY_T, SKY_B = (40, 52, 74), (112, 120, 136)
BLD = [(36, 44, 58), (50, 58, 74), (66, 74, 90)]
WIN = (236, 190, 118)
PAVE, SNOWG = (104, 106, 112), (214, 220, 228)
LAMP = (255, 196, 120)
COAT, COAT_D = (224, 210, 186), (186, 172, 150)
SCARF, SKIN, SKIN_D = (130, 130, 136), (228, 198, 178), (196, 164, 146)
HAIR, PANTS, BOOT = (22, 18, 20), (32, 32, 36), (16, 16, 18)
M_COAT, M_COAT_D = (60, 62, 68), (42, 44, 48)
INK, WHITE, TEAR = (26, 26, 30), (246, 248, 252), (170, 210, 245)


def P(v): return v * SC
def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def lerp(a, b, x): return a + (b - a) * x
def mixc(a, b, x): return tuple(int(lerp(p, q, max(0, min(1, x)))) for p, q in zip(a, b))
def seg(t, a, b): return max(0.0, min(1.0, (t - a) / (b - a)))
def pts(seq): return [(P(x), P(y)) for x, y in seq]


def rot(seq, ang, cx, cy):
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in seq]


def ell(d, cx, cy, rx, ry, fill):
    d.ellipse([P(cx - rx), P(cy - ry), P(cx + rx), P(cy + ry)], fill=fill)


# ── 시간에 따라 바뀌는 날씨 (노래 구조에 맞춤 · 전역 초) ─────────
def snow_amount(t):
    if t < 38: return 0.0
    if t < 44: return 0.08
    if t < 60: return lerp(0.15, 1.0, seg(t, 44, 58))
    if 96 <= t < 104: return lerp(1.0, 2.6, math.sin(seg(t, 96, 104) * math.pi))
    if 128 <= t < 136: return 1.5
    if t >= 164: return lerp(1.0, 2.2, seg(t, 164, 180))
    return 0.9


def wind(t):
    for a, b, w in ((8, 38, 0.7), (76, 82, 1.1), (96, 104, 1.3), (128, 136, 1.5)):
        if a <= t < b:
            return w * (0.8 + 0.2 * math.sin(t * 2.3))
    return 0.3 + 0.1 * math.sin(t * 1.7)


def ground_snow(t): return ease(seg(t, 44, 80))


rng = random.Random(28)
FLAKES = [(rng.random(), rng.random(), rng.uniform(1.6, 5.5), rng.uniform(0.4, 1.0)) for _ in range(900)]
BOKEH = [(rng.random(), rng.uniform(0.25, 0.85), rng.uniform(18, 60), rng.choice([WIN, LAMP, (230, 120, 90), (150, 190, 230)])) for _ in range(46)]


def snow(d, t, amount=None, wind_=None, fall=0.22, streak=0.0, big=1.0):
    amount = snow_amount(t) if amount is None else amount
    wind_ = wind(t) if wind_ is None else wind_
    n = int(min(len(FLAKES), 300 * amount))
    for x0, y0, sz, sp in FLAKES[:n]:
        x = ((x0 - wind_ * 0.18 * sp * t) % 1.0) * W
        y = ((y0 + fall * sp * t) % 1.0) * H
        r = P(sz * big)
        if streak or wind_ > 1.0:
            ln = P((streak or wind_ * 14) * sp)
            d.line([(x, y), (x + ln, y - ln * 0.3)], fill=WHITE, width=max(1, int(r * 0.8)))
        else:
            d.ellipse([x - r, y - r, x + r, y + r], fill=WHITE)


def sky(d, top=SKY_T, bot=SKY_B, y0=0, y1=1080):
    steps = 24
    for i in range(steps):
        a, b = y0 + (y1 - y0) * i / steps, y0 + (y1 - y0) * (i + 1) / steps
        d.rectangle([0, P(a), W, P(b) + 1], fill=mixc(top, bot, i / steps))


def skyline(d, base, scroll=0.0, scale=1.0, seed=1, layers=3, lit=0.35):
    r = random.Random(seed)
    for li in range(layers):
        col = BLD[li]
        x = -400 + (scroll * (0.3 + 0.35 * li)) % 260 - 260
        while x < 2200:
            bw = r.uniform(110, 260) * scale
            bh = r.uniform(240, 640) * scale * (1.25 - li * 0.25)
            d.rectangle([P(x), P(base - bh), P(x + bw), P(base)], fill=col)
            if li == layers - 1:
                for wy in range(int(base - bh + 24), int(base - 20), int(38 * scale) or 1):
                    for wx in range(int(x + 16), int(x + bw - 16), int(34 * scale) or 1):
                        if r.random() < lit:
                            d.rectangle([P(wx), P(wy), P(wx + 14 * scale), P(wy + 18 * scale)], fill=WIN)
            x += bw + r.uniform(4, 30)


def street_ground(d, horizon, t, vx=960, lines=True, move=0.0):
    g = mixc(PAVE, SNOWG, ground_snow(t))
    d.rectangle([0, P(horizon), W, H], fill=g)
    if lines:
        edge = mixc((80, 82, 88), (186, 194, 204), ground_snow(t))
        for x in (-900, -200, 2120, 2820):
            d.line(pts([(vx, horizon), (x, 1080)]), fill=edge, width=max(1, int(P(5))))
        for k in range(10):  # 보도블록 줄 — 앞으로 흘러 움직임을 보여 준다
            z = ((k + move) % 10) / 10
            y = horizon + (1080 - horizon) * z * z
            d.line([(0, P(y)), (W, P(y))], fill=edge, width=1)


def lamp(d, x, base, h, on=True):
    d.rectangle(pts([(x - 6, base - h), (x + 6, base)]), fill=INK)
    d.rectangle(pts([(x - 34, base - h - 10), (x + 34, base - h + 6)]), fill=INK)
    if on:
        ell(d, x, base - h + 16, 26, 12, LAMP)


def bokeh(d, t, speed=0.12, y_shift=0.0, alpha_dark=0.0):
    for x0, y0, r, c in BOKEH:
        x = ((x0 - speed * t) % 1.0) * 2100 - 90
        c2 = mixc(c, (60, 66, 80), alpha_dark)
        ell(d, x, y0 * 1080 + y_shift, r, r, c2)


# ── 인물 (덩어리) ─────────────────────────────────
WOMAN = {"coat": COAT, "coat_d": COAT_D, "hair_len": 0.50, "scarf": True, "hem": 0.20}
MAN = {"coat": M_COAT, "coat_d": M_COAT_D, "hair_len": 0.80, "scarf": False, "hem": 0.08}


def hair_shape(x, top, r, tip_y, side, wind_, t, width):
    """머리 뒤로 늘어진 머리카락 다각형. side = 바람이 미는 방향(+1 오른쪽)."""
    sway = math.sin(t * 3.1) * 0.25 + math.sin(t * 7.3) * 0.08
    off = side * wind_ * (tip_y - top) * 0.32 * (1 + sway)
    lift = wind_ * (tip_y - top) * 0.18
    return [(x - width, top + r * 0.8), (x + width, top + r * 0.8),
            (x + width * 1.1 + off * 0.5, (top + tip_y) / 2), (x + width * 0.6 + off, tip_y - lift),
            (x - width * 0.4 + off * 0.9, tip_y - lift * 0.8), (x - width * 1.05 + off * 0.45, (top + tip_y) / 2)]


def figure(d, x, yf, h, t, who=WOMAN, view="side", face=1, walk=1.0, wind_=None, head_up=0.0):
    """x = 발 가운데, yf = 발바닥, h = 키(1920 기준 픽셀). view = side | front | back."""
    wind_ = wind(t) if wind_ is None else wind_
    ph = t * walk * 5.6
    bob = -abs(math.sin(ph)) * h * 0.012 * walk
    r = h * 0.064
    hy = yf - h + r + bob
    sh_y = yf - h * 0.83 + bob
    hem_y = yf - h * who["hem"] + bob
    hip_y = yf - h * 0.47 + bob
    wside = -face if view == "side" else 1
    # 다리
    lw = max(2, int(P(h * 0.045)))
    for k in (0, 1):
        sw = math.sin(ph + k * math.pi) * walk
        if view == "side":
            fx = x + sw * h * 0.16 * face
            d.line(pts([(x, hip_y), (fx, yf)]), fill=PANTS, width=lw)
            bx0, bx1 = sorted((fx - h * 0.01 * face, fx + h * 0.045 * face))
            d.rectangle(pts([(bx0, yf - h * 0.025), (bx1, yf)]), fill=BOOT)
        else:
            lx = x + (k - 0.5) * h * 0.08
            ly = yf - max(0, sw) * h * 0.03
            d.line(pts([(lx, hip_y), (lx, ly)]), fill=PANTS, width=lw)
            d.rectangle(pts([(lx - h * 0.025, ly - h * 0.025), (lx + h * 0.025, ly)]), fill=BOOT)
    # 머리카락 (몸 뒤)
    tip = yf - h * who["hair_len"] + bob
    if view == "back":
        pass  # 등 위에 그린다
    else:
        d.polygon(pts(hair_shape(x - face * r * 0.35 * (view == "side"), hy - r, r, tip, wside, wind_, t, r * 1.05)), fill=HAIR)
    # 코트
    if view == "side":
        sway = math.sin(ph) * h * 0.012 * walk
        d.polygon(pts([(x - h * 0.06, sh_y), (x + h * 0.07, sh_y), (x + h * 0.10 + sway, hem_y), (x - h * 0.11 + sway, hem_y)]), fill=who["coat"])
        d.line(pts([(x + h * 0.02 * face, sh_y + h * 0.04), (x + h * 0.035 * face, hip_y)]), fill=who["coat_d"], width=max(1, int(P(h * 0.02))))  # 팔(주머니)
    else:
        d.polygon(pts([(x - h * 0.12, sh_y), (x + h * 0.12, sh_y), (x + h * 0.15, hem_y), (x - h * 0.15, hem_y)]), fill=who["coat"])
        d.line(pts([(x, sh_y + h * 0.05), (x, hem_y)]), fill=who["coat_d"], width=max(1, int(P(h * 0.008))))
    if who["scarf"]:
        d.rectangle(pts([(x - h * 0.07, sh_y - h * 0.02), (x + h * 0.07, sh_y + h * 0.035)]), fill=SCARF)
    # 머리
    hx = x
    if view == "back":
        ell(d, hx, hy, r, r, HAIR)
        d.polygon(pts(hair_shape(hx, hy - r, r, tip, 1, wind_, t, r * 1.15)), fill=HAIR)
    else:
        ell(d, hx, hy - head_up * r * 0.1, r * (0.92 if view == "side" else 1), r * (1 - head_up * 0.15), SKIN)
        if view == "side":
            d.chord(pts([(hx - r, hy - r * 1.08), (hx + r, hy + r * 0.9)]), 180, 360, fill=HAIR)
            d.pieslice(pts([(hx - r * 1.05, hy - r), (hx + r * 0.9, hy + r)]), 90 if face > 0 else 270, 270 if face > 0 else 90, fill=HAIR)
            ell(d, hx + face * r * 0.55, hy - r * 0.05 - head_up * r * 0.3, r * 0.09, r * 0.09, INK)
        else:
            d.chord(pts([(hx - r * 1.05, hy - r * 1.1), (hx + r * 1.05, hy + r * 0.7)]), 180, 360, fill=HAIR)
            for s in (-1, 1):
                d.polygon(pts([(hx + s * r * 0.75, hy - r * 0.4), (hx + s * r * 1.08, hy - r * 0.2), (hx + s * r * 1.0 + wind_ * r * 0.4, hy + r * 1.6), (hx + s * r * 0.7, hy + r * 1.1)]), fill=HAIR)
                ell(d, hx + s * r * 0.33, hy + r * 0.05 - head_up * r * 0.35, r * 0.09, r * 0.07, INK)


def layer_figure(im, alpha, blur=0.0, **kw):
    """반투명 · 흐린 인물 (멀리 보이는 그 · 유리 반사 · 사라짐)."""
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    figure(ImageDraw.Draw(lay), **kw)
    if blur > 0.3:
        lay = lay.filter(ImageFilter.GaussianBlur(P(blur)))
    if alpha < 1:
        a = lay.getchannel("A").point(lambda v: int(v * max(0, alpha)))
        lay.putalpha(a)
    im.paste(lay, (0, 0), lay)


# ── 얼굴 클로즈업 ───────────────────────────────
EXPR = {
    "sad":     dict(eye=0.55, brow=0.55, mouth=-0.35, open=0.0, look=(0.0, 0.35)),
    "longing": dict(eye=0.95, brow=0.85, mouth=-0.15, open=0.12, look=(0.0, -0.05)),
    "tearful": dict(eye=0.70, brow=0.95, mouth=-0.55, open=0.04, look=(0.0, 0.0)),
    "closed":  dict(eye=0.0, brow=0.65, mouth=-0.3, open=0.0, look=(0.0, 0.0)),
    "up":      dict(eye=0.8, brow=0.6, mouth=-0.2, open=0.05, look=(0.0, -0.9)),
}


def emix(a, b, x):
    A, B = EXPR[a], EXPR[b]
    out = {k: lerp(A[k], B[k], x) for k in ("eye", "brow", "mouth", "open")}
    out["look"] = (lerp(A["look"][0], B["look"][0], x), lerp(A["look"][1], B["look"][1], x))
    return out


def face_cu(d, cx, cy, s, e, t, wind_=0.3, tear=0.0, cover=0.0, breath=0.0):
    """cx,cy = 얼굴 가운데, s = 얼굴 높이. cover = 바람에 머리카락이 얼굴을 덮은 정도(0~1)."""
    side = 1
    sway = math.sin(t * 2.7) * 0.06 + wind_ * 0.25
    # 뒤 머리
    d.polygon(pts([(cx - s * 0.46, cy - s * 0.42), (cx + s * 0.46, cy - s * 0.42), (cx + s * (0.62 + sway), cy + s * 1.6),
                   (cx - s * (0.58 - sway), cy + s * 1.6)]), fill=HAIR)
    # 목 · 코트 · 목도리
    d.rectangle(pts([(cx - s * 0.12, cy + s * 0.3), (cx + s * 0.12, cy + s * 0.62)]), fill=SKIN_D)
    d.polygon(pts([(cx - s * 1.2, cy + s * 1.6), (cx - s * 0.55, cy + s * 0.68), (cx + s * 0.55, cy + s * 0.68), (cx + s * 1.2, cy + s * 1.6)]), fill=COAT)
    d.rounded_rectangle(pts([(cx - s * 0.5, cy + s * 0.5), (cx + s * 0.5, cy + s * 0.82)]), radius=P(s * 0.12), fill=SCARF)
    # 얼굴
    ell(d, cx, cy, s * 0.31, s * 0.41, SKIN)
    lx, ly = e["look"]
    ey = cy - s * 0.02
    for sgn in (-1, 1):
        ex = cx + sgn * s * 0.135
        oh = s * 0.05 * max(0.04, e["eye"])
        ell(d, ex, ey + s * 0.03, s * 0.075, s * 0.03, mixc(SKIN, (230, 150, 150), 0.35))  # 붉은 눈가
        ell(d, ex, ey, s * 0.065, oh, WHITE)
        if e["eye"] > 0.15:
            ell(d, ex + lx * s * 0.025, ey + ly * oh * 0.6, s * 0.03, min(s * 0.03, oh), INK)
        d.line(pts([(ex - s * 0.07, ey - oh * 0.7), (ex, ey - oh * 1.05), (ex + s * 0.07, ey - oh * 0.7)]), fill=INK, width=max(1, int(P(s * 0.012))))
        bi = s * (0.13 + 0.035 * e["brow"])  # 안쪽 눈썹이 올라갈수록 슬픈 얼굴
        bo = s * 0.12
        d.line(pts([(cx + sgn * s * 0.05, ey - bi), (cx + sgn * s * 0.2, ey - bo)]), fill=HAIR, width=max(1, int(P(s * 0.022))))
        if tear > 0:
            ty = ey + s * 0.04
            d.line(pts([(ex + sgn * s * 0.02, ty), (ex + sgn * s * 0.035, ty + s * 0.36 * min(1, tear))]), fill=TEAR, width=max(1, int(P(s * 0.014))))
    d.line(pts([(cx, cy + s * 0.02), (cx - s * 0.02, cy + s * 0.12), (cx + s * 0.015, cy + s * 0.13)]), fill=SKIN_D, width=max(1, int(P(s * 0.01))))
    my = cy + s * 0.22
    tremble = math.sin(t * 31) * s * 0.004 * (e["mouth"] < -0.3)
    if e["open"] > 0.06:
        ell(d, cx, my, s * 0.06, s * 0.03 * e["open"] * 4, (120, 60, 64))
    d.line(pts([(cx - s * 0.08, my - e["mouth"] * s * 0.025 + tremble), (cx, my), (cx + s * 0.08, my - e["mouth"] * s * 0.025 - tremble)]),
           fill=(170, 96, 98), width=max(1, int(P(s * 0.016))))
    # 얼굴 옆 머리 · 날리는 가닥
    for sgn in (-1, 1):
        d.polygon(pts([(cx + sgn * s * 0.24, cy - s * 0.38), (cx + sgn * s * 0.36, cy - s * 0.25), (cx + sgn * s * (0.40 - sgn * sway * 0.6), cy + s * 1.4),
                       (cx + sgn * s * (0.27 - sgn * sway * 0.3), cy + s * 1.2), (cx + sgn * s * 0.29, cy + s * 0.1)]), fill=HAIR)
    d.chord(pts([(cx - s * 0.36, cy - s * 0.52), (cx + s * 0.36, cy - s * 0.05)]), 180, 360, fill=HAIR)
    for k in range(4):
        y0 = cy - s * 0.2 + k * s * 0.12
        amp = s * 0.12 * wind_ * (1 + math.sin(t * 4 + k))
        d.line(pts([(cx + s * 0.34, y0), (cx + s * 0.5 + amp * 0.5, y0 + s * 0.05), (cx + s * 0.62 + amp, y0 + s * 0.02)]), fill=HAIR, width=max(1, int(P(s * 0.01))))
    if cover > 0:  # 돌풍에 얼굴을 덮은 머리카락
        c = cover
        d.polygon(pts([(cx + s * 0.4, cy - s * 0.4), (cx + s * 0.4 - s * 0.9 * c, cy - s * 0.3), (cx + s * 0.4 - s * 1.0 * c, cy + s * 0.25),
                       (cx + s * 0.4 - s * 0.6 * c, cy + s * 0.5), (cx + s * 0.4, cy + s * 0.3)]), fill=HAIR)
    if breath > 0:
        for k in range(5):
            ell(d, cx + s * (0.05 + 0.12 * k * breath), my + s * 0.05 - k * s * 0.02, s * 0.05 * (1 + k * 0.5) * breath, s * 0.04 * (1 + k * 0.4) * breath, (232, 236, 242))


# ── 장면 ────────────────────────────────────────
def s1(im, d, lt, t):  # 눈 오기 전 서울 스카이라인 · 드론 돌리 인
    sky(d)
    for k in range(4):
        y = 120 + k * 70
        x = ((t * 18 * (k + 1)) % 2400) - 400
        d.rounded_rectangle(pts([(x, y), (x + 900, y + 40)]), radius=P(20), fill=mixc(SKY_T, SKY_B, 0.5 + k * 0.1))
    z = lerp(1.0, 1.18, ease(lt))
    skyline(d, 900, scroll=t * 6, scale=z, seed=3, lit=0.2 + 0.25 * lt)
    d.rectangle([0, P(900), W, H], fill=(30, 34, 44))
    for k in range(18):
        ell(d, (k * 113 + t * 40) % 1920, 950 + (k % 3) * 30, 6, 4, LAMP)


def s2(im, d, lt, t):  # 텅 빈 보도 · 찬바람에 굴러가는 잎
    sky(d, y1=420)
    skyline(d, 420, scale=0.7, seed=5)
    street_ground(d, 420, t)
    for x in (300, 1500):
        lamp(d, x, 760, 520)
    d.line(pts([(1100, 760), (1100, 300)]), fill=INK, width=int(P(16)))  # 앙상한 가로수
    for k in range(6):
        d.line(pts([(1100, 420 + k * 40), (1100 + (k % 2 * 2 - 1) * (160 - k * 18), 330 + k * 40)]), fill=INK, width=int(P(6)))
    r = random.Random(9)
    for k in range(14):
        sp = r.uniform(0.6, 1.4)
        x = 2000 - ((lt * 2400 * sp + r.uniform(0, 1800)) % 2300)
        y = r.uniform(820, 1020) - abs(math.sin(t * 6 * sp + k)) * 30
        a = t * 8 * sp + k
        d.polygon(rot(pts([(x - 14, y), (x, y - 7), (x + 14, y), (x, y + 7)]), a, P(x), P(y)), fill=(150, 110, 70))


def s3(im, d, lt, t):  # 뒷모습 · 뒤에서 따라감
    sky(d, y1=520)
    skyline(d, 520, scale=0.75, seed=7)
    street_ground(d, 520, t, move=t * 1.2)
    for k, x in enumerate((420, 1500)):
        lamp(d, x, 640, 300 - k * 20)
    figure(d, 960, 1010, 640, t, view="back", walk=1.0)
    snow(d, t)


def s4(im, d, lt, t):  # 옆 트래킹 · 85mm · 머리 흩날림
    d.rectangle([0, 0, W, H], fill=(46, 52, 66))
    bokeh(d, t, speed=0.10)
    d.rectangle([0, P(940), W, H], fill=mixc(PAVE, SNOWG, ground_snow(t)))
    figure(d, 900, 1130, 960, t, view="side", face=1, walk=1.0)
    snow(d, t)


def s5(im, d, lt, t):  # 얼굴 클로즈업 · 상심 · 입김
    d.rectangle([0, 0, W, H], fill=(44, 50, 64))
    bokeh(d, t, speed=-0.05, alpha_dark=0.3)
    br = max(0.0, math.sin(seg(lt, 0.55, 0.95) * math.pi))
    face_cu(d, 960 + math.sin(t * 5.6) * 6, 520 + abs(math.sin(t * 5.6)) * 6, 640, EXPR["sad"], t, wind_=wind(t), breath=br)


def s6(im, d, lt, t):  # 손 인서트 · 첫 눈송이
    d.rectangle([0, 0, W, H], fill=(52, 58, 72))
    bokeh(d, t, speed=0.02, alpha_dark=0.5)
    op = ease(seg(lt, 0.0, 0.35))
    d.polygon(pts([(0, 760), (700, 640), (760, 860), (0, 1080)]), fill=COAT)  # 소매
    cx, cy = 980, 720 - op * 60
    d.ellipse(pts([(cx - 240, cy - 120), (cx + 200, cy + 150)]), fill=SKIN)
    for k in range(4):  # 손가락: 주먹 → 폄
        a = math.radians(-60 + k * 22) * op + math.radians(-90) * (1 - op)
        fx, fy = cx + 150 + math.cos(a) * 30, cy - 40 + k * 50
        d.line(pts([(fx, fy), (fx + math.cos(a) * 170 * (0.4 + 0.6 * op), fy + math.sin(a) * 60)]), fill=SKIN, width=int(P(52)))
    fl = seg(lt, 0.3, 0.6)
    fy = lerp(60, cy - 20, ease(fl))
    melt = 1 - seg(lt, 0.75, 1.0)
    rr = 22 * melt
    if rr > 1:
        for k in range(6):
            a = k * math.pi / 3 + t * 0.4
            d.line(pts([(cx, fy), (cx + math.cos(a) * rr, fy + math.sin(a) * rr)]), fill=WHITE, width=max(1, int(P(5))))
    if lt > 0.75:
        ell(d, cx, cy - 20, 12, 8, (200, 220, 240))  # 녹은 물방울
    snow(d, t, amount=0.12, big=1.6)


def s7(im, d, lt, t):  # 로우 앵글 · 멈춰서 올려다봄 · 크레인 다운
    sky(d, top=(30, 38, 56), bot=(80, 90, 110))
    for sgn in (-1, 1):  # 위로 모이는 빌딩
        for k in range(3):
            bx = 960 + sgn * (520 + k * 260)
            d.polygon(pts([(bx - 130, 1080), (bx + 130, 1080), (bx + 60 - sgn * 120, -100), (bx - 60 - sgn * 120, -100)]), fill=BLD[k])
    up = ease(seg(lt, 0.1, 0.6))
    cy = lerp(1330, 1250, ease(lt))
    figure(d, 960, cy, 1100, t, view="front", walk=max(0, 1 - lt * 4), head_up=up)
    snow(d, t, big=1.3)


def s8(im, d, lt, t):  # 올려다본 하늘 · 눈송이가 쏟아짐 · 천천히 회전
    d.rectangle([0, 0, W, H], fill=(24, 30, 44))
    ang = lt * 0.5
    for k in range(4):
        a = ang + k * math.pi / 2 + 0.6
        c = (960 + math.cos(a) * 1300, 540 + math.sin(a) * 1300)
        d.polygon(rot([(P(c[0] - 300), P(c[1] - 300)), (P(c[0] + 300), P(c[1] - 300)), (P(960 + math.cos(a) * 420), P(540 + math.sin(a) * 420))], 0, 0, 0), fill=BLD[1])
    r = random.Random(4)
    for k in range(int(360 * min(1.0, snow_amount(t)))):
        a0, z0, sp = r.uniform(0, 6.283), r.random(), r.uniform(0.5, 1.0)
        z = (z0 + t * 0.12 * sp) % 1.0
        dist = 40 + z * z * 1200
        a = a0 + ang
        x, y = 960 + math.cos(a) * dist, 540 + math.sin(a) * dist
        rr = 1.5 + z * 14
        ell(d, x, y, rr, rr, mixc((120, 130, 150), WHITE, z))


def s9(im, d, lt, t):  # 횡단보도 와이드 · 왼→오
    sky(d, y1=560)
    skyline(d, 560, scale=0.8, seed=11, lit=0.45)
    street_ground(d, 560, t, lines=False)
    d.rectangle(pts([(0, 700), (1920, 900)]), fill=mixc((70, 72, 78), (190, 196, 206), ground_snow(t) * 0.8))
    for k in range(12):
        d.rectangle(pts([(k * 170 + 20, 712), (k * 170 + 110, 888)]), fill=mixc((200, 200, 200), WHITE, 0.5))
    ell(d, 1700, 420, 70, 70, (180, 40, 40)); ell(d, 1700, 420, 26, 26, (255, 90, 80))
    d.rectangle(pts([(1690, 470), (1710, 700)]), fill=INK)
    x = lerp(160, 1560, lt)
    for k in range(int(lt * 14)):
        fx = 160 + k * 100
        ell(d, fx, 845 + (k % 2) * 16, 12, 5, (150, 156, 166))
    figure(d, x, 850, 380, t, view="side", face=1, walk=1.0)
    snow(d, t)


def s10(im, d, lt, t):  # 상점 유리창 · 반사
    d.rectangle([0, 0, W, H], fill=(40, 44, 56))
    off = (t * 220) % 640
    for k in range(-1, 4):
        x = k * 640 - off
        d.rectangle(pts([(x + 20, 120), (x + 600, 900)]), fill=(150, 112, 70))  # 따뜻한 유리창
        d.rectangle(pts([(x + 20, 120), (x + 600, 900)]), outline=INK, width=int(P(14)))
        for j in range(3):
            ell(d, x + 140 + j * 160, 420 + (j % 2) * 160, 50, 50, (220, 180, 120))
    look = math.sin(seg(lt, 0.35, 0.65) * math.pi)
    layer_figure(im, 0.35, blur=2, x=1180 + look * 40, yf=1040, h=860, t=t, view="side", face=-1, walk=1.0)
    d = ImageDraw.Draw(im)
    d.rectangle([0, P(900), W, H], fill=mixc(PAVE, SNOWG, ground_snow(t)))
    figure(d, 820, 1120, 980, t, view="front" if look > 0.5 else "side", face=1, walk=1.0)
    snow(d, t)


def s11(im, d, lt, t):  # 돌풍 · 머리카락이 얼굴을 덮었다 쓸어 넘김
    d.rectangle([0, 0, W, H], fill=(46, 52, 68))
    bokeh(d, t, speed=0.03, alpha_dark=0.4)
    shake = (math.sin(t * 13) * 8, math.cos(t * 11) * 6)
    cover = ease(seg(lt, 0.0, 0.25)) * (1 - ease(seg(lt, 0.5, 0.75)))
    face_cu(d, 960 + shake[0], 540 + shake[1], 560, EXPR["sad"], t, wind_=1.3, cover=cover)
    hp = seg(lt, 0.45, 0.8)
    if 0 < hp < 1:  # 쓸어 넘기는 손
        hx = lerp(1500, 620, ease(hp))
        d.ellipse(pts([(hx - 90, 330), (hx + 90, 470)]), fill=SKIN)
        d.polygon(pts([(hx + 60, 420), (hx + 120, 380), (1920, 760), (1920, 900)]), fill=COAT)
    snow(d, t, wind_=1.4)


def street_far(d, t, empty=False):
    sky(d, top=(28, 34, 50), bot=(70, 78, 96), y1=600)
    for sgn in (-1, 1):
        d.polygon(pts([(960 + sgn * 160, 560), (960 + sgn * 160, 180), (960 + sgn * 1100, -200), (960 + sgn * 1100, 1100)]), fill=BLD[1])
        for k in range(6):
            x = 960 + sgn * (200 + k * 130)
            d.rectangle(pts([(x - 18, 300 + k * 20), (x + 18, 340 + k * 24)]), fill=WIN)
    d.polygon(pts([(960 - 160, 560), (960 + 160, 560), (960 + 1100, 1100), (960 - 1100, 1100)]), fill=mixc(PAVE, SNOWG, ground_snow(t)))
    lamp(d, 1010, 590, 170)
    d.polygon(pts([(960, 430), (900, 600), (1120, 600), (1060, 430)]), fill=(120, 100, 70))  # 가로등 아래 빛 웅덩이


def s12(im, d, lt, t):  # 오버숄더 · 거리 끝의 그 · 랙 포커스
    street_far(d, t)
    rf = ease(seg(lt, 0.25, 0.65))
    layer_figure(im, 1.0, blur=lerp(6, 0, rf), x=1000, yf=600, h=210, t=t, who=MAN, view="front", walk=0.0, wind_=0.4)
    snow(ImageDraw.Draw(im), t, big=0.7)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)  # 앞 여자 어깨 · 뒷머리
    ld.polygon(pts([(-100, 1080), (60, 760), (420, 700), (640, 1080)]), fill=COAT + (255,))
    ell(ld, 300, 560, 190, 210, HAIR + (255,))
    ld.polygon(pts([(120, 560), (480, 560), (560 + wind(t) * 60, 1080), (60, 1080)]), fill=HAIR + (255,))
    lay = lay.filter(ImageFilter.GaussianBlur(P(lerp(0, 14, rf))))
    im.paste(lay, (0, 0), lay)


def s13(im, d, lt, t):  # 아련한 눈빛 · 푸시 인
    d.rectangle([0, 0, W, H], fill=(40, 46, 60))
    bokeh(d, t, speed=0.0, alpha_dark=0.5)
    s = lerp(620, 760, ease(lt))
    face_cu(d, 960, 520 + (s - 620) * 0.2, s, emix("sad", "longing", ease(seg(lt, 0, 0.4))), t, wind_=0.4)
    snow(d, t, big=1.2)


def s14(im, d, lt, t):  # 눈보라 속에 사라지는 그
    street_far(d, t)
    gone = ease(seg(lt, 0.3, 0.7))
    if gone < 1:
        layer_figure(im, 1 - gone, blur=gone * 8, x=1000, yf=600, h=210, t=t, who=MAN, view="front", walk=0.0, wind_=0.4 + gone)
    d = ImageDraw.Draw(im)
    snow(d, t, wind_=1.6)
    wh = math.sin(seg(lt, 0.2, 0.8) * math.pi) * 0.45  # 하얗게 휘몰아침
    if wh > 0.01:
        im.paste(Image.blend(im, Image.new("RGB", im.size, (220, 226, 236)), wh))


def s15(im, d, lt, t):  # 눈 익스트림 클로즈업 · 눈물이 고임
    d.rectangle([0, 0, W, H], fill=SKIN)
    blink = 1 - math.sin(seg(lt, 0.6, 0.7) * math.pi)
    cx, cy = 960, 560
    ell(d, cx, cy + 40, 520, 160, mixc(SKIN, (230, 150, 150), 0.4))
    ell(d, cx, cy, 460, 190 * blink + 2, WHITE)
    if blink > 0.2:
        ell(d, cx - 20, cy + 10, 170, min(170, 190 * blink), (60, 44, 36)); ell(d, cx - 20, cy + 10, 80, min(80, 190 * blink), INK)
        ell(d, cx + 30, cy - 40, 30, 30, WHITE)
    d.arc(pts([(cx - 480, cy - 200 * blink - 10), (cx + 480, cy + 200 * blink + 10)]), 180, 360, fill=INK, width=int(P(26)))
    for k in range(14):  # 속눈썹
        a = math.pi + k / 13 * math.pi
        x0, y0 = cx + math.cos(a) * 470, cy + math.sin(a) * (200 * blink + 10)
        d.line(pts([(x0, y0), (x0 + math.cos(a) * 70, y0 + math.sin(a) * 90 - 30)]), fill=INK, width=int(P(8)))
    fill_ = ease(seg(lt, 0.1, 0.9))
    d.arc(pts([(cx - 440, cy - 170), (cx + 440, cy + 170 + fill_ * 20)]), 20, 160, fill=TEAR, width=max(1, int(P(8 + 26 * fill_))))
    for k in range(6):
        a = k * math.pi / 3
        d.line(pts([(cx - 300, cy - 280), (cx - 300 + math.cos(a) * 26, cy - 280 + math.sin(a) * 26)]), fill=WHITE, width=int(P(5)))
    snow(d, t, amount=0.3, big=2.0)


def s16(im, d, lt, t):  # 눈물이 떨어진다 · 슬로 모션 · 틸트 다운
    tilt = ease(lt) * 700
    d.rectangle([0, 0, W, H], fill=(44, 50, 64))
    d.ellipse(pts([(-700, -500 - tilt), (1200, 1000 - tilt)]), fill=SKIN)  # 뺨
    d.rounded_rectangle(pts([(-200, 1100 - tilt), (2100, 1700 - tilt)]), radius=P(80), fill=SCARF)
    for k in range(40):
        r = random.Random(k)
        ell(d, r.uniform(0, 1920), r.uniform(1150, 1650) - tilt, 10, 10, WHITE)
    slide = ease(seg(lt, 0.0, 0.35))
    if lt < 0.35:
        y = lerp(80, 760, slide); x = lerp(760, 980, slide)
    else:
        fall = ease(seg(lt, 0.35, 0.9))
        x, y = 980, lerp(760 - tilt * 0.35, 1180 - tilt, fall)
    if lt < 0.92:
        d.polygon(pts([(x, y - 46), (x - 22, y), (x + 22, y)]), fill=TEAR); ell(d, x, y + 4, 22, 22, TEAR)
        ell(d, x - 7, y - 4, 6, 6, WHITE)
    else:
        sp = seg(lt, 0.92, 1.0)
        for k in range(8):
            a = math.pi + k / 7 * math.pi
            ell(d, x + math.cos(a) * 60 * sp, 1180 - tilt + math.sin(a) * 40 * sp, 7, 7, TEAR)
    snow(d, t, amount=0.6, fall=0.08, big=1.4)


def s17(im, d, lt, t):  # 눈 속에 홀로 · 반 바퀴 오빗
    a = lt * math.pi
    sky(d, top=(30, 38, 56), bot=(84, 92, 110), y1=560)
    skyline(d, 560, scroll=-a * 900, scale=0.8, seed=13, lit=0.45)
    street_ground(d, 560, t, lines=False)
    c = math.cos(a)
    view = "front" if c > 0.45 else ("back" if c < -0.45 else "side")
    heave = math.sin(t * 2.2) * 6
    figure(d, 960, 1000 + heave, 700, t, view=view, face=1, walk=0.0)
    snow(d, t)


def s18(im, d, lt, t):  # 다시 바람 · 눈을 감고 바람을 맞음
    d.rectangle([0, 0, W, H], fill=(38, 44, 60))
    bokeh(d, t, speed=0.25, alpha_dark=0.4)
    s = lerp(480, 560, ease(lt))
    face_cu(d, 900, 470, s, emix("tearful", "closed", ease(seg(lt, 0.1, 0.4))), t, wind_=1.6, tear=1.0)
    snow(d, t, wind_=1.8, streak=26)


def s19(im, d, lt, t):  # 다시 걷기 · 멀어지는 뒷모습 · 발자국
    sky(d, y1=520)
    skyline(d, 520, scale=0.75, seed=17, lit=0.5)
    street_ground(d, 520, t)
    q = ease(lt)
    yf = lerp(1060, 760, q); h = lerp(720, 300, q)
    for k in range(int(q * 12)):
        z = k / 12
        ell(d, 960 + (k % 2 * 2 - 1) * 14 * (1 - z), lerp(1070, yf + 10, z), 16 * (1 - z * 0.6), 7 * (1 - z * 0.6), (160, 168, 180))
    lamp(d, 520, 700, 320); lamp(d, 1400, 700, 320)
    figure(d, 960, yf, h, t, view="back", walk=1.0)
    snow(d, t)


def topdown_figure(d, x, y, s, t):
    """위에서 본 사람: 어깨 타원 + 머리 + 뒤로 늘어진 머리카락."""
    ell(d, x, y, s * 0.5, s * 0.22, COAT)
    sw = math.sin(t * 3) * s * 0.06
    d.polygon(pts([(x - s * 0.16, y), (x + s * 0.16, y), (x + s * 0.12 + sw, y + s * 0.55), (x - s * 0.12 + sw, y + s * 0.55)]), fill=HAIR)
    ell(d, x, y - s * 0.04, s * 0.17, s * 0.17, HAIR)


def s20(im, d, lt, t):  # 뒤에서 떠오르는 크레인 업
    q = ease(lt)
    d.rectangle([0, 0, W, H], fill=mixc(PAVE, SNOWG, ground_snow(t)))
    for sgn in (-1, 1):
        x = 960 + sgn * lerp(700, 380, q)
        d.line(pts([(x, 0), (960 + sgn * lerp(900, 420, q), 1080)]), fill=(170, 178, 190), width=int(P(10)))
    s = lerp(360, 120, q)
    y = lerp(600, 500, q) - t % 1 * 0
    for k in range(16):
        ell(d, 960 + (k % 2 * 2 - 1) * s * 0.12, y + s * 0.7 + k * s * 0.35, s * 0.06, s * 0.03, (150, 158, 170))
    topdown_figure(d, 960, y, s, t)
    snow(d, t, fall=0.4)


def s21(im, d, lt, t):  # 가로등 높이를 지나 더 높이
    s20(im, d, 1.0, t)
    y = lerp(-300, 1400, ease(lt))  # 가로등 갓이 앞을 지나감
    d.rounded_rectangle(pts([(500, y - 90), (1100, y + 90)]), radius=P(60), fill=INK)
    d.rounded_rectangle(pts([(520, y - 120), (1080, y - 70)]), radius=P(30), fill=WHITE)
    ell(d, 800, y + 40, 200, 40, LAMP)
    d.rectangle(pts([(1080, y - 20), (2000, y + 20)]), fill=INK)
    snow(d, t, amount=0.5, big=1.8)


def s22(im, d, lt, t):  # 빌딩 중간 높이 · 점이 된 그녀 · 풀 아웃
    q = ease(lt)
    d.rectangle([0, 0, W, H], fill=mixc((70, 78, 96), SNOWG, 0.7))
    d.polygon(pts([(1250 - q * 200, 0), (1920, 0), (1920, 1080), (1500 - q * 300, 1080)]), fill=BLD[1])  # 빌딩 벽
    for k in range(12):
        ell(d, 1600 - q * 250 + (k % 3) * 90, 80 + k * 85, 22, 14, WIN)
    d.polygon(pts([(200, 0), (700, 0), (1100, 1080), (500, 1080)]), fill=mixc((90, 94, 104), SNOWG, 0.85))  # 보도
    x, y = lerp(640, 690, lt), lerp(560, 500, lt)
    topdown_figure(d, x, y, lerp(60, 26, q), t)
    for k in range(6):
        lamp_y = (k * 200 + 60) % 1080
        ell(d, 470 + k * 60, lamp_y, 14, 14, LAMP)
    snow(d, t, fall=0.45)


def city_grid(d, t, zoom, ang):
    d.rectangle([0, 0, W, H], fill=SNOWG)
    r = random.Random(21)
    blk = 260 * zoom
    cx, cy = 960, 540
    for i in range(-7, 8):
        for j in range(-5, 6):
            x, y = cx + i * blk, cy + j * blk
            bw, bh = blk * r.uniform(0.55, 0.8), blk * r.uniform(0.55, 0.8)
            col = mixc(BLD[r.randrange(3)], WHITE, r.uniform(0.45, 0.75))  # 눈 덮인 지붕
            d.polygon(rot([(P(x - bw / 2), P(y - bh / 2)), (P(x + bw / 2), P(y - bh / 2)), (P(x + bw / 2), P(y + bh / 2)), (P(x - bw / 2), P(y + bh / 2))], ang, P(cx), P(cy)), fill=col)
            lx, ly = rot([(P(x + blk / 2), P(y + blk / 2))], ang, P(cx), P(cy))[0]
            d.ellipse([lx - P(6), ly - P(6), lx + P(6), ly + P(6)], fill=LAMP)
    if zoom > 0.5:  # 아직 보이는 작은 점 — 그녀
        fx, fy = rot([(P(cx + blk * 0.5), P(cy + blk * 0.1 + t % 8 * 2))], ang, P(cx), P(cy))[0]
        d.ellipse([fx - P(5), fy - P(5), fx + P(5), fy + P(5)], fill=COAT_D)


def s23(im, d, lt, t):  # 눈 내리는 서울 탑다운 · 회전하며 상승
    city_grid(d, t, lerp(1.0, 0.6, ease(lt)), lt * 0.25)
    snow(d, t, fall=0.6, big=1.3)


def s24(im, d, lt, t):  # 더 높이 · 눈송이가 화면을 덮으며 끝
    city_grid(d, t, lerp(0.6, 0.38, ease(lt)), 0.25 + lt * 0.15)
    r = random.Random(5)
    for k in range(int(120 + 400 * lt)):
        a0, z0 = r.uniform(0, 6.283), r.random()
        z = (z0 + t * 0.15) % 1.0
        dist = z * z * 1300
        ell(d, 960 + math.cos(a0) * dist, 540 + math.sin(a0) * dist, 2 + z * 22, 2 + z * 22, WHITE)


DRAW = [s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11, s12, s13, s14, s15, s16, s17, s18, s19, s20, s21, s22, s23, s24]


# ── 화면 글자 · 진행 ──────────────────────────────
def overlay(d, sc, t, total):
    d.rectangle([0, 0, W, P(BAR)], fill=(0, 0, 0)); d.rectangle([0, H - P(BAR), W, H], fill=(0, 0, 0))
    d.text((P(36), P(22)), f"#{sc['n']:02d} · {sc.get('camera', '')}"[:60], font=F_MID, fill=WHITE)
    d.text((W - P(430), P(22)), f"MV PREVIS  {int(t // 60)}:{t % 60:04.1f} / {int(total // 60)}:{total % 60:02.0f}", font=F_MID, fill=(230, 200, 80))
    d.text((P(36), H - P(BAR) + P(14)), sc.get("text", "")[:60], font=F_SMALL, fill=WHITE)
    d.text((P(36), H - P(BAR) + P(46)), ("동작: " + sc.get("action", "") + "   ·   소리: " + sc.get("sound", ""))[:90], font=F_SMALL, fill=(170, 176, 186))
    d.rectangle([0, P(BAR) - P(5), W * t / total, P(BAR)], fill=(230, 200, 80))


def frame(scenes, i, t, total):
    sc = scenes[i]
    lt = (t - sc["start"]) / max(0.01, sc["end"] - sc["start"])
    im = Image.new("RGB", (W, H), SKY_B)
    DRAW[min(i, len(DRAW) - 1)](im, ImageDraw.Draw(im), max(0.0, min(1.0, lt)), t)
    if t < 1.0:
        im = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), im, t)
    if t > total - 3:
        im = Image.blend(im, Image.new("RGB", (W, H), WHITE), seg(t, total - 3, total))
    overlay(ImageDraw.Draw(im), sc, t, total)
    return im


def load_board():
    b = json.loads((HERE / "board.json").read_text(encoding="utf-8"))
    return b, b["scenes"]


def stills(b, scenes, total):
    out = HERE / "blockout"; out.mkdir(exist_ok=True)
    tw, th, cols = 480, 270, 6
    rows = math.ceil(len(scenes) / cols)
    sheet = Image.new("RGB", (tw * cols, (th + 54) * rows), (18, 18, 20)); sd = ImageDraw.Draw(sheet)
    f1, f2 = font(18), font(15)
    for i, sc in enumerate(scenes):
        t = sc["start"] + (sc["end"] - sc["start"]) * (0.75 if i in (5, 10, 13, 15) else 0.5)
        im = frame(scenes, i, t, total)
        im.save(out / f"scene{sc['n']}.png")
        sc["blockout"] = f"boards/{HERE.name}/blockout/scene{sc['n']}.png"
        x, y = (i % cols) * tw, (i // cols) * (th + 54)
        sheet.paste(im.resize((tw, th)), (x, y))
        sd.text((x + 8, y + th + 4), f"#{sc['n']:02d}  {sc['start']:g}–{sc['end']:g}초", font=f1, fill=(230, 200, 80))
        sd.text((x + 8, y + th + 28), sc.get("text", "")[:30], font=f2, fill=WHITE)
    sheet.save(HERE / "storyboard.png")
    sys.path.insert(0, str(ROOT / "tools"))
    import board as B  # 저장 형식(rev 등)을 board.py 에 맡긴다
    bb = B.load(HERE.name)
    by_n = {s["n"]: s for s in scenes}
    for s in bb["scenes"]:
        if by_n.get(s["n"], {}).get("blockout"):
            s["blockout"] = by_n[s["n"]]["blockout"]
    B.save(bb)
    print("덩어리 그림:", out, "· 콘티:", HERE / "storyboard.png")


def main():
    b, scenes = load_board()
    total = max(s["end"] for s in scenes)
    if STILLS:
        global W, H, SC, F_MID, F_SMALL
        SC = 2 / 3; W, H = 1280, 720; F_MID, F_SMALL = font(28 * SC), font(22 * SC)
        return stills(b, scenes, total)
    idx = [ONLY - 1] if ONLY else range(len(scenes))
    t0, t1 = (scenes[ONLY - 1]["start"], scenes[ONLY - 1]["end"]) if ONLY else (0.0, total)
    out = HERE / (f"animatic_s{ONLY}.mp4" if ONLY else ("animatic_draft.mp4" if DRAFT else "animatic.mp4"))
    song = song_path()
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if song.is_file():
        cmd += ["-ss", f"{t0:.2f}", "-t", f"{t1 - t0:.2f}", "-i", str(song), "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k", "-shortest"]
    else:
        print("노래 파일이 없어 소리 없이 만든다:", song, file=sys.stderr)
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-crf", "22", "-movflags", "+faststart", str(out)]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    i = idx[0]
    for f in range(int(round(t0 * FPS)), int(round(t1 * FPS))):
        t = f / FPS
        while i < len(scenes) - 1 and t >= scenes[i]["end"]:
            i += 1
        ff.stdin.write(frame(scenes, i, t, total).tobytes())
    ff.stdin.close(); ff.wait()
    if ff.returncode != 0:
        sys.exit("ffmpeg 실패")
    print("완료:", out)


if __name__ == "__main__":
    main()
