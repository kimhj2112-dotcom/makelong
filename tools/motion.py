"""모션그래픽 → ASS(벡터 자막) 이벤트. ffmpeg(libass)가 그리므로 프레임을 하나씩 그리지 않고도 10분 영상을 금방 만든다.

장면의 graphic 하나가 build() 로 들어와 움직이는 글자·도형이 된다. 종류와 필드는 docs/VIDEO_SCHEMA.md.
좌표는 1920×1080. 그래픽은 y 90~850, 자막은 y 930~1030.
"""
import os
import math
import random
import re
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

W, H = 1920, 1080
CX = W // 2
WIN = Path("C:/Windows/Fonts")
FONTS = {  # ASS 글꼴 이름, 파일
    "sans": ("Noto Sans KR", "NotoSansKR-Bold.ttf", 1),
    "serif": ("NanumMyeongjo ExtraBold", "NanumMyeongjoExtraBold.ttf", 0),
}
STYLES = {
    "neon": {"bg": ("0x24104f", "0x6a1b7d", "0x183070"), "font": "sans", "enter": "pop", "trans": "wipe", "panel": "120B24", "eq": "saturation=1.15:brightness=-0.06"},
    "glitch": {"bg": ("0x080b14", "0x24124a", "0x0a3527"), "font": "sans", "enter": "glitch", "trans": "cut", "panel": "05060B", "eq": "saturation=0.75:contrast=1.15:brightness=-0.08"},
    "kinetic": {"bg": ("0x2c1a36", "0x702a18", "0x1c2f58"), "font": "sans", "enter": "slam", "trans": "block", "panel": "111118", "eq": "saturation=1.1:contrast=1.08:brightness=-0.06"},
    "cinema": {"bg": ("0x33231a", "0x5a3522", "0x17151a"), "font": "serif", "enter": "fadeup", "trans": "fade", "panel": "0E0B09", "eq": "saturation=0.85:contrast=1.06:brightness=-0.07"},
    "blueprint": {"bg": ("0x10306e", "0x175096", "0x0a1c4c"), "font": "sans", "enter": "slide", "trans": "slide", "panel": "071736", "eq": "saturation=0.7:brightness=-0.07"},
}
# variant.motion_custom — MotionZip 링크를 참조할 때 기본 스타일 위에 덮어쓰는 값 (지시서 Z 단계)
ENTERS = ("pop", "slam", "slide", "glitch", "fadeup")
TRANSITIONS = ("wipe", "slide", "block", "cut", "fade")
EFFECTS = ("none", "particles", "grid", "scan", "shapes", "rays")
HEX = re.compile(r"#[0-9a-fA-F]{6}")
MAX_BG_LUM = 110  # 글자가 흰색이라 배경은 이보다 어두워야 읽힌다


def lum(c):
    c = c.lstrip("#")
    return (int(c[0:2], 16) * 299 + int(c[2:4], 16) * 587 + int(c[4:6], 16) * 114) / 1000


def custom_problems(variant):
    """motion_custom 검사 (check.py)."""
    c = variant.get("motion_custom")
    if c is None:
        return []
    if not isinstance(c, dict):
        return ["variant.motion_custom 은 {} 형식이어야 합니다"]
    bad = [f"variant.motion_custom 에 없는 칸: {k}" for k in c if k not in ("bg", "panel", "font", "enter", "trans", "effect")]
    dark = lambda x: isinstance(x, str) and HEX.fullmatch(x) and lum(x) <= MAX_BG_LUM  # noqa: E731
    if "bg" in c and not (isinstance(c["bg"], list) and len(c["bg"]) == 3 and all(dark(x) for x in c["bg"])):
        bad.append(f"variant.motion_custom.bg 는 어두운 색 #rrggbb 3개여야 합니다 (밝기 {MAX_BG_LUM} 이하 — 흰 글자가 읽히게)")
    if "panel" in c and not dark(c["panel"]):
        bad.append("variant.motion_custom.panel 은 어두운 색 #rrggbb 여야 합니다")
    for k, ok in (("font", tuple(FONTS)), ("enter", ENTERS), ("trans", TRANSITIONS), ("effect", EFFECTS)):
        if k in c and c[k] not in ok:
            bad.append(f"variant.motion_custom.{k} 는 {' · '.join(ok)} 중 하나입니다")
    return bad


def scene_variant(variant, scene):
    """장면의 motion(enter · trans · effect)을 이 장면에만 덮어쓴다."""
    m = scene.get("motion")
    return {**variant, "motion_custom": {**(variant.get("motion_custom") or {}), **m}} if m and not scene_motion_problems(m) else variant


def scene_motion_problems(m):
    if not isinstance(m, dict) or any(k not in ("enter", "trans", "effect") for k in m):
        return ["motion 에는 enter · trans · effect 만 넣습니다"]
    return [x.replace("variant.motion_custom", "motion") for x in custom_problems({"motion_custom": m})]


def style_of(variant):
    """기본 스타일 + motion_custom. 잘못된 custom 은 통째로 무시한다."""
    st = dict(STYLES.get(variant.get("motion"), STYLES["neon"]))
    c = variant.get("motion_custom")
    if c and not custom_problems(variant):
        st.update({k: c[k] for k in ("font", "enter", "trans", "effect") if k in c})
        if "bg" in c:
            st["bg"] = tuple("0x" + x.lstrip("#") for x in c["bg"])
        if "panel" in c:
            st["panel"] = c["panel"].lstrip("#")
    return st


