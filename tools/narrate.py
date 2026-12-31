"""장면별 내레이션 만들기 (같은 문장이면 다시 만들지 않는다).

  python tools/narrate.py <slug>      → 장면별 길이와 전체 길이 출력

목소리: 기본 edge-tts(무료). variant.eleven(사이트에서 고른 목소리)이 있으면 그 목소리 그대로. video.json 의 variant.voice_engine 이 "eleven" 이면 일레븐랩스(글자 수만큼 크레딧) → 막히면 edge-tts.
"""
import asyncio
import hashlib
import json
import re
import sys
import urllib.error

import numpy as np

from common import ffmpeg, load_video, media, read_json, write_json
from elevoices import VoiceError, api_key, call, synth
from variant import VOICES

SR = 44100
_voices = {}


def decode(path):
    return np.frombuffer(ffmpeg(["-i", path, "-f", "f32le", "-ac", "1", "-ar", SR, "-"]), dtype=np.float32).copy()


async def edge(text, preset, mp3):
    import edge_tts
    rate = f"{round((preset['speed'] - 1) * 100) + 4:+d}%"
    com = edge_tts.Communicate(text, preset["edge"]["name"], rate=rate, pitch=preset["edge"]["pitch"], boundary="WordBoundary")
    audio, words = bytearray(), []
    async for ch in com.stream():
        if ch["type"] == "audio":
            audio += ch["data"]
        elif ch["type"] == "WordBoundary":
            words.append([ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7, ch["text"]])
    mp3.write_bytes(bytes(audio))
    return words


def eleven_call(path, body=None):
    key = api_key()
    if not key:
        raise VoiceError("ELEVENLABS_API_KEY 가 이 PC에 없습니다", 401)
    return call(path, key, body)


def eleven(text, preset, mp3, chosen=None):
    """사용자가 고른 목소리 그대로, 없으면 계정에서 쓸 수 있는 목소리 중 후보 이름 순서대로."""
    if chosen:
        mp3.write_bytes(synth(text, chosen, preset["speed"], {"stability": 0.4, "similarity_boost": 0.8, "style": 0.4}))
        return
    if not _voices:
        for v in json.loads(eleven_call("/voices"))["voices"]:
            _voices[v["name"].split()[0]] = v["voice_id"]
    for name in [n for n in preset["eleven"]["names"] if n in _voices] or list(_voices)[:1]:
        try:
            mp3.write_bytes(eleven_call(f"/text-to-speech/{_voices[name]}?output_format=mp3_44100_128", {
                "text": text, "model_id": "eleven_multilingual_v2",
                "voice_settings": {"stability": 0.4, "similarity_boost": 0.8, "style": 0.4, "speed": preset["speed"]}}))
            return
        except urllib.error.HTTPError as e:
            if e.code not in (402, 403):
                raise
    raise RuntimeError("쓸 수 있는 일레븐랩스 목소리가 없습니다")


def scenes_audio(video, log=print):
    """[(신호, 단어 시각)] — 장면 순서대로."""
    out, folder = [], media(video["slug"]) / "voice"
    folder.mkdir(exist_ok=True)
    var = video.get("variant") or {}
    preset = VOICES.get(var.get("voice"), VOICES["calm_m"])
    engine, chosen = var.get("voice_engine", "edge"), var.get("eleven")
    for i, sc in enumerate(video["scenes"]):
        text = sc["narration"].strip()
        for eng in dict.fromkeys([engine, "edge"]):
            who = f"{chosen['voice_id']}|{chosen.get('model')}" if eng == "eleven" and chosen else var.get("voice")
            key = hashlib.sha1(f"{eng}|{who}|{text}".encode()).hexdigest()[:16]
            mp3, meta = folder / f"{key}.mp3", folder / f"{key}.json"
            if meta.is_file() and mp3.is_file():
                break
            try:
                words = []
                if eng == "eleven":
                    eleven(text, preset, mp3, chosen)
                else:
                    for attempt in range(3):  # edge-tts 는 가끔 끊긴다
                        try:
                            words = asyncio.run(edge(text, preset, mp3))
                            break
                        except Exception:
                            if attempt == 2:
                                raise
                write_json(meta, {"words": words})
                break
            except Exception as e:
                if eng == "edge":
                    raise RuntimeError(f"{i + 1}번 장면 내레이션 실패: {e}") from e
                log(f"일레븐랩스 실패 → 무료 목소리로 대신합니다: {e}")
                engine = "edge"
        sig, words = decode(mp3), read_json(meta)["words"]
        idx = np.flatnonzero(np.abs(sig) > 0.012)
        if len(idx):
            a, b = max(0, idx[0] - SR // 30), min(len(sig), idx[-1] + SR // 12)
            sig, words = sig[a:b], [[max(0, s - a / SR), max(0, e - a / SR), w] for s, e, w in words]
        out.append((sig, words))
    return out


def captions(text, words, dur, limit=24):
    """한 줄 자막 [(시작, 끝, 글)] — 문장 부호와 길이로 끊는다."""
    toks, pos = [], 0  # 원문 어절마다 시작 시각을 맞춘다
    starts = []
    for s, _, w in words:
        k = text.find(w, pos)
        if k >= 0:
            starts.append((k, s))
            pos = k + len(w)
    n = len(text)
    for m in re.finditer(r"\S+", text):
        near = [s for k, s in starts if m.start() <= k < m.end()]
        toks.append([near[0] if near else (dur * m.start() / n if not starts else None), m[0]])
    for i, t in enumerate(toks):
        if t[0] is None:
            t[0] = toks[i - 1][0] if i else 0.0
    phrases, cur = [], []
    for t in toks:  # 문장·쉼표로 나눈 뒤
        cur.append(t)
        if re.search(r"[.?!…]$", t[1]) or (t[1].endswith(",") and len(" ".join(x[1] for x in cur)) > 10):
            phrases.append(cur)
            cur = []
    if cur:
        phrases.append(cur)
    out = []
    for ph in phrases:  # 긴 것은 글자 수가 고르게 (마지막에 한 낱말만 남지 않게)
        left = len(" ".join(x[1] for x in ph))
        parts = max(1, -(-left // limit))
        cur = []
        for k, t in enumerate(ph):
            cur.append(t)
            size = len(" ".join(x[1] for x in cur))
            if parts > 1 and k < len(ph) - 1 and size >= left / parts - 1:
                out.append(cur)
                left, parts, cur = left - size, parts - 1, []
        if cur:
            out.append(cur)
    res = []
    for k, c in enumerate(out):
        end = out[k + 1][0][0] if k + 1 < len(out) else dur + 0.25
        res.append((c[0][0], end, re.sub(r"[.,]+$", "", " ".join(x[1] for x in c))))
    return res


if __name__ == "__main__":
    v = load_video(sys.argv[1])
    total = 0
    for i, (sig, _) in enumerate(scenes_audio(v)):
        total += len(sig) / SR
        print(f"{i + 1:>3} {len(sig) / SR:5.1f}초  {v['scenes'][i]['narration'][:36]}")
    print(f"내레이션 합계 {total / 60:.1f}분 (목표 {v.get('minutes', '?')}분)")
