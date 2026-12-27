"""눈길 순록 추적 — 30초 프리비즈(덩어리 모션) 렌더러.

최종 영상이 아니라 장면 구성 · 카메라 · 동선 · 표정 타이밍만 보는 블록 애니메이션.
유료 모델 · 외부 API를 쓰지 않는다 (Pillow + numpy + imageio-ffmpeg 만).

    python previs.py            # previs.mp4 + storyboard.png
    python previs.py --fast     # 960×540 빠른 확인용
"""
import math, random, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

HERE = Path(__file__).resolve().parent
FAST = "--fast" in sys.argv
SC = 0.5 if FAST else 1.0
W, H = int(1920 * SC), int(1080 * SC)
FPS = 24
BAR = int(96 * SC)  # 위아래 레터박스(글자 자리)

FONT_FILES = ["/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", "C:/Windows/Fonts/malgunbd.ttf", "C:/Windows/Fonts/malgun.ttf"]
def font(size):
    for f in FONT_FILES:
        try:
            return ImageFont.truetype(f, int(size * SC), index=1 if f.endswith(".ttc") else 0)  # ttc 1 = KR
        except OSError:
            continue
    return ImageFont.load_default()
F_BIG, F_MID, F_SMALL = font(34), font(28), font(22)

# 색 — 회색빛 프리비즈 팔레트
SKY, SKY2 = (150, 163, 176), (186, 196, 205)
SNOW, SNOW_SH = (226, 232, 238), (196, 205, 214)
ROAD, RUT = (176, 168, 156), (140, 130, 118)
TREE, TREE2 = (60, 78, 74), (88, 104, 98)
SUV, SUV_D, GLASS = (104, 92, 64), (70, 62, 44), (150, 170, 182)
WHEEL, LIGHT = (35, 35, 38), (200, 40, 40)
DEER, DEER_D, ANTLER = (122, 102, 80), (90, 74, 58), (214, 200, 176)
SKIN, SKIN_D = (201, 165, 138), (170, 134, 110)
HAT, FUR, BEARD, JACKET = (88, 70, 54), (130, 110, 88), (78, 62, 46), (76, 90, 58)
INK, WHITE, RED = (30, 30, 34), (245, 245, 245), (220, 60, 50)

# ── 샷 목록 (초) ── shots.md 와 같은 순서
SHOTS = [
    ("S01", "와이드 · 측면 트래킹", 0.0, 4.0, "눈 덮인 비포장 길. 앞에 순록, 뒤에 투박한 SUV가 쫓는다"),
    ("S02", "MCU · 앞유리 너머", 4.0, 7.0, "사냥꾼(40대 · 털모자 · 수염) — 가늘게 뜬 눈, 집중"),
    ("S03", "후방 로우 트래킹", 7.0, 10.0, "SUV 뒤에서. 바퀴가 눈을 튀기며 순록과 거리를 좁힌다"),
    ("S04", "순록 측면 MS", 10.0, 12.0, "순록이 갑자기 왼쪽으로 방향을 튼다"),
    ("S05", "CU · 사냥꾼 표정 전환", 12.0, 15.0, "집중 → 놀람(눈 커짐 · 눈썹 위 · 입 벌어짐), 핸들 꺾으며 몸 쏠림"),
    ("S06", "탑뷰 · 드론", 15.0, 19.0, "SUV 뒤가 미끄러지며 돈다(피시테일), 눈보라가 부채꼴로"),
    ("S07", "인서트 · 핸들", 19.0, 22.0, "장갑 낀 손이 핸들을 반대로 급히 감는다(카운터 스티어)"),
    ("S08", "와이드 · 길 밖 설원", 22.0, 26.0, "간신히 자세를 잡고 길을 벗어나 순록을 따라 설원으로"),
    ("S09", "CU 푸시인 · 사냥꾼", 26.0, 30.0, "이를 악문 급박한 표정, 땀 · 입김 — 눈은 순록에 고정"),
]
TOTAL = SHOTS[-1][3]

def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def lerp(a, b, x): return a + (b - a) * x
def rot(pts, ang, cx, cy):
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]
def P(v): return v * SC  # 1920 기준 좌표 → 실제