WHITE, YELLOW, SOFT = "FFFFFF", "FFD84D", "C9CBD6"


def col(rgb):
    rgb = rgb.lstrip("#")
    return f"&H{rgb[4:6]}{rgb[2:4]}{rgb[0:2]}&".upper()


def ink(bg):
    """배경색 위에서 읽히는 글자색."""
    c = bg.lstrip("#")
    lum = (int(c[0:2], 16) * 299 + int(c[2:4], 16) * 587 + int(c[4:6], 16) * 114) / 1000
    return "15151C" if lum > 150 else WHITE


def ts(x):
    cs = max(0, int(round(x * 100)))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


# 리눅스: 윈도우 글꼴 폴더가 없으니 시스템 Noto CJK (ttc 안의 KR 번호)
LINUX_FONTS = {"sans": ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 1),
               "serif": ("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", 1)}


@lru_cache(None)
def _font(name, size):
    if os.name != "nt" and not (WIN / FONTS[name][1]).is_file():
        path, index = LINUX_FONTS[name]
        return ImageFont.truetype(path, size, index=index)
    return ImageFont.truetype(str(WIN / FONTS[name][1]), size)


@lru_cache(None)
def _ratio(name):
    """ASS 글자 크기는 글줄 높이 기준 → em 크기로 환산하는 비율."""
    a, d = _font(name, 1000).getmetrics()
    return (a + d) / 1000


def clean(t):
    return re.sub(r"[{}\\]", "", str(t)).replace("\n", " ").strip()


