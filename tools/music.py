"""배경음 · 효과음 직접 합성 (makeshort 에서 가져옴 · 저작권 없음)."""
import numpy as np

SR = 44100

MUSIC = {  # variant.py MUSICS 와 짝 — 직접 합성하므로 저작권 없음
    "lofi": {"bpm": 100, "chords": [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]], "pad": "sine",
             "arp": [0, 1, 2, 1], "kick": "four", "hat": "8th", "snare": False, "bass": None},
    "synthwave": {"bpm": 116, "chords": [[50, 53, 57], [46, 50, 53], [53, 57, 60], [48, 52, 55]], "pad": "saw",
                  "arp": [0, 1, 2, 1, 0, 2, 1, 2], "kick": "four", "hat": "8th", "snare": True, "bass": "saw8"},
    "ambient": {"bpm": 72, "chords": [[48, 52, 55, 59], [45, 48, 52, 55], [41, 45, 48, 52], [43, 47, 50, 53]],
                "pad": "soft", "arp": [0, 2, 3, 1], "kick": None, "hat": None, "snare": False, "bass": None},
    "house": {"bpm": 124, "chords": [[48, 52, 55], [43, 47, 50], [45, 48, 52], [41, 45, 48]], "pad": "stab",
              "arp": None, "kick": "four", "hat": "off", "snare": True, "bass": "off"},
    "trap": {"bpm": 140, "chords": [[53, 56, 60], [49, 53, 56], [56, 60, 63], [51, 55, 58]], "pad": "sine",
             "arp": [2, 1, 0, 1], "kick": "trap", "hat": "roll", "snare": "half", "bass": "808"},
}


def _osc(kind, f, tt):
    ph = 2 * np.pi * f * tt
    if kind == "saw":  # 배음 몇 개로 만든 부드러운 톱니
        return sum(np.sin(ph * k) / k for k in range(1, 7)) * 0.6
    if kind == "soft":
        return np.sin(ph) + 0.25 * np.sin(ph * 2.001)
    return np.sin(ph) + 0.5 * np.sin(2 * np.pi * f * 1.003 * tt)


def synth_bgm(total, preset="lofi", seed=7):
    """프리셋별 배경음: 패드 + 아르페지오 + 베이스 + 드럼 (직접 합성)."""
    P = MUSIC.get(preset, MUSIC["lofi"])
    rng = np.random.default_rng(seed)
    n = int(total * SR)
    t = np.arange(n) / SR
    out = np.zeros(n, dtype=np.float32)
    beat = 60 / P["bpm"]
    bar = beat * 4
    midi = lambda m: 440 * 2 ** ((m - 69) / 12)  # noqa: E731
    shift = int(rng.integers(-2, 3))  # 같은 프리셋도 버전마다 조성이 조금 다르게

    def add(a0, seg):
        a1 = min(n, a0 + len(seg))
        if 0 <= a0 < n:
            out[a0:a1] += seg[: a1 - a0]

    for ci in range(int(total / bar) + 1):
        ch = [m + shift for m in P["chords"][ci % len(P["chords"])]]
        s0, s1 = int(ci * bar * SR), min(n, int((ci + 1) * bar * SR))
        if s0 >= n:
            break
        tt = t[s0:s1] - ci * bar
        if P["pad"] == "stab":  # 하우스 코드 스탭 (오프비트)
            for k in range(4):
                a0 = s0 + int((k + 0.5) * beat * SR)
                ta = np.arange(int(0.22 * SR)) / SR
                add(a0, 0.05 * np.exp(-ta * 10) * sum(_osc("saw", midi(m + 12), ta) for m in ch))
        else:
            atk = 1.2 if P["pad"] == "soft" else 0.6
            env = np.minimum(1, tt / atk) * np.minimum(1, (bar - tt) / 0.5 + 0.2)
            for m in ch:
                out[s0:s1] += (0.035 if P["pad"] == "saw" else 0.06) * env * _osc(P["pad"], midi(m), tt)
        if P["arp"]:
            div = beat / 2 if P["bpm"] < 130 else beat / 4
            for k in range(int(bar / div)):
                note = ch[P["arp"][k % len(P["arp"])] % len(ch)] + 12
                ta = np.arange(int(0.35 * SR)) / SR
                add(s0 + int(k * div * SR), 0.045 * np.exp(-ta * (5 if P["pad"] == "soft" else 9))
                    * (np.sin(2 * np.pi * midi(note) * ta) + 0.3 * np.sin(4 * np.pi * midi(note) * ta)))
        if P["bass"]:
            root = ch[0] - 12
            if P["bass"] == "808":
                for k in (0, 2.5):
                    ta = np.arange(int(beat * 1.4 * SR)) / SR
                    f = midi(root - 12) * (1 + 0.5 * np.exp(-ta * 40))
                    add(s0 + int(k * beat * SR), 0.28 * np.exp(-ta * 1.6) * np.tanh(2.5 * np.sin(2 * np.pi * np.cumsum(f) / SR)))
            else:
                offs = [k + 0.5 for k in range(4)] if P["bass"] == "off" else [k / 2 for k in range(8)]
                for k in offs:
                    ta = np.arange(int(beat * 0.45 * SR)) / SR
                    add(s0 + int(k * beat * SR), 0.09 * np.exp(-ta * 6) * _osc("saw", midi(root), ta))
    nb = int(total / beat) + 1
    for b in range(nb):
        k0 = int(b * beat * SR)
        if k0 >= n:
            break
        kick = P["kick"]
        if kick == "four" or (kick == "trap" and (b % 4 == 0 or b % 8 == 3)):
            tk = np.arange(int(0.18 * SR)) / SR
            add(k0, 0.32 * np.exp(-tk * 22) * np.sin(2 * np.pi * (48 + 90 * np.exp(-tk * 30)) * tk))
        snare_on = (P["snare"] is True and b % 2 == 1) or (P["snare"] == "half" and b % 4 == 2)
        if snare_on:
            m = int(0.16 * SR)
            nz = rng.standard_normal(m).astype(np.float32)
            add(k0, 0.12 * nz * np.exp(-np.arange(m) / SR * 25))
        hat = P["hat"]
        hits = {"8th": [0.5], "off": [0.5], "roll": [0, 0.25, 0.5, 0.75] if b % 4 == 3 else [0, 0.5]}.get(hat, [])
        for h in hits:
            h0 = k0 + int(h * beat * SR)
            m = int(0.04 * SR)
            if h0 < n:
                noise = np.diff(rng.standard_normal(m).astype(np.float32), prepend=0)
                add(h0, (0.04 if hat == "off" else 0.03) * noise * np.exp(-np.arange(m) / SR * 90))
    return out


def whoosh(dur=0.4, seed=3):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    x = rng.standard_normal(n).astype(np.float32)
    # 점점 밝아지는 노이즈 (간단한 1차 필터 계수 변화)
    y = np.zeros(n, dtype=np.float32)
    acc = 0.0
    for i in range(n):
        a = 0.05 + 0.6 * (i / n)
        acc += a * (x[i] - acc)
        y[i] = acc
    env = np.sin(np.pi * np.arange(n) / n) ** 2
    return y * env * 0.25