rng = random.Random(7)
FLAKES = [(rng.random(), rng.random(), rng.uniform(1.5, 5), rng.uniform(0.4, 1.0)) for _ in range(380)]
TREES = [(rng.random() * 3, rng.uniform(0.7, 1.3), rng.random()) for _ in range(40)]

def snow(d, t, wind=0.0, fall=0.25, streak=0.0):
    for x0, y0, sz, sp in FLAKES:
        x = ((x0 + wind * sp * t) % 1.0) * W
        y = ((y0 + fall * sp * t) % 1.0) * H
        r = P(sz)
        if streak:
            d.line([(x, y), (x - P(streak) * sp, y - P(streak) * 0.25 * sp)], fill=WHITE, width=max(1, int(r * 0.7)))
        else:
            d.ellipse([x - r, y - r, x + r, y + r], fill=WHITE)

def tree(d, x, base, h, col=TREE):
    w = h * 0.38
    for i in range(3):
        top = base - h + i * h * 0.22
        d.polygon([(P(x), P(top)), (P(x - w * (0.6 + i * 0.2)), P(top + h * 0.42)), (P(x + w * (0.6 + i * 0.2)), P(top + h * 0.42))], fill=col)
    d.polygon([(P(x), P(base - h)), (P(x - w * 0.25), P(base - h * 0.75)), (P(x + w * 0.25), P(base - h * 0.75))], fill=SNOW)  # 눈 얹힌 끝

def ground(d, horizon):
    d.rectangle([0, 0, W, P(horizon)], fill=SKY)
    d.rectangle([0, P(horizon - 120), W, P(horizon)], fill=SKY2)
    d.rectangle([0, P(horizon), W, H], fill=SNOW)

def suv_side(d, x, y, s, tilt=0.0, face=1):
    """x,y = 차 바닥 가운데. s = 차 길이."""
    L, Hh = s, s * 0.34
    def F(px, py): return (P(x + px * face), P(y + py))
    body = [F(-L/2, -0.12*s), F(L/2, -0.12*s), F(L/2, -Hh), F(L*0.28, -Hh), F(L*0.18, -Hh-0.22*s), F(-L*0.46, -Hh-0.22*s), F(-L/2, -Hh)]
    cx, cy = P(x), P(y - Hh / 2)
    d.polygon(rot(body, tilt, cx, cy), fill=SUV, outline=SUV_D)
    win = [F(L*0.16, -Hh-0.03*s), F(L*0.24, -Hh-0.02*s), F(L*0.16, -Hh-0.19*s), F(-L*0.42, -Hh-0.19*s), F(-L*0.42, -Hh-0.03*s)]
    d.polygon(rot(win, tilt, cx, cy), fill=GLASS)
    rack = [F(-L*0.44, -Hh-0.27*s), F(L*0.14, -Hh-0.27*s), F(L*0.14, -Hh-0.23*s), F(-L*0.44, -Hh-0.23*s)]
    d.polygon(rot(rack, tilt, cx, cy), fill=INK)
    spare = rot([F(-L/2 - 0.05*s, -0.3*s)], tilt, cx, cy)[0]
    r = P(0.13 * s); d.ellipse([spare[0]-r*0.5, spare[1]-r, spare[0]+r*0.5, spare[1]+r], fill=WHEEL)
    for wx in (-L*0.32, L*0.32):
        c = rot([F(wx, -0.1*s)], tilt, cx, cy)[0]; r = P(0.13*s)
        d.ellipse([c[0]-r, c[1]-r, c[0]+r, c[1]+r], fill=WHEEL); d.ellipse([c[0]-r*0.4, c[1]-r*0.4, c[0]+r*0.4, c[1]+r*0.4], fill=(110, 110, 110))