class Scene:
    def __init__(self, dur, variant):
        self.d = dur
        self.v = variant
        self.st = style_of(variant)
        self.f = self.st["font"]
        self.a1, self.a2 = variant.get("accent", "#ff3d6e"), variant.get("accent2", "#7c5cff")
        self.ev = []
        self.x0, self.x1 = 200, 1720  # 그래픽이 쓰는 가로 영역 — 강사가 옆에 서면 왼쪽으로 좁아진다

    # ── 기본 도형 ──
    def add(self, layer, t0, t1, text):
        t1 = min(t1, self.d)
        if t1 > t0:
            self.ev.append(f"Dialogue: {layer},{ts(t0)},{ts(t1)},D,,0,0,0,,{text}")

    def width(self, text, size, f=None):
        return _font(f or self.f, int(size)).getlength(text)

    def wrap(self, text, size, max_w, f=None):
        lines, cur = [], ""
        for w in clean(text).split():
            t = f"{cur} {w}".strip()
            if cur and self.width(t, size, f) > max_w:
                lines.append(cur)
                cur = w
            else:
                cur = t
        return [*lines, cur] if cur else lines

    def fit(self, text, sizes, max_w, max_lines=2):
        for s in sizes:
            lines = self.wrap(text, s, max_w)
            if len(lines) <= max_lines and all(self.width(x, s) <= max_w for x in lines):
                return s, lines
        s = sizes[-1]
        return s, self.wrap(text, s, max_w)

    def _base(self, size, color, an, f=None, bord=0, shad=0, spacing=0):
        name, _, bold = FONTS[f or self.f]
        return (f"\\an{an}\\fn{name}\\b{bold}\\fs{size * _ratio(f or self.f):.1f}\\1c{col(color)}\\3c&H000000&\\bord{bord}\\shad{shad}"
                f"\\4c&H000000&\\4a&H60&\\fsp{spacing}")

    def text(self, x, y, text, size, color=WHITE, an=5, t0=0.0, t1=None, enter=None, hl=None, layer=5, bord=0, shad=3, f=None):
        """움직이며 등장하는 글자. hl = 강조색으로 칠할 단어."""
        text = clean(text)
        if not text:
            return
        t1 = self.d if t1 is None else t1
        enter = enter or self.st["enter"]
        if hl and clean(hl) in text:
            h = clean(hl)
            text = text.replace(h, f"{{\\1c{col(YELLOW)}}}{h}{{\\1c{col(color)}}}", 1)
        b = self._base(size, color, an, f, bord, shad)
        pos = f"\\pos({x:.0f},{y:.0f})"
        if enter == "pop":
            fx = pos + "\\fscx55\\fscy55\\fad(90,180)\\t(0,200,0.5,\\fscx108\\fscy108)\\t(200,320,\\fscx100\\fscy100)"
        elif enter == "slam":
            fx = pos + "\\fscx190\\fscy190\\blur12\\fad(60,120)\\t(0,170,0.6,\\fscx97\\fscy97\\blur0)\\t(170,260,\\fscx100\\fscy100)"
        elif enter == "slide":
            fx = f"\\move({x - 170:.0f},{y:.0f},{x:.0f},{y:.0f},0,320)\\fad(180,160)"
        elif enter == "glitch":
            for dx, c in ((-14, "FF2BD6"), (14, "00E5FF")):
                self.add(layer, t0, min(t1, t0 + 0.28), "{" + self._base(size, c, an, f) + f"\\move({x + dx},{y:.0f},{x - dx},{y:.0f},0,240)\\alpha&H50&" + "}" + re.sub(r"\{.*?\}", "", text))
            fx = pos + "\\fad(40,60)\\fax0.25\\t(0,120,\\fax-0.12)\\t(120,220,\\fax0)"
        elif enter == "none":
            fx = pos
        else:
            fx = f"\\move({x:.0f},{y + 36:.0f},{x:.0f},{y:.0f},0,620)\\fad(520,300)"
        self.add(layer, t0, t1, "{" + b + fx + "}" + text)

    def lines(self, x, y, lines, size, gap=1.22, stagger=0.14, t0=0.0, **kw):
        """가운데 y 기준으로 여러 줄."""
        top = y - (len(lines) - 1) * size * gap / 2
        for i, ln in enumerate(lines):
            self.text(x, top + i * size * gap, ln, size, t0=t0 + i * stagger, **kw)

    def shape(self, path, color, t0, t1=None, alpha=0, layer=3, fx="\\fad(200,160)", x=0, y=0, blur=0):
        t1 = self.d if t1 is None else t1
        pos = "" if "\\move" in fx else f"\\pos({x:.0f},{y:.0f})"
        self.add(layer, t0, t1, f"{{\\an7{pos}\\bord0\\shad0\\blur{blur}\\1c{col(color)}\\1a&H{alpha:02X}&{fx}\\p1}}{path}")

    @staticmethod
    def rrect(x, y, w, h, r=0):
        r = min(r, w / 2, h / 2)
        if r < 1:
            return f"m {x:.0f} {y:.0f} l {x + w:.0f} {y:.0f} {x + w:.0f} {y + h:.0f} {x:.0f} {y + h:.0f}"
        k = r * 0.45
        return (f"m {x + r:.0f} {y:.0f} l {x + w - r:.0f} {y:.0f} b {x + w - k:.0f} {y:.0f} {x + w:.0f} {y + k:.0f} {x + w:.0f} {y + r:.0f} "
                f"l {x + w:.0f} {y + h - r:.0f} b {x + w:.0f} {y + h - k:.0f} {x + w - k:.0f} {y + h:.0f} {x + w - r:.0f} {y + h:.0f} "
                f"l {x + r:.0f} {y + h:.0f} b {x + k:.0f} {y + h:.0f} {x:.0f} {y + h - k:.0f} {x:.0f} {y + h - r:.0f} "
                f"l {x:.0f} {y + r:.0f} b {x:.0f} {y + k:.0f} {x + k:.0f} {y:.0f} {x + r:.0f} {y:.0f}")

    def grow(self, x, y, w, h, color, t0, axis="x", dur=0.7, r=0, alpha=0, layer=4):
        """한쪽 끝에서 자라나는 막대 (사각 클립 애니메이션)."""
        a = f"{x:.0f},{y + h:.0f},{x + w:.0f},{y + h:.0f}" if axis == "y" else f"{x:.0f},{y:.0f},{x:.0f},{y + h:.0f}"
        b = f"{x:.0f},{y:.0f},{x + w:.0f},{y + h:.0f}"
        self.shape(self.rrect(x, y, w, h, r), color, t0, alpha=alpha, layer=layer,
                   fx=f"\\fad(0,160)\\clip({a})\\t(0,{dur * 1000:.0f},0.45,\\clip({b}))")

    def panel(self, x, y, w, h, t0=0.0):
        self.shape(self.rrect(x, y, w, h, 34), self.st["panel"], t0, alpha=0x38, layer=1, fx="\\fad(260,200)")
        self.grow(x + 34, y, 180, 8, self.a1, t0 + 0.15, dur=0.5, layer=2)

    def count(self, x, y, text, size, t0, dur=1.2, color=WHITE, an=5, layer=6):
        """글자 속 첫 숫자가 0부터 올라간다."""
        text = clean(text)
        m = re.search(r"\d[\d,]*(?:\.\d+)?", text)
        if not m or re.search(r"\d:\d", text):  # 시각(1:30)은 세지 않는다
            return self.text(x, y, text, size, color, an, t0, layer=layer)
        raw = m[0]
        val, dec = float(raw.replace(",", "")), len(raw.split(".")[1]) if "." in raw else 0
        n = 24
        b = self._base(size, color, an, None, 0, 4 if color == WHITE else 0)
        for k in range(n):
            p = 1 - (1 - k / n) ** 3
            s = f"{val * p:,.{dec}f}" if "," in raw else f"{val * p:.{dec}f}"
            self.add(layer, t0 + dur * k / n, t0 + dur * (k + 1) / n, f"{{{b}\\pos({x:.0f},{y:.0f})}}{text[:m.start()]}{s}{text[m.end():]}")
        self.add(layer, t0 + dur, self.d, f"{{{b}\\pos({x:.0f},{y:.0f})\\fad(0,180)\\fscx114\\fscy114\\t(0,200,\\fscx100\\fscy100)}}{text}")

    def spread(self, n, start=0.5, end=0.72):
        """n개 항목이 말하는 동안 차례로 나오게."""
        span = min(max(0.35 * n, self.d * end - start), max(0.5, self.d * 0.85 - start - 0.4))
        return [start + span * i / max(1, n) for i in range(n)]


def num(x):
    m = re.search(r"-?\d[\d,]*(?:\.\d+)?", str(x))
    return float(m[0].replace(",", "")) if m else 0.0


# ───────────── 그래픽 종류 ─────────────
def g_title(s, g):
    size, ln = s.fit(g["text"], [150, 130, 112, 96], 1560)
    y = 470
    s.shape(s.rrect(0, 0, W, H), "000000", 0, alpha=0x8C, layer=0)
    if g.get("kicker"):
        k = clean(g["kicker"])
        w = s.width(k, 40) + 64
        ky = y - len(ln) * size * 0.62 - 90
        s.grow(CX - w / 2, ky - 36, w, 72, s.a1, 0.05, dur=0.35, r=36)
        s.text(CX, ky, k, 40, ink(s.a1), t0=0.25, shad=0, layer=6, enter="none")
    s.lines(CX, y, ln, size, t0=0.35, stagger=0.22, hl=g.get("keyword"))
    by = y + len(ln) * size * 0.62 + 46
    s.grow(CX - 160, by, 320, 10, s.a2, 0.9, dur=0.6)
    if g.get("sub"):
        s.text(CX, by + 74, g["sub"], 48, SOFT, t0=1.2)


def g_chapter(s, g):
    s.grow(150, 330, 14, 330, s.a1, 0.05, "y", 0.6)
    s.shape(s.rrect(0, 250, W, 490), s.st["panel"], 0, alpha=0x58, layer=0)
    s.text(215, 400, g.get("no", ""), 84, s.a1, an=4, t0=0.2)
    size, ln = s.fit(g["text"], [116, 100, 86], 1200)
    s.lines(215, 560, ln, size, t0=0.4, an=4, hl=g.get("keyword"))


def g_lower(s, g):
    t = clean(g["text"])
    room = min(1500, s.x1 - 110)  # 강사가 옆에 서 있으면 좁아진다
    size = next((x for x in (62, 54, 46, 40) if s.width(t, x) + 110 <= room), 36)
    w = min(room, s.width(t, size) + 110)
    s.shape(s.rrect(110, 745, w, 112), s.st["panel"], 0.25, alpha=0x28, layer=1)
    s.grow(110, 745, 12, 112, s.a1, 0.2, "y", 0.4)
    s.text(156, 801, t, size, an=4, t0=0.4, hl=g.get("keyword"))


def g_counter(s, g):
    s.panel(360, 190, 1200, 600)
    v = clean(g["value"])
    size = next((x for x in (270, 220, 180, 140, 110) if s.width(v, x) < 1060), 90)
    s.count(CX, 440, v, size, 0.3, color=WHITE)
    s.grow(CX - 250, 602, 500, 10, s.a1, 0.8, dur=0.8)
    size, ln = s.fit(g.get("label", ""), [58, 50, 44], 1080)
    s.lines(CX, 680, ln, size, t0=0.9, color=SOFT, hl=g.get("keyword"))


def _head(s, g, y=175):
    if g.get("title"):
        size, ln = s.fit(g["title"], [66, 58, 50], 1400, 1)
        s.text(270, y + 45, ln[0] if ln else "", size, an=4, t0=0.2, hl=g.get("keyword"))


def g_bars(s, g):
    items = g["items"][:6]
    s.panel(200, 130, 1520, 730)
    _head(s, g)
    top = max(abs(num(i["value"])) for i in items) or 1
    row = min(120, 540 / len(items))
    best = max(items, key=lambda i: num(i["value"]))
    for k, (it, t) in enumerate(zip(items, s.spread(len(items), 0.5, 0.45))):
        y = 290 + k * row
        size = next((x for x in (44, 38, 32, 26) if s.width(clean(it["label"]), x) <= 330), 24)
        s.text(270, y + row / 2, it["label"], size, SOFT, an=4, t0=t, shad=0)
        w = max(14, 780 * abs(num(it["value"])) / top)
        s.grow(630, y + row * 0.18, w, row * 0.64, s.a1 if it is best else s.a2, t + 0.1, r=14, alpha=0 if it is best else 0x40)
        s.count(630 + w + 24, y + row / 2, f"{it['value']}{g.get('unit', '')}", 46, t + 0.15, 0.7, an=4)


def g_line(s, g):
    pts = g["points"][:10]
    s.panel(200, 130, 1520, 730)
    _head(s, g)
    vals = [num(p["value"]) for p in pts]
    lo, hi = min(0, *vals), max(vals) or 1
    x0, x1, y0, y1 = 320, 1560, 330, 740
    P = [(x0 + (x1 - x0) * i / max(1, len(pts) - 1), y1 - (y1 - y0) * (v - lo) / ((hi - lo) or 1)) for i, v in enumerate(vals)]
    s.shape(s.rrect(x0 - 30, y1 + 8, x1 - x0 + 60, 3), SOFT, 0.2, alpha=0x80)
    dur = min(3.0, s.d * 0.5)
    anim = f"\\fad(0,160)\\clip({x0 - 20},0,{x0 - 20},{H})\\t(0,{dur * 1000:.0f},\\clip({x0 - 20},0,{x1 + 40},{H}))"
    area = f"m {P[0][0]:.0f} {y1} l " + " ".join(f"{x:.0f} {y:.0f}" for x, y in P) + f" {P[-1][0]:.0f} {y1}"
    s.shape(area, s.a1, 0.5, alpha=0xB8, fx=anim)
    for (ax, ay), (bx, by) in zip(P, P[1:]):  # 굵은 선 = 얇은 사각형
        L = math.hypot(bx - ax, by - ay) or 1
        nx, ny = -(by - ay) / L * 5, (bx - ax) / L * 5
        s.shape(f"m {ax + nx:.0f} {ay + ny:.0f} l {bx + nx:.0f} {by + ny:.0f} {bx - nx:.0f} {by - ny:.0f} {ax - nx:.0f} {ay - ny:.0f}", s.a1, 0.5, layer=4, fx=anim)
    for i, ((x, y), p) in enumerate(zip(P, pts)):
        t = 0.5 + dur * i / max(1, len(pts) - 1)
        s.shape(s.rrect(x - 11, y - 11, 22, 22, 11), WHITE, t, layer=5)
        s.text(x, y1 + 52, p["label"], 34, SOFT, t0=t, shad=0)
        if i in (0, len(pts) - 1) or vals[i] == hi:
            s.text(x, y - 48, f"{p['value']}{g.get('unit', '')}", 48, YELLOW if i == len(pts) - 1 else WHITE, t0=t, enter="pop")