def suv_rear(d, x, y, s, roll=0.0):
    w, h = s, s * 0.78
    cx, cy = P(x), P(y - h / 2)
    def R(pts): return rot([(P(x + a), P(y + b)) for a, b in pts], roll, cx, cy)
    d.polygon(R([(-w/2, -0.08*s), (w/2, -0.08*s), (w/2, -h*0.62), (w*0.4, -h), (-w*0.4, -h), (-w/2, -h*0.62)]), fill=SUV, outline=SUV_D)
    d.polygon(R([(-w*0.36, -h*0.66), (w*0.36, -h*0.66), (w*0.32, -h*0.94), (-w*0.32, -h*0.94)]), fill=GLASS)
    for sx in (-1, 1):
        d.polygon(R([(sx*w*0.44, -h*0.5), (sx*w*0.36, -h*0.5), (sx*w*0.36, -h*0.36), (sx*w*0.44, -h*0.36)]), fill=LIGHT)
        d.polygon(R([(sx*w*0.48, 0), (sx*w*0.3, 0), (sx*w*0.3, -0.2*s), (sx*w*0.48, -0.2*s)]), fill=WHEEL)
    c = R([(0, -h*0.38)])[0]; r = P(0.17*s)
    d.ellipse([c[0]-r, c[1]-r, c[0]+r, c[1]+r], fill=WHEEL); d.ellipse([c[0]-r*0.4, c[1]-r*0.4, c[0]+r*0.4, c[1]+r*0.4], fill=(110, 110, 110))

def suv_top(d, x, y, s, ang):
    L, Wd = s, s * 0.46
    def R(pts): return rot([(P(x + a), P(y + b)) for a, b in pts], ang, P(x), P(y))
    for wx in (-L*0.32, L*0.32):
        for wy in (-Wd/2, Wd/2):
            d.polygon(R([(wx-0.08*s, wy-0.04*s), (wx+0.08*s, wy-0.04*s), (wx+0.08*s, wy+0.04*s), (wx-0.08*s, wy+0.04*s)]), fill=WHEEL)
    d.polygon(R([(-L/2, -Wd/2), (L/2, -Wd/2), (L/2, Wd/2), (-L/2, Wd/2)]), fill=SUV, outline=SUV_D)
    d.polygon(R([(L*0.12, -Wd*0.4), (L*0.26, -Wd*0.36), (L*0.26, Wd*0.36), (L*0.12, Wd*0.4)]), fill=GLASS)
    d.polygon(R([(-L*0.36, -Wd*0.36), (L*0.08, -Wd*0.36), (L*0.08, Wd*0.36), (-L*0.36, Wd*0.36)]), outline=INK, width=max(1, int(P(5))))