def g_ring(s, g):
    pct = max(0, min(100, num(g["value"])))
    s.panel(260, 150, 1400, 690)
    cx, cy, R, r = 600, 495, 250, 192

    def arc(p):
        n = max(2, int(p * 72))
        ang = [-math.pi / 2 + 2 * math.pi * p * k / n for k in range(n + 1)]
        o = [f"{cx + R * math.cos(a):.0f} {cy + R * math.sin(a):.0f}" for a in ang]
        i = [f"{cx + r * math.cos(a):.0f} {cy + r * math.sin(a):.0f}" for a in reversed(ang)]
        return f"m {o[0]} l " + " ".join(o[1:] + i)

    s.shape(arc(0.9999), WHITE, 0.1, alpha=0xD8)
    n, dur = 30, 1.2
    for k in range(1, n):
        s.shape(arc(pct / 100 * (1 - (1 - k / n) ** 3)), s.a1, 0.3 + dur * (k - 1) / n, 0.3 + dur * k / n, layer=4, fx="")
    s.shape(arc(pct / 100), s.a1, 0.3 + dur * (n - 1) / n, layer=4, fx="\\fad(0,160)")
    s.count(cx, cy, f"{g['value']}{'' if '%' in str(g['value']) else '%'}", 120, 0.3)
    size, ln = s.fit(g.get("label", ""), [74, 64, 54, 46], 620, 4)
    s.lines(930, cy, ln, size, t0=0.8, an=4, hl=g.get("keyword"))


def g_versus(s, g):
    for k, (side, c) in enumerate(((g["a"], s.a1), (g["b"], s.a2))):
        x = 170 + k * 830
        d = -500 if k == 0 else 500
        s.shape(s.rrect(0, 0, 750, 600, 40), c, 0.05, alpha=0x28, layer=2, fx=f"\\move({x + d},190,{x},190,0,380)\\fad(150,160)")
        name = side["name"]
        size, ln = s.fit(name, [72, 62, 52], 640)
        s.lines(x + 375, 330, ln, size, t0=0.45 + k * 0.2, color=ink(c), shad=0)
        v = clean(side.get("value", ""))
        size, ln = s.fit(v, [130, 104, 84, 66, 52], 640, 3)
        (s.count(x + 375, 570, v, size, 0.8 + k * 0.4, color=ink(c)) if len(ln) == 1 else s.lines(x + 375, 570, ln, size, t0=0.8 + k * 0.4, color=ink(c), shad=0))
    s.shape(s.rrect(CX - 75, 415, 150, 150, 75), "101018", 0.6, layer=6)
    s.text(CX, 490, "VS", 72, YELLOW, t0=0.65, enter="slam", layer=7)


def g_list(s, g):
    items = [clean(i if isinstance(i, str) else i.get("text", "")) for i in g["items"]][:5]
    s.panel(200, 130, 1520, 730)
    _head(s, g)
    row = min(125, 550 / len(items))
    for k, (it, t) in enumerate(zip(items, s.spread(len(items)))):
        y = 290 + (k + 0.5) * row
        s.shape(s.rrect(270, y - 36, 72, 72, 20), s.a1 if k % 2 == 0 else s.a2, t, layer=3)
        s.text(306, y, str(k + 1), 44, ink(s.a1 if k % 2 == 0 else s.a2), t0=t, shad=0, enter="none")
        size, ln = s.fit(it, [56, 48, 40, 34], 1280, 1)
        s.text(380, y, " ".join(ln), size, an=4, t0=t + 0.08, hl=g.get("keyword"))


def g_timeline(s, g):
    items = g["items"][:5]
    s.panel(120, 170, 1680, 660)
    _head(s, g, 205)
    n = len(items)
    x0, step = 120 + 1680 / n / 2, 1680 / n
    ts_ = s.spread(n)
    s.grow(x0, 487, step * (n - 1) + 2, 6, SOFT, 0.3, dur=max(0.8, ts_[-1]), alpha=0x50)
    for k, (it, t) in enumerate(zip(items, ts_)):
        x = x0 + k * step
        s.shape(s.rrect(x - 20, 470, 40, 40, 20), s.a1, t, layer=5)
        s.text(x, 405, it["when"], 60 if n < 5 else 50, YELLOW, t0=t)
        size, ln = s.fit(it["text"], [42, 36, 32], step - 50, 3)
        s.lines(x, 630, ln, size, t0=t + 0.12)


def g_flow(s, g):
    steps = [clean(i if isinstance(i, str) else i.get("text", "")) for i in g["steps"]][:4]
    _n = len(steps)
    s.shape(s.rrect(0, 0, W, H), "000000", 0, alpha=0x90, layer=0)
    _head(s, g, 190)
    gap = 70
    w = (1680 - gap * (_n - 1)) / _n
    for k, (it, t) in enumerate(zip(steps, s.spread(_n))):
        x = 120 + k * (w + gap)
        s.shape(s.rrect(0, 0, w, 330, 30), s.a1 if k == _n - 1 else s.st["panel"], t, alpha=0x18, layer=2,
                fx=f"\\move({x:.0f},410,{x:.0f},360,0,300)\\fad(160,160)")
        fg = ink(s.a1) if k == _n - 1 else WHITE
        s.text(x + w / 2, 425, f"{k + 1:02d}", 40, fg if k == _n - 1 else YELLOW, t0=t + 0.1, shad=0)
        size, ln = s.fit(it, [54, 46, 40, 34], w - 50, 4)
        s.lines(x + w / 2, 550, ln, size, t0=t + 0.15, color=fg, shad=0)
        if k < _n - 1:
            ax = x + w + 14
            s.shape(f"m {ax:.0f} 500 l {ax + 42:.0f} 525 {ax:.0f} 550", YELLOW, t + 0.4, layer=4)


def g_quote(s, g):
    s.shape(s.rrect(0, 0, W, H), "000000", 0, alpha=0x78, layer=0)
    s.text(CX, 270, "“", 260, s.a1, t0=0.05, f="serif")
    size, ln = s.fit(g["text"], [92, 80, 68, 58], 1440, 3)
    s.lines(CX, 490, ln, size, t0=0.3, stagger=0.5, f="serif" if s.f == "serif" else None, hl=g.get("keyword"))
    if g.get("by"):
        s.text(CX, 490 + len(ln) * size * 0.65 + 80, "— " + clean(g["by"]), 44, SOFT, t0=1.0)


def g_subscribe(s, g):
    s.shape(s.rrect(0, 0, W, H), "000000", 0, alpha=0x70, layer=0)
    size, ln = s.fit(g.get("text", "다음 이야기에서 만나요"), [104, 90, 76], 1500)
    s.lines(CX, 380, ln, size, t0=0.2, hl=g.get("keyword"))
    s.shape(s.rrect(CX - 210, 570, 420, 130, 65), "FF0033", 0.9, layer=4)
    s.text(CX, 635, "구독", 66, t0=0.95, enter="pop", shad=0)
    for k in range(3):  # 눌러 달라는 물결
        t = 1.8 + k * 1.1
        s.add(3, t, t + 0.9, f"{{\\an5\\pos({CX},635)\\bord6\\shad0\\1a&HFF&\\3c{col(WHITE)}\\3a&H40&\\t(0,900,\\fscx125\\fscy150\\3a&HFF&)\\p1}}" + s.rrect(0, 0, 420, 130, 65))


def g_prompt(s, g):
    """프롬프트 카드 — 강사가 설명하는 프롬프트가 한 글자씩 쳐지고, 있으면 결과가 이어서 나온다."""
    x0, w = s.x0, s.x1 - s.x0
    has_res = bool(clean(g.get("result", "")))
    body = clean(g.get("text", ""))
    box_h = (520 if has_res else 690) - 86 - 60
    size, ln = 46, []
    for size in (46, 42, 38, 34, 30, 27):  # 본문이 들어가는 가장 큰 글자
        ln = s.wrap(body, size, w - 110, "sans")
        if len(ln) * size * 1.45 <= box_h:
            break
    h = max(300, 86 + 60 + len(ln) * size * 1.45)
    total = h + (244 if has_res else 0)
    top = max(110, (900 - total) / 2)  # 자막 위 공간의 가운데
    s.shape(s.rrect(x0, top, w, h, 30), "0B0C12", 0, alpha=0x30, layer=1, fx="\\fad(220,200)")
    s.shape(s.rrect(x0, top, w, 86, 30), s.st["panel"], 0, alpha=0x10, layer=2, fx="\\fad(220,200)")
    for k, c in enumerate(("FF5F57", "FEBC2E", "28C840")):  # 창 단추 셋
        s.shape(s.rrect(x0 + 34 + k * 34, top + 32, 22, 22, 11), c, 0.1, layer=3)
    chip = clean(g.get("tool") or "PROMPT")
    cw = s.width(chip, 30) + 44
    s.shape(s.rrect(x0 + 150, top + 22, cw, 44, 22), s.a1, 0.15, layer=3)
    s.text(x0 + 150 + cw / 2, top + 44, chip, 30, ink(s.a1), t0=0.2, shad=0, enter="none", layer=4)
    if g.get("title"):
        tsz, tl = s.fit(g["title"], [40, 34, 30], w - cw - 230, 1)
        s.text(x0 + 150 + cw + 26, top + 44, tl[0] if tl else "", tsz, SOFT, an=4, t0=0.25, shad=0, enter="none", layer=4)
    # 본문: 줄 위치를 먼저 정하고 앞에서부터 글자를 늘려 간다 (타자 효과)
    gap = size * 1.45
    y0 = top + 86 + 36
    total = sum(len(x) for x in ln) or 1
    t0, dur = 0.45, min(max(1.2, total * 0.04), max(1.2, s.d * 0.55))
    steps = min(total, 48)
    base = s._base(size, WHITE, 7, "sans", 0, 0)
    for k in range(1, steps + 1):
        n = round(total * k / steps)
        a, b = t0 + dur * (k - 1) / steps, t0 + dur * k / steps
        left, last = n, 0
        for i, line in enumerate(ln):
            if left <= 0:
                break
            part = line[:left]
            left -= len(line)
            last = i
            s.add(5, a, b, "{" + base + f"\\pos({x0 + 55},{y0 + i * gap:.0f})" + "}" + part + (f"{{\\1c{col(s.a1)}}}|" if left <= 0 else ""))
    end = t0 + dur
    for i, line in enumerate(ln):  # 다 친 뒤 — 강조 단어는 노랗게
        txt = line.replace(clean(g["keyword"]), f"{{\\1c{col(YELLOW)}}}{clean(g['keyword'])}{{\\1c&HFFFFFF&}}", 1) if g.get("keyword") and clean(g["keyword"]) in line else line
        s.add(5, end, s.d, "{" + base + f"\\pos({x0 + 55},{y0 + i * gap:.0f})" + "}" + txt)
    for k in range(int((s.d - end) / 1.0)):  # 깜빡이는 커서
        cx = x0 + 55 + s.width(ln[-1] if ln else "", size, "sans") + 6
        s.add(6, end + k + 0.5, end + k + 1.0, "{" + base + f"\\pos({cx:.0f},{y0 + (len(ln) - 1) * gap:.0f})\\1c{col(s.a1)}" + "}|")
    if has_res:
        ry = top + h + 34
        rt = end + 0.5
        s.shape(f"m {x0 + 60} {ry - 22} l {x0 + 96} {ry + 14} {x0 + 132} {ry - 22}", YELLOW, rt, layer=4)
        s.shape(s.rrect(x0, ry + 30, w, 180, 26), s.a2, rt, alpha=0x30, layer=1, fx="\\fad(200,160)")
        s.text(x0 + 40, ry + 70, clean(g.get("result_label") or "결과"), 32, YELLOW, an=4, t0=rt + 0.1, shad=0)
        size, rl = s.fit(g["result"], [46, 40, 34], w - 80, 2)
        s.lines(x0 + 40, ry + 140, rl, size, t0=rt + 0.25, an=4, stagger=0.2)