def deer(d, x, y, s, t, face=1, turn=0.0, run=1.0):
    """x,y = 발바닥 가운데. turn 0→1 이면 몸이 화면 쪽으로 돌아선다(폭이 좁아짐)."""
    sq = lerp(1.0, 0.45, turn)
    def F(px, py): return (P(x + px * face * sq), P(y + py))
    ph = t * 9 * run
    bob = -abs(math.sin(ph)) * s * 0.05 * run
    for i, lx in enumerate((-0.32, -0.22, 0.24, 0.34)):
        sw = math.sin(ph + (i % 2) * math.pi + (i // 2) * 0.6) * 0.22 * s * run
        top = F(lx * s, -0.48 * s + bob)
        d.line([top, F(lx * s + sw * 0.5, -0.24 * s), F(lx * s + sw, 0)], fill=DEER_D, width=max(2, int(P(0.05 * s))))
    d.ellipse([*F(-0.45 * s, -0.78 * s + bob), *F(0.45 * s, -0.44 * s + bob)] if face * sq > 0 else
              [*F(0.45 * s, -0.78 * s + bob), *F(-0.45 * s, -0.44 * s + bob)], fill=DEER)
    neck = [F(0.28 * s, -0.7 * s + bob), F(0.42 * s, -0.62 * s + bob), F(0.6 * s, -0.98 * s + bob), F(0.48 * s, -1.02 * s + bob)]
    d.polygon(neck, fill=DEER)
    hx, hy = F(0.58 * s, -1.02 * s + bob); hr = P(0.1 * s)
    d.ellipse([hx - hr * 1.3, hy - hr, hx + hr * 1.3, hy + hr], fill=DEER_D)
    for side in (-0.06, 0.06):
        b = F(0.54 * s + side * s, -1.1 * s + bob)
        tip = F(0.40 * s + side * 2 * s, -1.5 * s + bob)
        d.line([b, tip], fill=ANTLER, width=max(2, int(P(0.03 * s))))
        for k in (0.4, 0.7):
            m = (lerp(b[0], tip[0], k), lerp(b[1], tip[1], k))
            d.line([m, (m[0] + P(0.12 * s) * face, m[1] - P(0.08 * s))], fill=ANTLER, width=max(2, int(P(0.025 * s))))
    d.ellipse([*F(-0.5 * s, -0.74 * s + bob), *F(-0.42 * s, -0.66 * s + bob)] if face * sq > 0 else
              [*F(-0.42 * s, -0.74 * s + bob), *F(-0.5 * s, -0.66 * s + bob)], fill=WHITE)  # 흰 꼬리

def spray(d, x, y, t, n=26, spread=1.0, dirx=-1, size=1.0, seed=0):
    r = random.Random(seed + int(t * FPS))
    for _ in range(n):
        a = r.uniform(0, 1)
        px = x + dirx * a * 220 * spread + r.uniform(-30, 30)
        py = y - math.sin(a * math.pi) * 90 * spread * r.uniform(0.4, 1.2)
        rr = P(r.uniform(6, 20) * size * (1 - a * 0.5))
        d.ellipse([P(px) - rr, P(py) - rr, P(px) + rr, P(py) + rr], fill=SNOW)

EXPR = {
    "focus": dict(raise_=-0.2, angle=0.35, eye=0.55, mouth=0.0, teeth=0.0, sweat=0.0, look=0.0),
    "alarm": dict(raise_=0.9, angle=-0.5, eye=1.25, mouth=0.75, teeth=0.0, sweat=0.3, look=-0.5),
    "grit":  dict(raise_=-0.55, angle=0.9, eye=0.8, mouth=0.0, teeth=1.0, sweat=1.0, look=-0.25),
}
def mix(a, b, x): return {k: lerp(EXPR[a][k], EXPR[b][k], x) for k in EXPR[a]}

def face(d, cx, cy, s, e, lean=0.0, breath=0.0):
    """cx,cy = 얼굴 가운데(1920 기준), s = 얼굴 높이."""
    def F(px, py): return (P(cx + px * s), P(cy + py * s))
    pts = lambda *a: [F(*p) for p in a]
    d.polygon(rot(pts((-1.2, 1.4), (1.2, 1.4), (0.9, 0.55), (-0.9, 0.55)), lean * 0.5, P(cx), P(cy + s)), fill=JACKET)  # 어깨
    d.rectangle([*F(-0.6, -0.6), *F(0.6, -0.15)], fill=FUR)  # 귀덮개(우샨카)
    d.rectangle([*F(-0.62, -0.2), *F(-0.42, 0.25)], fill=FUR); d.rectangle([*F(0.42, -0.2), *F(0.62, 0.25)], fill=FUR)
    d.ellipse([*F(-0.42, -0.45), *F(0.42, 0.55)], fill=SKIN)
    d.polygon(pts((-0.42, 0.05), (0.42, 0.05), (0.36, 0.42), (0.0, 0.62), (-0.36, 0.42)), fill=BEARD)  # 수염
    d.rectangle([*F(-0.55, -0.78), *F(0.55, -0.38)], fill=HAT); d.rectangle([*F(-0.6, -0.48), *F(0.6, -0.32)], fill=FUR)
    d.polygon(pts((-0.04, -0.1), (0.04, -0.1), (0.08, 0.1), (-0.08, 0.1)), fill=SKIN_D)  # 코
    for sx in (-1, 1):
        ex, ey = sx * 0.17, -0.12
        eh = 0.06 * e["eye"]
        d.ellipse([*F(ex - 0.09, ey - eh), *F(ex + 0.09, ey + eh)], fill=WHITE, outline=INK)
        pr = min(0.045, eh * 0.9)
        px = ex + e["look"] * 0.03
        d.ellipse([*F(px - pr, ey - pr), *F(px + pr, ey + pr)], fill=INK)
        by = ey - 0.11 - e["raise_"] * 0.06
        inner, outer = (ex - sx * 0.1, by + e["angle"] * 0.05), (ex + sx * 0.12, by - e["angle"] * 0.02)
        d.line([F(*inner), F(*outer)], fill=BEARD, width=max(3, int(P(0.045 * s))))
    my = 0.26
    if e["teeth"] > 0.5:
        d.rectangle([*F(-0.15, my - 0.04), *F(0.15, my + 0.04)], fill=WHITE, outline=INK)
        d.line([F(-0.15, my), F(0.15, my)], fill=INK, width=max(1, int(P(3))))
        for k in (-0.08, 0.0, 0.08):
            d.line([F(k, my - 0.04), F(k, my + 0.04)], fill=INK, width=max(1, int(P(2))))
    elif e["mouth"] > 0.05:
        mh = 0.09 * e["mouth"]
        d.ellipse([*F(-0.08, my - mh), *F(0.08, my + mh)], fill=(60, 20, 20))
    else:
        d.line([F(-0.11, my), F(0.11, my)], fill=INK, width=max(2, int(P(0.03 * s))))
    if e["sweat"] > 0.2:
        sx0, sy0 = 0.33, -0.25 + (1 - e["sweat"]) * 0.1
        d.polygon(pts((sx0, sy0), (sx0 - 0.03, sy0 + 0.07), (sx0 + 0.03, sy0 + 0.07)), fill=(170, 210, 235))
        d.ellipse([*F(sx0 - 0.03, sy0 + 0.04), *F(sx0 + 0.03, sy0 + 0.1)], fill=(170, 210, 235))
    if breath > 0:
        for k in range(3):
            r = (0.03 + k * 0.03) * breath
            ox = 0.3 + k * 0.09 * breath
            d.ellipse([*F(ox - r, my - r + 0.05), *F(ox + r, my + r + 0.05)], fill=(235, 238, 242))

def windshield(d, t):
    d.polygon([(0, 0), (W, 0), (W, P(130)), (0, P(130))], fill=INK)
    d.polygon([(0, 0), (P(170), 0), (P(260), H), (0, H)], fill=INK)
    d.polygon([(W, 0), (W - P(170), 0), (W - P(260), H), (W, H)], fill=INK)
    a = math.radians(lerp(-75, 10, (math.sin(t * 3.2) + 1) / 2))  # 와이퍼
    bx, by = P(700), P(1040)
    d.line([(bx, by), (bx + math.sin(a) * P(760), by - math.cos(a) * P(760))], fill=INK, width=int(P(10)))

# ── 샷별 그리기 ── (d, lt = 샷 안의 진행 0~1, t = 전체 초)
def s01(d, lt, t):
    ground(d, 560)
    for x0, sc_, z in TREES:
        x = ((x0 * 1400 - t * 90 * (0.5 + z)) % 2600) - 300
        tree(d, x, 560 + z * 60, 220 * sc_ * (0.6 + z * 0.6), TREE2 if z < 0.5 else TREE)
    d.rectangle([0, P(720), W, P(860)], fill=ROAD)
    for k in range(14):
        x = ((k * 160 - t * 600) % 2240) - 160
        d.rectangle([P(x), P(780), P(x + 70), P(792)], fill=RUT)
    deer(d, lerp(1420, 1330, ease(lt)), 800, 170, t)
    sx = lerp(420, 640, ease(lt)); bump = math.sin(t * 11) * 5
    spray(d, sx - 160, 820, t, n=18, spread=0.8)
    suv_side(d, sx, 830 + bump, 420, tilt=math.sin(t * 7) * 0.02)
    snow(d, t, wind=-0.9, fall=0.3)

def s02(d, lt, t):
    d.rectangle([0, 0, W, H], fill=(120, 132, 140))
    shake = math.sin(t * 23) * 6
    face(d, 960 + shake, 600 + math.sin(t * 17) * 5, 560, EXPR["focus"])
    snow(d, t, wind=-0.2, fall=0.15, streak=40)
    windshield(d, t)

def s03(d, lt, t):
    vx, vy = 960, 470
    ground(d, vy)
    for x0, sc_, z in TREES[:20]:
        side = -1 if z < 0.5 else 1
        k = ((x0 + t * 0.35) % 1.0)
        x = vx + side * (120 + k ** 2 * 1400); base = vy + 20 + k ** 2 * 400
        tree(d, x, base, 60 + k ** 2 * 700, TREE)
    d.polygon([(P(vx - 40), P(vy)), (P(vx + 40), P(vy)), (P(1660), H), (P(260), H)], fill=ROAD)
    for k in range(10):
        z = ((k / 10) + t * 0.9) % 1.0
        y = vy + z ** 2 * 610; hw = 30 + z ** 2 * 520
        d.rectangle([P(vx - hw * 0.5), P(y), P(vx - hw * 0.5 + 6 + z * 30), P(y + 4 + z * 18)], fill=RUT)
        d.rectangle([P(vx + hw * 0.5 - 6 - z * 30), P(y), P(vx + hw * 0.5), P(y + 4 + z * 18)], fill=RUT)
    ds = lerp(70, 120, ease(lt))  # 순록이 가까워짐
    deer(d, vx + math.sin(t * 2) * 30, vy + 70 + lerp(0, 40, ease(lt)), ds, t, face=1, turn=0.85)
    for sx in (-1, 1):
        spray(d, 960 + sx * 190, 1000, t, n=14, spread=0.7, dirx=sx, seed=sx)
    suv_rear(d, 960 + math.sin(t * 3) * 25, 1010 + math.sin(t * 12) * 8, 560, roll=math.sin(t * 6) * 0.03)
    snow(d, t, wind=0.05, fall=0.55)

def s04(d, lt, t):
    ground(d, 520)
    for x0, sc_, z in TREES[:18]:
        x = ((x0 * 1400 - t * 300 * (0.5 + z)) % 2600) - 300
        tree(d, x, 520 + z * 40, 200 * sc_, TREE2)
    d.rectangle([0, P(760), W, P(1000)], fill=ROAD)
    k = ease((lt - 0.35) / 0.5)
    x = lerp(900, 700, k); y = lerp(930, 1020, k)
    deer(d, x, y, 360 * lerp(1, 1.15, k), t, face=1 if k < 0.5 else -1, turn=math.sin(k * math.pi) * 0.9, run=lerp(1, 1.4, k))
    if k > 0.05:
        spray(d, x + 120, y - 20, t, n=int(30 * k), spread=0.6, dirx=1, seed=3)
        d.line([(P(1250), P(300)), (P(1250 - 380 * k), P(300))], fill=RED, width=int(P(12)))
        d.polygon([(P(1250 - 380 * k - 40), P(300)), (P(1250 - 380 * k), P(270)), (P(1250 - 380 * k), P(330))], fill=RED)
        d.text((P(1270), P(278)), "급회전!", font=F_BIG, fill=RED)
    snow(d, t, wind=-1.0, fall=0.3)

def s05(d, lt, t):
    d.rectangle([0, 0, W, H], fill=(112, 124, 134))
    k = ease((lt - 0.2) / 0.35)
    whip = math.sin(k * math.pi) * -120
    face(d, 960 + whip + math.sin(t * 25) * 4 * (1 + k * 2), 600, lerp(560, 640, k), mix("focus", "alarm", k), lean=-0.35 * k)
    snow(d, t, wind=-0.3 + k * 1.2, fall=0.15, streak=40)
    windshield(d, t)

TRACK = []
def s06(d, lt, t):
    d.rectangle([0, 0, W, H], fill=SNOW)
    for x0, sc_, z in TREES:
        tx, ty = (x0 / 3) * 1920, z * 1080
        if 700 < tx < 1250:
            continue
        r = 40 + sc_ * 30
        d.ellipse([P(tx - r), P(ty - r), P(tx + r), P(ty + r)], fill=TREE); d.ellipse([P(tx - r * 0.4), P(ty - r * 0.4), P(tx + r * 0.4), P(ty + r * 0.4)], fill=SNOW_SH)
    d.polygon([(P(820), 0), (P(1100), 0), (P(1100), H), (P(820), H)], fill=ROAD)
    k = lt
    dx = lerp(960, 960, k); dy = lerp(380, 300, k)
    if k > 0.1:  # 순록: 길 위에서 왼쪽 설원으로 꺾어 나감
        q = ease((k - 0.1) / 0.6); dx, dy = lerp(960, 380, q), lerp(330, 220, q)
    d.ellipse([P(dx - 30), P(dy - 55), P(dx + 30), P(dy + 55)], fill=DEER)
    d.ellipse([P(dx - 14), P(dy - 80), P(dx + 14), P(dy - 52)], fill=DEER_D)
    cx = lerp(960, 760, ease((k - 0.25) / 0.75)); cy = lerp(880, 620, ease(k))
    ang = -math.pi / 2 + math.radians(65 * math.sin(min(1, k * 1.6) * math.pi * 0.9) - 25 * ease((k - 0.5) / 0.5))
    TRACK.append((cx, cy, ang))
    for px, py, pa in TRACK[::2]:
        for side in (-1, 1):
            ox, oy = math.cos(pa + math.pi / 2) * 85 * side, math.sin(pa + math.pi / 2) * 85 * side
            d.ellipse([P(px + ox - 8), P(py + oy - 8), P(px + ox + 8), P(py + oy + 8)], fill=RUT)
    if 0.15 < k < 0.85:
        spray(d, cx + 120, cy + 80, t, n=40, spread=1.4, dirx=1, size=1.4, seed=6)
    suv_top(d, cx, cy, 380, ang)
    snow(d, t, wind=0.1, fall=0.05)

def s07(d, lt, t):
    d.rectangle([0, 0, W, H], fill=(70, 74, 78))
    d.rectangle([0, P(760), W, H], fill=(50, 52, 56))  # 대시보드
    d.rectangle([P(240), 0, P(1680), P(380)], fill=(170, 180, 188))  # 앞유리 너머 하얀 설원
    snow(d, t, wind=1.6, fall=0.1, streak=60)
    d.rectangle([P(240), P(380), P(1680), P(400)], fill=INK)
    a = math.sin(lt * math.pi * 3.0) * math.radians(95) * (1 - lt * 0.4)  # 좌우로 급히 감기
    cx, cy, r = 960 + math.sin(t * 30) * 6, 700, 330
    d.ellipse([P(cx - r), P(cy - r), P(cx + r), P(cy + r)], outline=INK, width=int(P(48)))
    for k in range(3):
        aa = a + k * 2 * math.pi / 3 + math.pi / 2
        d.line([(P(cx), P(cy)), (P(cx + math.cos(aa) * r), P(cy + math.sin(aa) * r))], fill=INK, width=int(P(36)))
    d.ellipse([P(cx - 70), P(cy - 70), P(cx + 70), P(cy + 70)], fill=(40, 40, 44))
    for side in (-1, 1):
        hx, hy = cx + math.cos(a - math.pi / 2 + side * 1.1) * r, cy + math.sin(a - math.pi / 2 + side * 1.1) * r
        d.ellipse([P(hx - 75), P(hy - 60), P(hx + 75), P(hy + 60)], fill=(40, 36, 32))  # 장갑
        d.polygon([(P(hx - 50), P(hy + 30)), (P(hx + 50), P(hy + 30)), (P(hx + side * 160 + 60), H), (P(hx + side * 160 - 60), H)], fill=JACKET)

def s08(d, lt, t):
    ground(d, 480)
    for x0, sc_, z in TREES:
        x = ((x0 * 900) % 2200) - 140
        tree(d, x, 480 + z * 200, 160 * sc_ * (0.6 + z), TREE if z > 0.4 else TREE2)
    d.polygon([(0, P(900)), (P(700), P(820)), (P(1100), P(1080)), (0, H)], fill=ROAD)  # 화면 왼쪽 아래로 끝나는 길
    q = ease(lt)
    deer(d, lerp(1350, 1720, q), lerp(760, 690, q), 120, t)
    sx = lerp(560, 1180, q); sy = lerp(900, 790, q) + math.sin(t * 9) * 10
    tilt = math.sin(t * 5) * 0.06 * (1 - q * 0.5) + math.radians(-6) * (1 - q)
    spray(d, sx - 170, sy - 10, t, n=34, spread=1.2, size=1.5, seed=8)
    suv_side(d, sx, sy, 380, tilt=tilt)
    snow(d, t, wind=-0.2, fall=0.35)

def s09(d, lt, t):
    d.rectangle([0, 0, W, H], fill=(104, 116, 126))
    push = lerp(560, 820, ease(lt))
    breath = (math.sin(t * 5) + 1) / 2
    face(d, 960 + math.sin(t * 21) * 5, 600 + (push - 560) * 0.1, push, mix("alarm", "grit", ease(lt * 3)), breath=breath)
    snow(d, t, wind=-0.4, fall=0.15, streak=30)
    windshield(d, t)

DRAW = [s01, s02, s03, s04, s05, s06, s07, s08, s09]

def overlay(d, i, t, lt):
    sid, kind, a, b, desc = SHOTS[i]
    d.rectangle([0, 0, W, BAR], fill=(0, 0, 0)); d.rectangle([0, H - BAR, W, H], fill=(0, 0, 0))
    d.text((P(40), P(28)), f"{sid} · {kind}", font=F_MID, fill=WHITE)
    d.text((W - P(470), P(28)), f"PREVIS  {t:05.2f}s / {TOTAL:.0f}s", font=F_MID, fill=(230, 200, 80))
    d.text((P(40), H - BAR + P(30)), desc, font=F_SMALL, fill=WHITE)
    d.rectangle([0, BAR - P(6), W * t / TOTAL, BAR], fill=(230, 200, 80))

def main():
    frames = int(TOTAL * FPS)
    out = HERE / ("previs_fast.mp4" if FAST else "previs.mp4")
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", str(out)]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    mids = {}
    for f in range(frames):
        t = f / FPS
        i = next(k for k, s in enumerate(SHOTS) if s[2] <= t < s[3] or k == len(SHOTS) - 1)
        if i == 5 and SHOTS[5][2] <= t and f == int(SHOTS[5][2] * FPS):
            TRACK.clear()
        lt = (t - SHOTS[i][2]) / (SHOTS[i][3] - SHOTS[i][2])
        im = Image.new("RGB", (W, H), SKY); d = ImageDraw.Draw(im)
        DRAW[i](d, lt, t)
        if t > TOTAL - 0.6:  # 끝 페이드
            im = Image.blend(im, Image.new("RGB", (W, H), (0, 0, 0)), (t - (TOTAL - 0.6)) / 0.6); d = ImageDraw.Draw(im)
        overlay(d, i, t, lt)
        if abs(lt - (0.75 if i in (3, 4, 5) else 0.5)) < 0.5 / FPS / (SHOTS[i][3] - SHOTS[i][2]) * 1.01 and i not in mids:
            mids[i] = im.copy()
        ff.stdin.write(im.tobytes())
    ff.stdin.close(); ff.wait()
    # 콘티 한 장 (3×3)
    tw, th = 640, 360
    sheet = Image.new("RGB", (tw * 3, th * 3 + 60 * 3), (20, 20, 22)); sd = ImageDraw.Draw(sheet)
    f2 = ImageFont.truetype(FONT_FILES[0], 24, index=1) if Path(FONT_FILES[0]).exists() else F_SMALL
    for i in range(len(SHOTS)):
        im = mids.get(i)
        x, y = (i % 3) * tw, (i // 3) * (th + 60)
        if im:
            sheet.paste(im.resize((tw, th)), (x, y))
        sid, kind, a, b, desc = SHOTS[i]
        sd.text((x + 12, y + th + 6), f"{sid} {a:.0f}–{b:.0f}s  {kind}", font=f2, fill=(230, 200, 80))
        sd.text((x + 12, y + th + 32), desc[:34], font=ImageFont.truetype(FONT_FILES[0], 18, index=1) if Path(FONT_FILES[0]).exists() else F_SMALL, fill=WHITE)
    sheet.save(HERE / ("storyboard_fast.png" if FAST else "storyboard.png"))
    print("완료:", out)

if __name__ == "__main__":
    main()