def g_board(s, g):
    """강의 칠판 — 제목 + 말하는 동안 차례로 나오는 요점 (강사 옆 영역)."""
    items = [clean(i if isinstance(i, str) else i.get("text", "")) for i in g.get("items", [])][:5]
    x0, w = s.x0, s.x1 - s.x0
    size, ln = s.fit(g.get("title", ""), [68, 60, 52, 44], w - 120, 2)
    head = len(ln) * size * 1.22 + 60
    ph = min(700, max(320, head + 70 + len(items) * 110 + 30))
    top = max(110, (900 - ph) / 2)
    s.shape(s.rrect(x0, top, w, ph, 30), "14301F" if s.st["font"] == "serif" else "0F2A22", 0, alpha=0x20, layer=1, fx="\\fad(240,200)")
    s.shape(s.rrect(x0 + 18, top + 18, w - 36, ph - 36, 22), "FFFFFF", 0, alpha=0xEE, layer=2, fx="\\fad(240,200)")
    ty = top + 50 + size * 0.6 + (len(ln) - 1) * size * 0.61
    s.lines(x0 + 60, ty, ln, size, t0=0.2, an=4, hl=g.get("keyword"))
    s.grow(x0 + 60, ty + len(ln) * size * 0.62 + 10, 220, 8, s.a1, 0.5, dur=0.5)
    if not items:
        return
    start = ty + len(ln) * size * 0.62 + 50
    row = min(110, (top + ph - 40 - start) / len(items))
    for k, (it, t) in enumerate(zip(items, s.spread(len(items)))):
        y = start + (k + 0.5) * row
        s.shape(s.rrect(x0 + 64, y - 11, 22, 22, 11), s.a1 if k % 2 == 0 else s.a2, t, layer=4)
        size, il = s.fit(it, [50, 44, 38, 32], w - 190, 1)
        s.text(x0 + 110, y, " ".join(il), size, an=4, t0=t + 0.05, hl=g.get("keyword"))


GRAPHICS = {  # 종류 → (함수, 꼭 있어야 하는 필드)
    "title": (g_title, ["text"]), "chapter": (g_chapter, ["text"]), "lower": (g_lower, ["text"]),
    "counter": (g_counter, ["value"]), "bars": (g_bars, ["items"]), "line": (g_line, ["points"]), "ring": (g_ring, ["value"]),
    "versus": (g_versus, ["a", "b"]), "list": (g_list, ["items"]), "timeline": (g_timeline, ["items"]),
    "flow": (g_flow, ["steps"]), "quote": (g_quote, ["text"]), "subscribe": (g_subscribe, []),
    "prompt": (g_prompt, ["text"]), "board": (g_board, ["title"]),
}
# 강사가 옆에 서 있는(stage · full) 장면에 같이 쓸 수 있는 그래픽 — 나머지는 화면을 다 쓰므로 강사를 작은 화면(pip)으로
BESIDE_PRESENTER = {"prompt", "board", "lower"}


def effect(s, kind, seed):
    """그래픽 뒤에 은은하게 깔리는 움직임 (motion_custom.effect)."""
    rng = random.Random(seed)
    d = s.d
    ms = int(d * 1000)
    if kind == "particles":  # 떠오르는 빛 알갱이
        for k in range(36):
            r, x, y, up = rng.randint(3, 11), rng.randint(0, W), rng.randint(150, H + 260), rng.randint(40, 95) * d
            s.shape(s.rrect(0, 0, r * 2, r * 2, r), (s.a1, s.a2, WHITE)[k % 3], 0, alpha=rng.randint(0x50, 0xA0), layer=0, blur=rng.choice((0, 2, 5)),
                    fx=f"\\move({x},{y},{x + rng.randint(-90, 90)},{y - up:.0f})\\fad(500,300)")
    elif kind == "grid":  # 천천히 흐르는 모눈
        path = " ".join([s.rrect(x, -120, 2, H + 240) for x in range(-120, W + 121, 120)] + [s.rrect(-120, y, W + 240, 2) for y in range(-120, H + 121, 120)])
        s.shape(path, s.a1, 0, alpha=0xC8, layer=0, fx="\\move(0,0,60,60)")
    elif kind == "scan":  # 홀로그램 주사선 + 내려오는 빛 띠
        s.shape(" ".join(s.rrect(0, y, W, 2) for y in range(0, H, 9)), s.a1, 0, alpha=0xD4, layer=0, fx="")
        t = 0.0
        while t < d:
            s.shape(s.rrect(0, 0, W, 90), s.a1, t, t + 3.2, alpha=0xC0, layer=0, blur=20, fx=f"\\move(0,-140,0,{H + 60})")
            t += 3.6
    elif kind == "shapes":  # 떠다니는 큰 도형
        for k in range(7):
            size, x, y = rng.randint(140, 420), rng.randint(-100, W - 100), rng.randint(-100, H - 100)
            s.shape(s.rrect(0, 0, size, size, size / 2 if k % 2 else 36), s.a1 if k % 2 else s.a2, 0, alpha=0xC4, layer=0,
                    fx=f"\\move({x},{y},{x + rng.randint(-160, 160)},{y + rng.randint(-120, 120)})\\t(0,{ms},\\frz{rng.choice((-1, 1)) * rng.randint(15, 60)})\\fad(500,300)")
    elif kind == "rays":  # 비스듬히 지나가는 빛줄기 (넓은 흐림은 렌더가 몇 배 느려져서 옅게)
        for k in range(3):
            w, x = rng.randint(70, 180), rng.randint(-300, W)
            s.shape(f"m 420 0 l {420 + w} 0 {w} {H} 0 {H}", s.a1 if k % 2 else s.a2, 0, alpha=0xC4, layer=0, blur=8,
                    fx=f"\\move({x},0,{x + rng.choice((-1, 1)) * rng.randint(200, 460)},0)\\fad(600,300)")


def transition(s, first, last, chapter):
    """장면 이음새 — 장(section)이 바뀔 때만 크게, 나머지는 짧은 컷."""
    kind = s.st["trans"]
    if kind == "fade" or not chapter:
        if kind == "fade" and not first:
            s.shape(s.rrect(0, 0, W, H), "000000", 0, 0.35, layer=20, fx="\\fad(0,350)")
        return
    if first:
        return
    t = 0.42
    if kind == "wipe":
        p = f"m 0 0 l {W + 500} 0 {W + 200} {H} -300 {H}"
        s.shape(p, s.a1, 0, t, layer=21, fx=f"\\move(0,0,{W + 400},0)")
        s.shape(p, s.a2, 0, t + 0.12, layer=20, fx=f"\\move(0,0,{W + 400},0)")
    elif kind == "slide":
        s.shape(s.rrect(0, 0, W, H), s.a2, 0, t, layer=20, fx=f"\\move(0,0,{W},0)")
    elif kind == "block":
        for k in range(4):
            s.shape(s.rrect(0, k * 270, W, 271), s.a1 if k % 2 == 0 else s.a2, 0, 0.3 + k * 0.07, layer=20,
                    fx=f"\\move(0,0,{W if k % 2 == 0 else -W},0)")
    else:
        for k, c in enumerate(("00E5FF", "FF2BD6", "FFFFFF")):
            s.shape(s.rrect(0, 180 + k * 260, W, 90), c, k * 0.04, 0.12 + k * 0.04, alpha=0x50, layer=20, fx="")


HEAD = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: D,Noto Sans KR,60,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def build(scene, dur, variant, captions, first=False, last=False, new_section=False):
    """장면 하나 → ASS 전체 글."""
    variant = scene_variant(variant, scene)
    s = Scene(dur, variant)
    g = scene.get("graphic") or {}
    side = (scene.get("presenter") or {}).get("mode") == "stage"
    if side:  # 강사가 오른쪽에 서 있다 → 그래픽은 왼쪽
        s.x0, s.x1 = 90, 1180
    if s.st.get("effect"):
        effect(s, s.st["effect"], f"{variant.get('seed', 7)}-{scene.get('narration', '')}")
    if g.get("type") in GRAPHICS:
        GRAPHICS[g["type"]][0](s, g)
    if variant.get("motion") == "cinema":
        for y in (0, H - 64):
            s.shape(s.rrect(0, y, W, 64), "000000", 0, layer=9, fx="")
    if g.get("source"):
        s.text(W - 60, 46 if variant.get("motion") != "cinema" else 96, "자료: " + clean(g["source"]), 26, SOFT, an=6, t0=0.5, enter="none")
    for c0, c1, txt in captions:
        y = 972 if variant.get("motion") == "cinema" else 985
        s.add(15, c0, c1, "{" + s._base(54, WHITE, 5, "sans", 5, 2) + f"\\pos({650 if side else CX},{y})\\fad(60,0)" + "}" + clean(txt))
    transition(s, first, last, new_section)
    return HEAD + "\n".join(s.ev) + "\n"
