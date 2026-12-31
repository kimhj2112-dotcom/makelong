"""장면 보드 (makelong) — 줄거리 → 샷리스트 → 대본(장면 글) → 장면표(시간·화면·소리·카메라) → 덩어리 모션 → 🎬 영상 제작(구글 Flow).

higsmake 의 장면 보드와 같은 흐름이고, 마지막 영상 제작만 힉스필드 대신 **구글 Flow**(labs.google/flow)를 브라우저로 쓴다:
  일반 영상   Nano Banana 3 장면 이미지 → Veo 3.1 Lite (싼 것 먼저) → 크레딧이 모자라면 Omni 1.2 Flash
  뮤직비디오  Video → Omni 1.2 Ingredients · 얼굴 사진 + 전신 사진 · 720p · 프레임(장면)마다 동작(댄스) → 프레임 저장 → Animate

  python tools/board.py new --file scenes.txt [--seconds 60] [--aspect 16:9] [--title 제목] [--shotlist <샷리스트>]   장면표 → boards/<slug>/board.json
  python tools/board.py show <slug>                                    장면표 보기 (+ 영상 제작 설정)
  python tools/board.py set <slug> --scene 2 --visual "..." [--sound ..] [--camera ..] [--action ..] [--start 3 --end 7]
  python tools/board.py place <slug> --stage image|video --scene 2 --file 내려받은파일 [--via flow:veo-3.1]
  python tools/board.py latest <slug> --stage image --scene 2         내려받기 폴더의 가장 최근 파일을 그 장면에 넣기
  python tools/board.py blockout <slug> [--scenes 1,3]                 이 PC에서 덩어리 그림 PNG (무료)
  python tools/board.py animatic <slug> [--draft]                      덩어리 모션(애니매틱) animatic.mp4 (무료 · 이 PC)
  python tools/board.py join <slug>                                    장면 영상을 이어 붙여 final.mp4 (노래를 정했으면 노래까지 깔아 final_mv.mp4)
  python tools/board.py song <slug> --file "노래.mp3" [--bpm 73.8 --beat 0.77 --sfx 0.22]   완성 영상에 깔 노래 (드라이브 music 폴더의 파일 이름)
  python tools/board.py cost <slug>                                   예상 구글 Flow 크레딧
  python tools/board.py mode <slug> film|mv                           일반 영상 / 뮤직비디오
  python tools/board.py appcost <slug> dreamina 40                    그 앱에서 실제로 쓴 클립당 크레딧을 기록 (다음 계획부터 씀)
  python tools/board.py balance dreamina 80                           앱 화면에서 읽은 잔액 → myfolder 대시보드에도
  python tools/board.py balances                                      앱마다 최근 잔액 (makelong 기록 + myfolder)
  python tools/board.py reply <slug> --msg m3 --text "..." [--file 결과.png]   Flow 뮤직 채팅에 결과를 단다 (에이전트용)

단계 (board.json 의 stage): table → edit → motion(덩어리 모션까지 끝) → flow(영상 제작 중) → done
덩어리 모션: 보드 폴더에 animatic.py 가 있으면 그것(3D 덩어리 장면)을, 없으면 덩어리 그림을 장면 시간대로 이어 만든다.
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import MUSIC, ROOT, read_json, write_json  # noqa: E402

BOARDS = ROOT / "boards"
SLUG_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9-]+$")
STAGES = ["table", "edit", "motion", "flow", "done"]
ASPECTS = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080)}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp"}
VIDEO_EXT = {".mp4", ".mov", ".webm"}
STAGE_EXT = {"image": IMAGE_EXT, "video": VIDEO_EXT}
MAX_SCENES = 30

# 구글 Flow 의 모델 — 사용자가 정한 순서 (2026-12-28): 이미지는 Nano Banana 3, 영상은 Veo 3.1 무료 몫 → 떨어지면 Omni 1.2 Flash.
# 뮤직비디오는 Video → Omni 1.2 Ingredients (얼굴 · 전신 사진 + 프레임별 동작 → Animate).
IMAGE_MODEL = "Nano Banana 3"
VIDEO_MODELS = [
    {"id": "veo31_then_omni", "label": "Veo 3.1 Lite → (크레딧이 모자라면) Omni 1.2 Flash", "min": 4, "max": 8, "sound": True,
     "note": "기본 · 싼 Veo 3.1 Lite(클립당 10 크레딧)로 먼저 만들고, 막히면 Omni 1.2 Flash(초당 3 크레딧)로 이어 만든다"},
    {"id": "veo31", "label": "Veo 3.1 Lite 만", "min": 4, "max": 8, "sound": True, "note": "크레딧이 떨어지면 거기서 멈춘다"},
    {"id": "omni12_flash", "label": "Omni 1.2 Flash 만", "min": 4, "max": 10, "sound": True, "note": "처음부터 고화질 · 비쌈"},
]
# 구글 Flow 크레딧 단가 — 공식 도움말 support.google.com/labs/answer/16526234 (2026-12-28 확인).
# Veo 3.1 Fast · Quality 는 2026-12-05 에 없어졌다(남은 Veo 는 Lite). Nano Banana · Ingredients 는 공식 표에 없음 → 화면에서 확인.
FLOW_CREDITS = {
    "daily_free": 50,                       # 모든 계정 · 하루 50 (안 쓰면 사라짐)
    "monthly": {"Plus": 200, "Pro": 1000, "Ultra": 10000},
    "veo_lite_clip": 10,                    # Veo 3.1 Lite · 4/6/8초 · 720p · 클립당 (Ultra 5)
    "veo_lite_max": 8,
    "omni_per_sec": {"360p": 1, "720p": 3},  # Omni Flash 1.2 · 10초까지 초당 (11~15초는 유료 요금제만 · 초당 +2/+6)
    "omni_max": 10,
    "upscale_1080": 0,                      # 720p → 1080p 업스케일 10초까지 0 (유료 요금제)
    "image": None,                          # Nano Banana 3 — 공식 표에 없음 (이미지는 따로 하루 한도)
}
SOURCE = "support.google.com/labs/answer/16526234 · 2026-12-28 확인"

# 원화 환산 — 구독료 · 충전 가격 · 환율. 화면에서 바꿀 수 있고(그 PC 브라우저에 기억) 여기 값은 기본값.
FLOW_PRICES = {
    "plan": "Plus",                                        # 사용자 요금제 (기본)
    "plan_krw": {"Plus": 7500, "Pro": 29000, "Ultra": 119000},  # 한국 월 요금 (부가세 포함 · 할인 전)
    "usd_krw": 1340,                                       # 달러 → 원 (2026-12-23 종가 1,338.9원 기준 반올림)
    "topup": [[2500, 25], [5000, 50], [20000, 200]],      # [크레딧, 달러] — 1크레딧 $0.01
    "topup_plans": ["Pro", "Ultra"],                       # Google One 안내: Plus 는 충전 구매 불가 (Flow 안내는 Plus 도 된다고 적혀 서로 다름)
    "topup_valid": "마지막 구매 후 12개월",
    "buy_url": "https://one.google.com/ai/activity",       # 충전은 사용자가 직접 — 프로그램은 누르지 않는다
    "source": "support.google.com/googleone/answer/17103110 · 요금은 국내 요금 기사 · 2026-12-28 확인",
}


def krw(credits, how, p=None):
    """크레딧 → 원. how: plan(구독료를 한 달 크레딧으로 나눈 단가) · topup(충전 1크레딧 $0.01)."""
    p = p or FLOW_PRICES
    if how == "plan":
        return round(credits * p["plan_krw"][p["plan"]] / FLOW_CREDITS["monthly"][p["plan"]])
    usd = p["topup"][0][1] / p["topup"][0][0]
    return round(credits * usd * p["usd_krw"])


def packs(need, p=None):
    """need 크레딧을 채우는 가장 싼 충전 묶음 [(크레딧, 달러, 개수)]."""
    p = p or FLOW_PRICES
    if need <= 0:
        return []
    out, left = [], need
    for cr, usd in sorted(p["topup"], reverse=True):
        n = left // cr
        if n:
            out.append((cr, usd, n)); left -= n * cr
    if left > 0:
        cr, usd = min(p["topup"])
        for i, (c, u, n) in enumerate(out):
            if c == cr:
                out[i] = (c, u, n + 1); break
        else:
            out.append((cr, usd, 1))
    return out


def _clips(dur, cap):
    return max(1, math.ceil(float(dur) / cap - 1e-9))


def estimate(b):
    """보드 하나의 예상 Flow 크레딧. 한 프롬프트에 결과 1개(출력 수 1)를 기준으로 한다."""
    c = FLOW_CREDITS
    sc = b.get("scenes", [])
    f = (b.get("flow") or {})
    res = "720p" if f.get("res", "720p") != "360p" else "360p"
    veo = sum(_clips(s["dur"], c["veo_lite_max"]) * c["veo_lite_clip"] for s in sc)
    omni = sum(float(s["dur"]) * c["omni_per_sec"][res] for s in sc)  # 10초 넘는 장면은 10초 이하 클립 여러 개로 나눈다
    out = {"scenes": len(sc), "seconds": sum(float(s["dur"]) for s in sc), "res": res,
           "image": {"count": len(sc), "credits": None if c["image"] is None else c["image"] * len(sc)},
           "veo": round(veo), "omni": round(omni), "mv": round(omni),
           "daily_free": c["daily_free"], "monthly": c["monthly"], "source": SOURCE}
    out["days_free_veo"] = math.ceil(out["veo"] / c["daily_free"]) if sc else 0
    out["daily"] = {m: daily_plan(b, m) for m in MODES}
    out["daily_set"] = f.get("daily") or {}
    out["apps"] = app_estimates(b)
    out["app"] = app_of(b)
    return out


def scene_cost(s, mode, res):
    """장면 하나의 예상 크레딧 — 일반 영상은 Veo 3.1 Lite 클립, 뮤직비디오는 Omni 초당."""
    c = FLOW_CREDITS
    if mode == "mv":
        return math.ceil(float(s["dur"]) * c["omni_per_sec"]["360p" if res == "360p" else "720p"])
    return _clips(s["dur"], c["veo_lite_max"]) * c["veo_lite_clip"]


def scene_done(s):
    return bool((s.get("video") or {}).get("file") or s.get("covered_by"))


def daily_plan(b, mode=None, budget=None, app=None):
    """🆓 날마다 무료 크레딧 — 아직 영상이 없는 장면을 앞에서부터, 하루 한도(Flow 50 · 앱마다 다름) 안에서 고른다."""
    f = flow_of(b)
    mode, res = mode if mode in MODES else f["mode"], f["res"]
    app = app if app in VIDEO_APPS else DEFAULT_APP
    if app != "flow":
        cfg = app_cfg(b, app)
        mode = "film"  # 다른 앱은 일반 영상만
        budget = budget or cfg["daily_free"] or 0
        scene_cost = lambda s, _m, _r: app_scene_cost(s, cfg)  # noqa: E731,F811
    else:
        scene_cost = globals()["scene_cost"]
    budget = budget or FLOW_CREDITS["daily_free"]
    todo = [s for s in b.get("scenes", []) if not scene_done(s)]
    pick, spent = [], 0
    for s in todo:
        cost = scene_cost(s, mode, res)
        if spent + cost > budget:
            break
        pick.append(s["n"]); spent += cost
    rest = sum(scene_cost(s, mode, res) for s in todo)
    days, left = 0, list(todo)
    while left:  # 하루 한도로 며칠 걸리는지 (장면을 나누지 않는다)
        days += 1; day = 0
        while left and day + scene_cost(left[0], mode, res) <= budget:
            day += scene_cost(left.pop(0), mode, res)
        if day == 0:
            left.pop(0)  # 한도보다 비싼 장면 — 그날 하나만
    return {"mode": mode, "res": res, "budget": budget, "scenes": pick, "credits": spent, "app": app,
            "todo": len(todo), "total": len(b.get("scenes", [])), "rest_credits": rest, "days": days}


def daily_md(b, plan):
    """작업 지시서에 넣는 오늘 몫."""
    if not plan["scenes"]:
        return ""
    a, z = plan["scenes"][0], plan["scenes"][-1]
    rng = f"{a}" if a == z else f"{a}–{z}"
    if plan.get("app", "flow") != "flow":
        cfg = app_cfg(b, plan["app"])
        return f"""## 🆓 오늘은 「날마다 무료 크레딧」으로 — 이 절이 아래 순서보다 우선한다
- 오늘 한도 **{plan['budget']} {cfg['unit']}** ({cfg['name']} 하루 무료). 오늘 만들 장면: **{', '.join(map(str, plan['scenes']))}** (예상 {plan['credits']} {cfg['unit']} — 클립당 {cfg['clip_cost']} {'(잰 값)' if cfg.get('measured') else '(추정)'}). **이 장면만** 만든다.
- 만들기 전에 생성 버튼 · 화면의 {cfg['unit']} 표시를 읽는다. 오늘 쓴 합이 {plan['budget']} 을 넘게 되면 그 장면은 만들지 않고 멈춘다. 모자란다는 표시 · 결제 창이 뜨면 닫고 그 자리에서 멈춘다 — 실패가 아니라 「내일 이어서」다.
- 이어 붙이기(join)는 **모든 장면에 영상이 생겼을 때만** 한다.
- 끝: `python tools/job.py {{{{JOB_ID}}}} --status done --note "🆓 {cfg['name']} 오늘 장면 {rng} · <쓴 {cfg['unit']}> {cfg['unit']} · 남은 {cfg['unit']} <N> · 남은 장면 <K>개 (내일 이어서)"`.
"""
    mv = plan["mode"] == "mv"
    return f"""## 🆓 오늘은 「날마다 무료 크레딧」으로 — 이 절이 아래 순서보다 우선한다
- 오늘 한도 **{plan['budget']} 크레딧** (구글 Flow 하루 무료 크레딧). 오늘 만들 장면: **{', '.join(map(str, plan['scenes']))}** (예상 {plan['credits']} 크레딧). **이 장면만** 만든다 — 다른 장면, 이미 영상이 있는 장면은 건드리지 않는다.
- 만들기 전에 Flow 의 크레딧 표시를 읽는다. 오늘 쓴 합이 {plan['budget']} 을 넘게 되면 그 장면은 만들지 않고 멈춘다. 크레딧이 모자란다는 표시 · 충전 창이 뜨면 닫고 그 자리에서 멈춘다 — 실패가 아니라 「내일 이어서」다.
{"- 뮤직비디오: 오늘 장면만 프레임으로 저장하고 Animate 한다. 프레임마다 영상이 나오면 장면마다 넣는다. 한 편으로 나오면 장면 " + str(a) + " 에 넣고, 같이 들어간 나머지 오늘 장면은 `python tools/board.py covered " + b["slug"] + " --scene N --by " + str(a) + "` 로 표시한다." if mv else "- 장면 이미지(Nano Banana 3)는 크레딧이 들지 않으니 오늘 장면 것만 만든다. 영상은 Veo 3.1 Lite 만 쓴다 — Omni 로 넘어가지 않는다."}
- 이어 붙이기(join)는 **모든 장면에 영상이 생겼을 때만** 한다.
- 끝: `python tools/job.py {{{{JOB_ID}}}} --status done --note "🆓 오늘 장면 {rng} · <쓴 크레딧> 크레딧 · 남은 장면 <K>개 (내일 이어서)"`.
"""


def set_daily(slug, on, hour=None):
    b = load(slug)
    f = flow_of(b)
    d = {**(f.get("daily") or {}), "on": bool(on)}
    if hour is not None:
        d["hour"] = max(0, min(23, int(hour)))
    f["daily"] = d
    b["flow"] = f
    save(b)
    return d


def covered(slug, n, by):
    """한 편으로 나온 뮤직비디오에 같이 들어간 장면 — 다시 만들지 않는다."""
    b = load(slug)
    for s in b["scenes"]:
        if s["n"] == n:
            s["covered_by"] = by
    save(b)


def estimate_md(b):
    e = estimate(b)
    lines = [f"예상 구글 Flow 크레딧 — {e['scenes']}장면 · {e['seconds']:g}초 · {e['res']} · 프롬프트당 결과 1개 기준 ({e['source']})",
             f"- 장면 이미지 Nano Banana 3 × {e['image']['count']}장: " + ("공식 단가 없음 — Flow 화면의 크레딧 표시를 확인" if e['image']['credits'] is None else f"{e['image']['credits']}"),
             f"- 일반 영상 · Veo 3.1 Lite 만: {e['veo']} 크레딧 (무료 하루 50 이면 {e['days_free_veo']}일)",
             f"- 일반 영상 · Omni 1.2 Flash 만: {e['omni']} 크레딧",
             f"- 뮤직비디오 · Omni 1.2 Ingredients: 약 {e['mv']} 크레딧 (Omni Flash 1.2 초당 단가로 추정 · 공식 표에 따로 없음)",
             f"- 한 달 추가 크레딧: Plus {e['monthly']['Plus']} · Pro {e['monthly']['Pro']} · Ultra {e['monthly']['Ultra']} · 결과를 2개씩 받으면 2배"]
    p = FLOW_PRICES
    for k, label in (("veo", "Veo 3.1 Lite"), ("omni", "Omni 1.2 Flash")):
        lines.append(f"- 원화 ({label} {e[k]} 크레딧): {p['plan']} 구독 단가로 약 {krw(e[k], 'plan'):,}원 · 충전으로 사면 약 {krw(e[k], 'topup'):,}원 (환율 {p['usd_krw']:,}원)")
    lines.append(f"- 충전은 {' · '.join(p['topup_plans'])} 만 (Google One 안내) — 충전 · 구독 · 업그레이드는 하지 않는다")
    return "\n".join(lines)


# 무료 크레딧이 있는 영상 앱 — myfolder 대시보드 「내 무료 크레딧」과 같은 목록 (2027-01-01).
# Flow 만 공식 단가가 있다. Dreamina · Leonardo 는 영상 한 편의 크레딧이 공식 표에 없어 추정값으로 시작하고,
# 에이전트가 생성 버튼에 보이는 값을 `board.py appcost` 로 남기면 그 보드부터 그 값을 쓴다.
VIDEO_APPS = {
    "flow": {"name": "구글 Flow", "model": "Veo 3.1 Lite", "unit": "크레딧", "daily_free": 50, "clip_cost": 10, "clip_max": 8,
             "checked": True, "ready": True, "url": "https://labs.google/fx/tools/flow", "buy_url": "https://one.google.com/ai/activity",
             "note": "하루 무료 50 · 클립당 10 (8초까지) · 공식 도움말"},
    "dreamina": {"name": "Dreamina", "model": "Seedance 2.0 (무료 계정에 열린 모델)", "unit": "크레딧", "daily_free": 120, "clip_cost": 40, "clip_max": 5,
                 "checked": False, "ready": True, "url": "https://dreamina.capcut.com/ai-tool/home", "buy_url": "https://dreamina.capcut.com/ai-tool/pricing",
                 "note": "하루 무료 120 (Dreamina 안내) · 영상 한 편 크레딧은 공식 표가 없어 추정 — 실제로 쓴 값을 기록해 고쳐요"},
    "leonardo": {"name": "Leonardo AI", "model": "무료 계정에 열린 영상 모델 (Motion 계열)", "unit": "토큰", "daily_free": 150, "clip_cost": 50, "clip_max": 5,
                 "checked": False, "ready": True, "url": "https://app.leonardo.ai/", "buy_url": "https://leonardo.ai/pricing/",
                 "note": "하루 무료 150 토큰 (안 쓰면 사라짐) · 영상 토큰은 공식 표가 없어 추정(제3자 글 40–60) — 실제로 쓴 값을 기록해 고쳐요"},
    "muse": {"name": "Muse Video 2", "model": "Muse Video 2", "unit": "크레딧", "daily_free": None, "clip_cost": None, "clip_max": 5,
             "checked": False, "ready": False, "url": "https://muse.ai/", "buy_url": "",
             "note": "무료 분량이 확인되지 않아 자동 제작은 아직 못 해요 (myfolder 「확인 필요」)"},
}
DEFAULT_APP = "flow"


def app_of(b):
    a = b.get("video_app")
    return a if a in VIDEO_APPS else DEFAULT_APP


def app_cfg(b, app):
    """앱 기본값 + 이 보드에서 실제로 잰 클립 단가."""
    cfg = {**VIDEO_APPS[app], "id": app}
    got = ((b.get("apps") or {}).get(app) or {}).get("clip_cost")
    if isinstance(got, (int, float)) and got > 0:
        cfg.update(clip_cost=got, checked=True, measured=True)
    return cfg


def app_scene_cost(s, cfg):
    """다른 앱은 장면마다 클립 하나 (앱의 최대 길이까지 · board_app.md 와 같게)."""
    return cfg["clip_cost"] or 0


def set_app_cost(slug, app, credits):
    if app not in VIDEO_APPS:
        raise ValueError(f"모르는 앱: {app}")
    if not 0 < float(credits) <= 100000:
        raise ValueError("클립 단가는 0보다 커야 해요")
    b = load(slug)
    b.setdefault("apps", {}).setdefault(app, {})["clip_cost"] = float(credits) if float(credits) % 1 else int(credits)
    b["apps"][app]["at"] = datetime.now().isoformat(timespec="seconds")
    save(b)
    return b["apps"][app]


BAL_RE = re.compile(r"(?:남은 크레딧|남은 토큰|잔액)\s*(?:약\s*)?([\d,]*\d)(?:\s*(?:→|->)\s*([\d,]*\d))?")
FLOW_JOB_RE = re.compile(r"flow|mv|image")


def myfolder_checks():
    """myfolder 대시보드가 화면에서 확인한 잔액 파일 (PC 마다 따로 · GitHub 제외)."""
    home = Path.home()
    for d in (os.environ.get("MYFOLDER_DIR"), home / "github" / "myfolder", home / "myfolder"):
        if d and (Path(d) / "my-app" / "credit-checks.json").exists():
            return Path(d) / "my-app" / "credit-checks.json"
    return None


def free_balances():
    """앱마다 가장 최근에 읽은 잔액 {app: {"value", "at", "from"}} — makelong 작업 기록 + myfolder 의 직접 확인 값."""
    recs = {a: [] for a in VIDEO_APPS}
    for f in (ROOT / "jobs").glob("*.json"):
        j = read_json(f) or {}
        kind = str(j.get("kind") or "")
        app = j.get("app") or ("flow" if kind.startswith(("board", "shotlist")) and FLOW_JOB_RE.search(kind) else None)
        if app not in recs:
            continue
        vals = [m for line in j.get("log") or [] if isinstance(line, str) for m in BAL_RE.findall(line)]
        if vals:
            a, z = vals[-1]
            recs[app].append({"value": int((z or a).replace(",", "")), "at": j.get("updated") or "", "from": "makelong"})
    cf = myfolder_checks()
    for app, v in ((read_json(cf) or {}) if cf else {}).items():
        if app in recs and isinstance(v, dict) and isinstance(v.get("value"), (int, float)):
            recs[app].append({"value": v["value"], "at": v.get("at") or "", "from": "myfolder 직접 확인"})
    out = {}
    for app, rs in recs.items():
        rs = sorted(rs, key=lambda r: str(r["at"])[:19])
        if rs:
            out[app] = rs[-1]
    return out


def record_balance(app, value):
    """에이전트가 앱 화면에서 읽은 잔액을 myfolder 대시보드에도 남긴다 (그 파일이 있을 때만)."""
    cf = myfolder_checks()
    if not cf or app not in VIDEO_APPS:
        return None
    d = read_json(cf) or {}
    d[app] = {"value": int(value), "at": datetime.now().astimezone().isoformat(timespec="seconds")}
    write_json(cf, d)
    return d[app]


def app_estimates(b):
    """앱마다 이 보드 전체 · 남은 장면 크레딧, 하루 무료로 며칠, 오늘 몫."""
    out = {}
    todo = [s for s in b.get("scenes", []) if not scene_done(s)]
    for app in VIDEO_APPS:
        cfg = app_cfg(b, app)
        if not cfg["clip_cost"]:
            out[app] = {**cfg, "total": None, "rest": None, "plan": None}
            continue
        out[app] = {**cfg, "total": round(sum(app_scene_cost(s, cfg) for s in b.get("scenes", []))),
                    "rest": round(sum(app_scene_cost(s, cfg) for s in todo)),
                    "plan": daily_plan(b, "film", app=app) if cfg["daily_free"] else None}
    return out


DEFAULT_VIDEO_MODEL = "veo31_then_omni"
MV_MODEL = "Omni 1.2 Ingredients"
MODES = {"film": "일반 영상", "mv": "뮤직비디오"}
RESOLUTIONS = ["720p", "1080p"]
PHOTO_KINDS = {"face": "얼굴 사진", "body": "전신 사진", "daily": "일상 사진"}
MAX_PINS = 8
MAX_CHAT = 200
PIN_RE = re.compile(r"^https?://([a-z0-9-]+\.)*(pinterest\.[a-z.]+|pin\.it)/\S*$", re.I)
# 뮤직 채팅의 참고 프롬프트 — 사이트의 예시 칩과 같다 (누르면 칸에 들어감)
CHAT_EXAMPLES = [
    "모든 샷에서 같은 시간대(늦은 오후 골든아워 햇빛)를 유지해 줘",
    "모든 샷에서 같은 옷을 유지해 줘 — 흰 크롭 티, 연청 와이드 데님, 흰 운동화",
    "얼굴 사진의 인물과 같은 얼굴 · 같은 머리 모양으로, 전신 사진의 체형을 그대로",
    "일상 사진처럼 자연스러운 휴대폰 사진 느낌, 과한 보정 없이",
    "배경은 노을 지는 옥상, 도시 불빛이 멀리 보이게 · 모든 샷 같은 장소",
    "4박자마다 동작이 바뀌는 K-pop 안무 — 팔 웨이브 → 턴 → 포인트 동작",
    "카메라는 허리 높이에서 천천히 원을 그리며 돈다 (오빗) · 얼굴이 늘 보이게",
    "같은 조명 · 같은 색감(따뜻한 필름 톤)으로 모든 샷을 맞춰 줘",
]


# ── 장면 나누기 ─────────────────────────────────────────
# 앞 번호: "1." "2)" "#3" "장면 4:" "S5 -" "씬6." (번호 뒤에 구분 기호나 공백이 있어야 뗀다 — "3명이" 는 그대로)
NUM_PREFIX = re.compile(r"^\s*#*\s*(?:장면|씬|scene|s|컷|cut)?\s*[\(\[]?\d{1,2}(?:[\)\].:：\-–—]\s*|\s+(?=\S))", re.I)


def split_scenes(text):
    """줄마다 한 장면. 한 줄(문단)뿐이면 문장으로 나눈다. 앞 번호(1. · 장면 2: · S3)는 뗀다."""
    text = (text or "").replace("\r", "").strip()
    lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
    # 빈 줄로 묶인 여러 줄 문단이면 문단 = 장면
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    if 1 < len(paras) < len(lines):
        lines = [re.sub(r"\s*\n\s*", " ", p) for p in paras]
    if len(lines) == 1:
        sents = [s.strip() for s in re.split(r"(?<=[.!?。])\s+|(?<=다\.)\s*", lines[0]) if s.strip()]
        if len(sents) > 1:
            lines = sents
    out = []
    for ln in lines:
        ln = NUM_PREFIX.sub("", ln, count=1)
        ln = ln.strip(" -•*·")
        if ln:
            out.append(ln)
    return out[:MAX_SCENES]


def split_time(texts, total):
    """전체 길이를 장면 글 길이에 맞춰 나눈다 (장면당 3~12초, 0.5초 단위)."""
    n = len(texts)
    if not total:
        total = n * 5
    w = [min(max(len(t), 12), 120) for t in texts]
    raw = [total * x / sum(w) for x in w]
    lo, hi = min(3.0, total / n), max(12.0, total / n)
    durs = [min(max(round(d * 2) / 2, lo), hi) for d in raw]
    # 합이 total 이 되게 가장 긴/짧은 장면부터 0.5초씩 맞춘다
    for _ in range(400):
        diff = round(total - sum(durs), 2)
        if abs(diff) < 0.25:
            break
        step = 0.5 if diff > 0 else -0.5
        i = (min if diff > 0 else max)(range(n), key=lambda k: durs[k] - raw[k])
        if lo <= durs[i] + step <= hi:
            durs[i] += step
        else:
            raw[i] += -step  # 다음에는 다른 장면이 골라지게
    t, rows = 0.0, []
    for d in durs:
        rows.append((round(t, 1), round(t + d, 1), d))
        t += d
    return rows


# ── 카메라 · 소리 (키워드 규칙 · Claude 로 다듬기 전의 초안) ─────────
CAMERA_RULES = [
    (r"내려다|위에서|높은 곳|옥상", "하이 앵글 · 위에서 내려다봄"),
    (r"올려다|거대|우뚝", "로우 앵글 · 아래에서 올려다봄"),
    (r"얼굴|표정|눈물|눈빛|미소|입술|눈을", "클로즈업 · 눈높이 · 얕은 심도"),
    (r"손|반지|편지|휴대폰|폰|컵|열쇠|글씨|화면을", "익스트림 클로즈업 · 손·물건 중심 · 천천히 포커스 이동"),
    (r"걷|달리|달려|뛰|쫓|따라|이동|차를 타|운전", "트래킹 샷 · 인물 옆을 따라감 · 미디엄"),
    (r"대화|마주|둘이|두 사람|말을 건|이야기", "오버숄더 투샷 · 미디엄 · 고정"),
    (r"도시|거리|하늘|바다|산|풍경|전경|마을|건물|들판|우주", "와이드 설정샷 · 드론처럼 천천히 앞으로"),
    (r"무대|공연|관객|군중|사람들", "와이드 · 낮은 앵글 · 천천히 크레인 업"),
    (r"쓰러|놀라|충격|폭발|번개|갑자기", "핸드헬드 · 빠른 줌 인 · 약간 흔들림"),
]
SOUND_RULES = [
    (r"비가|비 오|비오|빗|폭우|장마", "빗소리"), (r"바다|파도", "파도 소리"), (r"바람|들판|산", "바람 소리"),
    (r"도시|거리|차|자동차", "도시 소음 · 멀리 차 소리"), (r"밤|새벽|조용", "고요한 밤 공기 · 낮은 앰비언트"),
    (r"웃|기뻐|축하|파티", "웃음소리 · 밝은 리듬"), (r"울|슬프|이별|눈물", "피아노 · 느린 현악"),
    (r"무대|공연|노래|음악", "공연장 함성 · 비트"), (r"말|대화|이야기|속삭", "대사(목소리)"),
    (r"발걸음|걷|달리|달려|뛰", "발소리"), (r"문을|문이|문 열|문 닫|닫히|닫는", "문 여닫는 소리"), (r"폭발|번개|천둥|충격", "쿵 하는 효과음 · 저음"),
    (r"새|아침|숲", "새소리 · 아침 공기"), (r"카페|커피", "카페 잡음 · 잔 부딪치는 소리"),
]


def guess_camera(text, i, n):
    for pat, cam in CAMERA_RULES:
        if re.search(pat, text):
            return cam
    if i == 0:
        return "와이드 설정샷 · 천천히 앞으로(돌리 인)"
    if i == n - 1:
        return "미디엄에서 천천히 뒤로 빠짐(풀 아웃) · 마무리"
    return ["미디엄 샷 · 눈높이 · 고정", "미디엄 클로즈업 · 천천히 옆으로(패닝)", "풀샷 · 약간 낮은 앵글 · 천천히 앞으로"][i % 3]


def guess_sound(text, i, n):
    hits = [s for pat, s in SOUND_RULES if re.search(pat, text)]
    base = "배경음악 시작 · 잔잔하게" if i == 0 else ("배경음악 마무리 · 페이드 아웃" if i == n - 1 else "배경음악 이어짐")
    return " + ".join(hits[:2] + [base])


def guess_visual(text, aspect, style):
    frame = {"9:16": "세로 화면", "16:9": "가로 화면", "1:1": "정사각 화면"}.get(aspect, "")
    bits = [text.rstrip(".")]
    if style:
        bits.append(style)
    bits.append(f"{frame} 구도")
    return " · ".join(b for b in bits if b)


def build_table(text, seconds=None, aspect="9:16", style=""):
    texts = split_scenes(text)
    if not texts:
        raise ValueError("장면 글이 비었어요 — 한 줄에 한 장면씩 적어 주세요")
    n = len(texts)
    rows = []
    for i, (t, (a, b, d)) in enumerate(zip(texts, split_time(texts, seconds))):
        rows.append({"n": i + 1, "start": a, "end": b, "dur": d, "text": t,
                     "visual": guess_visual(t, aspect, style), "sound": guess_sound(t, i, n),
                     "camera": guess_camera(t, i, n)})
    return rows


# ── 저장 · 읽기 ─────────────────────────────────────────
def slugify(title):
    s = re.sub(r"[^a-z0-9]+", "-", (title or "").lower()).strip("-")[:40]
    return f"{datetime.now():%Y-%m-%d}-{s or 'board'}"


def new_slug(title):
    base = slugify(title)
    slug, k = base, 2
    while (BOARDS / slug).exists():
        slug, k = f"{base}-{k}", k + 1
    return slug


def path_of(slug):
    if not SLUG_RE.match(slug or ""):
        raise ValueError(f"잘못된 보드 이름: {slug}")
    return BOARDS / slug


def load(slug):
    b = read_json(path_of(slug) / "board.json", None)
    if b is None:
        raise ValueError(f"없는 보드: {slug}")
    return b


def save(b):
    b["updated"] = datetime.now().isoformat(timespec="seconds")
    write_json(path_of(b["slug"]) / "board.json", b)
    rebuild_index()
    return b


def rebuild_index():
    items = []
    for f in sorted(BOARDS.glob("*/board.json"), reverse=True):
        b = read_json(f, {})
        if not b.get("slug"):
            continue
        sc = b.get("scenes", [])
        thumb = next((s.get(k, {}).get("file") for k in ("image",) for s in sc if s.get(k, {}).get("file")), None) \
            or next((s["blockout"] for s in sc if s.get("blockout")), None)
        items.append({"slug": b["slug"], "title": b.get("title"), "stage": b.get("stage"), "scenes": len(sc),
                      "seconds": b.get("seconds"), "updated": b.get("updated"), "thumb": thumb, "aspect": b.get("aspect"),
                      "mode": (b.get("flow") or {}).get("mode", "film"), "shotlist": b.get("shotlist"), "animatic": (b.get("animatic") or {}).get("file"), "final": b.get("final"),
                      "done": {k: sum(1 for s in sc if (s.get(k) or {}).get("file")) for k in ("image", "video")}})
    write_json(BOARDS / "index.json", {"boards": items})
    return items


def create(text, seconds=None, aspect="16:9", title="", style=""):
    if aspect not in ASPECTS:
        raise ValueError(f"화면 비율은 {', '.join(ASPECTS)} 중 하나")
    seconds = float(seconds) if seconds else None
    if seconds is not None and not 3 <= seconds <= 600:
        raise ValueError("전체 길이는 3~600초")
    rows = build_table(text, seconds, aspect, style.strip()[:200])
    title = (title or rows[0]["text"])[:60]
    slug = new_slug(title if re.search(r"[a-zA-Z]", title) else "")
    total = rows[-1]["end"]
    b = {"slug": slug, "title": title, "created": datetime.now().isoformat(timespec="seconds"), "aspect": aspect,
         "style": style.strip()[:200], "seconds": total, "source_text": text[:20000], "stage": "edit",
         "image_model": IMAGE_MODEL, "video_model": DEFAULT_VIDEO_MODEL, "flow": flow_patch({}, {}), "scenes": rows}
    return save(b)


# ── 🎬 영상 제작(구글 Flow) 설정 · 사진 · 뮤직 채팅 ─────────────────
def flow_patch(old, p):
    """board["flow"] — 모드 · 화질 · 핀터레스트 참고 영상 · 공통 프롬프트 · 사진(얼굴/전신/일상) · 채팅."""
    f = {"mode": "film", "res": "720p", "pins": [], "prompt": "", "photos": {}, "chat": [], **(old or {})}
    if p.get("mode") in MODES:
        f["mode"] = p["mode"]
    if p.get("res") in RESOLUTIONS:
        f["res"] = p["res"]
    if isinstance(p.get("pins"), list):
        pins = [str(u).strip() for u in p["pins"] if isinstance(u, str)]
        bad = [u for u in pins if u and not PIN_RE.match(u)]
        if bad:
            raise ValueError(f"핀터레스트 링크가 아니에요: {bad[0][:80]} (pinterest.com/pin/… 또는 pin.it/…)")
        f["pins"] = list(dict.fromkeys(u for u in pins if u))[:MAX_PINS]
    if isinstance(p.get("prompt"), str):
        f["prompt"] = p["prompt"].strip()[:2000]
    return f


def flow_of(b):
    return flow_patch(b.get("flow") or {}, {})


def place_photo(slug, kind, src, via="upload"):
    """뮤직비디오 · 뮤직 채팅에 쓰는 인물 사진 → boards/<slug>/flow/<kind>.ext"""
    if kind not in PHOTO_KINDS:
        raise ValueError(f"사진 종류는 {', '.join(PHOTO_KINDS)} 중 하나")
    b = load(slug)
    src = Path(src)
    ext = src.suffix.lower()
    if ext not in IMAGE_EXT:
        raise ValueError("사진은 png · jpg · webp")
    folder = path_of(slug) / "flow"
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob(f"{kind}.*"):
        old.unlink()
    dst = folder / f"{kind}{'.jpg' if ext == '.jpeg' else ext}"
    shutil.copyfile(src, dst)
    f = flow_of(b)
    f["photos"][kind] = {"file": f"boards/{slug}/flow/{dst.name}", "via": via, "at": datetime.now().isoformat(timespec="seconds")}
    b["flow"] = f
    save(b)
    return f["photos"][kind]


def chat_add(slug, role, text, files=None, job=None, reply_to=None):
    b = load(slug)
    f = flow_of(b)
    k = 1 + max((int(m["id"][1:]) for m in f["chat"] if re.match(r"^m\d+$", m.get("id", ""))), default=0)
    m = {"id": f"m{k}", "role": role, "text": (text or "").strip()[:4000], "files": files or [],
         "at": datetime.now().isoformat(timespec="seconds")}
    if job:
        m["job"] = job
    if reply_to:
        m["reply_to"] = reply_to
    f["chat"] = (f["chat"] + [m])[-MAX_CHAT:]
    b["flow"] = f
    save(b)
    return m


def update_chat(slug, msg_id, **kw):
    b = load(slug)
    f = flow_of(b)
    for m in f["chat"]:
        if m["id"] == msg_id:
            m.update(kw)
    b["flow"] = f
    save(b)


def reply(slug, msg_id, text, files=()):
    """에이전트가 뮤직 채팅 메시지에 결과(그림·영상)를 단다 → boards/<slug>/flow/chat/<msg>-k.ext"""
    b = load(slug)
    if not any(m["id"] == msg_id for m in flow_of(b)["chat"]):
        raise ValueError(f"없는 채팅 메시지: {msg_id}")
    out = []
    folder = path_of(slug) / "flow" / "chat"
    start = len(list(folder.glob(f"{msg_id}-*"))) if folder.is_dir() else 0  # 같은 메시지에 답을 여러 번 달아도 앞 파일을 덮지 않게
    for i, src in enumerate(files, start + 1):
        src = Path(src)
        ext = src.suffix.lower()
        if ext not in IMAGE_EXT | VIDEO_EXT or not src.is_file():
            raise ValueError(f"그림·영상 파일이 아니에요: {src}")
        folder.mkdir(parents=True, exist_ok=True)
        dst = folder / f"{msg_id}-{i}{'.jpg' if ext == '.jpeg' else ext}"
        shutil.copyfile(src, dst)
        out.append(f"boards/{slug}/flow/chat/{dst.name}")
    return chat_add(slug, "flow", text, out, reply_to=msg_id)


def flow_md(b):
    """영상 제작 지시서에 넣을 설정 요약."""
    f = flow_of(b)
    lines = [f"- 모드: **{MODES[f['mode']]}** · 화질 {f['res']}"]
    for k, label in PHOTO_KINDS.items():
        ph = f["photos"].get(k)
        lines.append(f"- {label}: " + (f"`{(ROOT / ph['file']).resolve().as_posix()}`" if ph else "(없음)"))
    lines.append("- 핀터레스트 참고 영상 (보드 공통): " + (", ".join(f["pins"]) if f["pins"] else "(없음)"))
    pins = [f"장면 {s['n']} → {s['pin']}" for s in b["scenes"] if s.get("pin")]
    if pins:
        lines.append("- 장면별 핀터레스트: " + " · ".join(pins))
    lines.append("- 모든 샷 공통 프롬프트: " + (f["prompt"] or "(없음)"))
    return "\n".join(lines)


EDITABLE = {"text": 600, "visual": 1200, "sound": 400, "camera": 300, "action": 400, "pin": 300}


def update(slug, patch):
    """화면에서 고친 값 저장. patch = {"scenes": [{"n":1, "visual": "..."}], "video_model": "...", "stage": "..."}"""
    b = load(slug)
    by_n = {s["n"]: s for s in b["scenes"]}
    for p in patch.get("scenes") or []:
        s = by_n.get(int(p.get("n", 0)))
        if not s:
            continue
        for k, lim in EDITABLE.items():
            if isinstance(p.get(k), str):
                s[k] = p[k].strip()[:lim]
        for k in ("start", "end"):
            if p.get(k) is not None:
                try:
                    s[k] = round(max(0.0, float(p[k])), 1)
                except (TypeError, ValueError):
                    pass
        s["dur"] = round(max(0.5, s["end"] - s["start"]), 1)
    for s in by_n.values():  # 핀터레스트 링크가 아니면 비운다
        if s.get("pin") and not PIN_RE.match(s["pin"]):
            s["pin"] = ""
    if patch.get("video_model") in {m["id"] for m in VIDEO_MODELS}:
        b["video_model"] = patch["video_model"]
    if patch.get("video_app") in VIDEO_APPS:
        b["video_app"] = patch["video_app"]
    for app, v in (patch.get("apps") or {}).items() if isinstance(patch.get("apps"), dict) else ():
        if app in VIDEO_APPS and isinstance(v, dict) and isinstance(v.get("clip_cost"), (int, float)) and 0 < v["clip_cost"] <= 100000:
            b.setdefault("apps", {}).setdefault(app, {}).update(clip_cost=v["clip_cost"], at=datetime.now().isoformat(timespec="seconds"), by="화면")
    if isinstance(patch.get("flow"), dict):
        b["flow"] = flow_patch(b.get("flow") or {}, patch["flow"])
    if patch.get("stage") in STAGES:
        b["stage"] = patch["stage"]
    for k in ("title", "style"):
        if isinstance(patch.get(k), str):
            b[k] = patch[k].strip()[:200]
    if isinstance(patch.get("shotlist"), str) and (patch["shotlist"] == "" or SLUG_RE.match(patch["shotlist"])):
        b["shotlist"] = patch["shotlist"]  # 대본 전에 만든 샷리스트 (shotlists/<slug>)
    b["seconds"] = max((s["end"] for s in b["scenes"]), default=0)
    return save(b)


def place(slug, stage, n, src, via="upload"):
    """내려받은(또는 올린) 파일을 그 장면의 단계 결과로 넣는다 → boards/<slug>/<stage>/sceneN.ext"""
    b = load(slug)
    src = Path(src)
    ext = src.suffix.lower()
    if stage not in STAGE_EXT or ext not in STAGE_EXT[stage]:
        raise ValueError(f"{stage} 에는 {sorted(STAGE_EXT.get(stage, []))} 파일만 넣을 수 있어요")
    sc = next((s for s in b["scenes"] if s["n"] == n), None)
    if not sc:
        raise ValueError(f"장면 번호는 1~{len(b['scenes'])}")
    folder = path_of(slug) / stage
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob(f"scene{n}.*"):
        old.unlink()
    dst = folder / f"scene{n}{'.jpg' if ext == '.jpeg' else ext}"
    shutil.copyfile(src, dst)
    sc[stage] = {"file": f"boards/{slug}/{stage}/{dst.name}", "via": via, "at": datetime.now().isoformat(timespec="seconds")}
    save(b)
    return sc[stage]


def downloads_dir():
    return Path(os.environ.get("USERPROFILE") or Path.home()) / "Downloads" if os.name == "nt" else Path.home() / "Downloads"


def latest(slug, stage, n, since_min=30):
    exts = STAGE_EXT[stage]
    files = [f for f in downloads_dir().glob("*") if f.suffix.lower() in exts and f.is_file()]
    files = [f for f in files if (datetime.now().timestamp() - f.stat().st_mtime) < since_min * 60]
    if not files:
        raise ValueError(f"{downloads_dir()} 에 최근 {since_min}분 안의 {'/'.join(sorted(exts))} 파일이 없음")
    f = max(files, key=lambda x: x.stat().st_mtime)
    return place(slug, stage, n, f, f"downloads:{f.name}"), f


# ── 무료 덩어리 그림 (덩어리 모션 · Flow 장면 이미지의 구도 참고) ─────────
def blockout(slug, scenes=None):
    """카메라 구도에 맞춰 회색 덩어리(사람·땅·건물)만 그린 PNG. 크레딧 안 씀."""
    from PIL import Image, ImageDraw
    b = load(slug)
    W, H = ASPECTS.get(b.get("aspect"), (1080, 1920))
    W, H = W // 2, H // 2
    made = []
    for sc in b["scenes"]:
        if scenes and sc["n"] not in scenes:
            continue
        cam, txt = sc.get("camera", ""), sc.get("visual", "") + sc.get("text", "")
        im = Image.new("RGB", (W, H), (236, 236, 232))
        d = ImageDraw.Draw(im)
        low = "로우" in cam or "올려다" in cam
        high = "하이" in cam or "내려다" in cam
        horizon = int(H * (0.72 if low else 0.38 if high else 0.6))
        d.rectangle([0, horizon, W, H], fill=(198, 198, 192))            # 땅
        if re.search(r"도시|건물|거리|마을", txt):
            for k in range(6):
                bw = W // 7
                bh = int(H * (0.18 + 0.08 * ((k * 37) % 5)))
                d.rectangle([k * bw + 6, horizon - bh, k * bw + bw - 6, horizon], fill=(170, 170, 166))
        if re.search(r"산|들판|풍경|바다", txt):
            d.polygon([(0, horizon), (W * .3, horizon - H * .2), (W * .6, horizon - H * .08), (W, horizon - H * .25), (W, horizon)], fill=(180, 180, 175))
        # 사람 덩어리 — 구도별 크기
        if "익스트림" in cam:
            boxes = [(0.5, 0.55, 0.55)]
        elif "클로즈업" in cam:
            boxes = [(0.5, 0.62, 0.95)]
        elif "투샷" in cam or "오버숄더" in cam:
            boxes = [(0.22, 0.95, 0.9), (0.68, 0.7, 0.55)]
        elif "와이드" in cam or "설정샷" in cam:
            boxes = [(0.5, horizon / H + 0.02, 0.14)]
        elif "풀샷" in cam:
            boxes = [(0.5, horizon / H + 0.15, 0.55)]
        else:
            boxes = [(0.5, 0.98, 0.6)]
        for cx, foot, size in boxes:
            ph = H * size
            pw = ph * 0.36
            x, y = W * cx, H * foot
            head = pw * 0.42
            d.rounded_rectangle([x - pw / 2, y - ph + head * 1.25, x + pw / 2, y], radius=int(pw / 4), fill=(110, 110, 108))
            d.ellipse([x - head / 2, y - ph, x + head / 2, y - ph + head * 1.15], fill=(95, 95, 93))
        # 삼분할 안내선
        for k in (1, 2):
            d.line([(W * k / 3, 0), (W * k / 3, H)], fill=(215, 215, 210), width=1)
            d.line([(0, H * k / 3), (W, H * k / 3)], fill=(215, 215, 210), width=1)
        d.text((12, 10), f"S{sc['n']}", fill=(80, 80, 80))  # 기본 글꼴은 한글이 깨져 번호만
        folder = path_of(slug) / "blockout"
        folder.mkdir(parents=True, exist_ok=True)
        fp = folder / f"scene{sc['n']}.png"
        im.save(fp)
        sc["blockout"] = f"boards/{slug}/blockout/{fp.name}"
        made.append(fp)
    save(b)
    return made


# ── 덩어리 모션 (애니매틱) — 크레딧 안 씀 ─────────────────────
def animatic(slug, draft=False, log=print):
    """boards/<slug>/animatic.mp4. 보드 폴더의 animatic.py(장면 맞춤 3D 덩어리)가 있으면 그것으로,
    없으면 덩어리 그림(blockout)을 장면 시간만큼 천천히 밀어 들어가며 이어 붙인다."""
    folder = path_of(slug)
    b = load(slug)
    script = folder / "animatic.py"
    dst = folder / ("animatic_draft.mp4" if draft else "animatic.mp4")
    if script.is_file():
        for args in (["--stills"], ["--draft"] if draft else []):
            log("덩어리 장면 그림" if args == ["--stills"] else "덩어리 모션 렌더 (몇 분 걸려요)")
            r = subprocess.run([sys.executable, str(script), *args], cwd=str(ROOT), capture_output=True,
                               encoding="utf-8", errors="replace")
            if r.returncode != 0:
                raise ValueError("animatic.py 실패: " + (r.stderr or r.stdout)[-400:])
        b = load(slug)  # --stills 가 blockout 칸을 채웠다
    else:
        if not all(s.get("blockout") and (ROOT / s["blockout"]).is_file() for s in b["scenes"]):
            log("덩어리 그림 만들기")
            blockout(slug)
            b = load(slug)
        W, H = ASPECTS.get(b.get("aspect"), (1080, 1920))
        W, H = (W // 3, H // 3) if draft else (W * 2 // 3, H * 2 // 3)
        W, H = W - W % 2, H - H % 2
        ins, flt, cat = [], [], ""
        for i, s in enumerate(b["scenes"]):
            fr = max(1, round(s["dur"] * 24))
            ins += ["-loop", "1", "-t", f"{s['dur']:.2f}", "-i", str(ROOT / s["blockout"])]
            flt.append(f"[{i}:v]scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},"
                       f"zoompan=z='1+0.12*on/{fr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={fr}:s={W}x{H}:fps=24,"
                       f"setsar=1,trim=end_frame={fr}[v{i}]")
            cat += f"[v{i}]"
        flt.append(cat + f"concat=n={len(b['scenes'])}:v=1:a=0[v]")
        log("덩어리 그림 이어 붙이기")
        r = subprocess.run([ffmpeg(), "-y", *ins, "-filter_complex", ";".join(flt), "-map", "[v]",
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23", str(dst)],
                           capture_output=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            raise ValueError("ffmpeg 실패: " + r.stderr[-400:])
    if not dst.is_file():
        raise ValueError("animatic.mp4 가 만들어지지 않았어요")
    b["animatic"] = {"file": f"boards/{slug}/{dst.name}", "via": "animatic.py" if script.is_file() else "blockout",
                     "at": datetime.now().isoformat(timespec="seconds"), "draft": bool(draft)}
    if b.get("stage") in ("table", "edit"):
        b["stage"] = "motion"
    save(b)
    return dst


# ── 이어 붙이기 ─────────────────────────────────────────
def ffmpeg():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise ValueError("ffmpeg 이 없어요 (pip install imageio-ffmpeg)")


def probe(path):
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(path)], capture_output=True, encoding="utf-8", errors="replace")
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 5.0
    return {"dur": dur, "audio": bool(re.search(r"Stream #.*Audio:", r.stderr))}


def set_song(slug, file, bpm=None, beat=0.0, sfx=0.22):
    """완성 영상에 깔 노래. file = 드라이브 music 폴더의 파일 이름 (PC마다 폴더가 달라 이름만 적는다)."""
    name = Path(file).name
    if not (MUSIC / name).is_file():
        raise ValueError(f"노래 파일이 없어요: {MUSIC / name}")
    if bpm is not None and bpm <= 0:
        raise ValueError("bpm 은 0보다 커야 해요")
    b = load(slug)
    b["song"] = {"file": name, "bpm": bpm, "beat": beat, "sfx": sfx}
    save(b)
    return b["song"]


def song_cuts(b):
    """노래에 맞춘 [(영상 파일, 시작, 끝)] — 장면표 시간대로, bpm 이 있으면 컷을 가장 가까운 박자로 옮긴다.
    장면 1부터 영상이 끊기지 않는 데까지만. covered_by 장면은 앞 영상이 이어서 채운다."""
    song, clips = b["song"], []
    for s in b["scenes"]:
        f = (s.get("video") or {}).get("file")
        if f and (ROOT / f).is_file():
            clips.append([ROOT / f, s["start"], s["end"]])
        elif s.get("covered_by") and clips:
            clips[-1][2] = s["end"]
        else:
            break
    if not clips:
        raise ValueError("장면 1 영상이 없어 노래에 맞출 수 없어요")
    if song.get("bpm"):
        step, beat = 60 / song["bpm"], song.get("beat") or 0
        for a, c in zip(clips, clips[1:]):
            a[2] = c[1] = beat + round((c[1] - beat) / step) * step
    return [tuple(c) for c in clips]


def run_ffmpeg(*args):
    r = subprocess.run([ffmpeg(), "-y", "-v", "error", *map(str, args)], capture_output=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise ValueError("ffmpeg 실패: " + r.stderr[-400:])


def join_song(slug, log=print):
    """장면을 노래 시간대로 잘라 붙이고 노래를 깐다 → final_mv.mp4. 장면마다 따로 인코딩해 메모리를 적게 쓴다."""
    b = load(slug)
    folder, song, fps = path_of(slug), b["song"], 24
    mp3 = MUSIC / song["file"]
    if not mp3.is_file():  # 노래 없이 조용히 만들지 않는다
        raise ValueError(f"노래 파일이 없어요: {mp3}")
    cuts = song_cuts(b)
    W, H = ASPECTS.get(b.get("aspect"), (1080, 1920))
    tmp = folder / "_tmp" / "join"
    tmp.mkdir(parents=True, exist_ok=True)
    ins, flt, cat = [], [], ""
    for i, (v, t0, t1) in enumerate(cuts):
        # 클립이 조금 짧으면 마지막 프레임을 잡아 둔다. 프레임 수로 잘라 뒤로 갈수록 밀리지 않게
        run_ffmpeg("-i", v, "-an", "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={fps},setsar=1,tpad=stop=-1:stop_mode=clone",
                   "-frames:v", round(t1 * fps) - round(t0 * fps), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", tmp / f"{i:02d}.mp4")
        log(f"장면 영상 {i + 1}/{len(cuts)}")
        d = t1 - t0
        if probe(v)["audio"]:
            ins += ["-vn", "-i", v]
        else:
            ins += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
        flt.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo,apad,atrim=0:{d:.4f},asetpts=PTS-STARTPTS[a{i}]")
        cat += f"[a{i}]"
    n, total = len(cuts), cuts[-1][2]
    flt += [f"{cat}concat=n={n}:v=0:a=1,volume={song.get('sfx', 0.22)}[sfx]",
            f"[{n}:a]aresample=44100,aformat=channel_layouts=stereo,apad,atrim=0:{total:.4f},afade=t=out:st={max(0, total - 3):.3f}:d=3[song]",
            "[song][sfx]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95:level=disabled[a]"]
    run_ffmpeg(*ins, "-i", mp3, "-filter_complex", ";".join(flt), "-map", "[a]", "-c:a", "aac", "-b:a", "192k", tmp / "mix.m4a")
    (tmp / "list.txt").write_text("".join(f"file '{i:02d}.mp4'\n" for i in range(n)), encoding="utf-8")
    run_ffmpeg("-f", "concat", "-i", tmp / "list.txt", "-i", tmp / "mix.m4a", "-map", "0:v", "-map", "1:a", "-c", "copy",
               "-movflags", "+faststart", tmp / "out.mp4")
    out = folder / "final_mv.mp4"
    os.replace(tmp / "out.mp4", out)
    shutil.rmtree(tmp)
    b = load(slug)  # 인코딩하는 동안 화면에서 고친 값을 덮지 않게
    b["final"] = f"boards/{slug}/{out.name}"
    b["stage"] = "done"
    save(b)
    return out


def join(slug):
    b = load(slug)
    if b.get("song"):
        return join_song(slug)
    folder = path_of(slug)
    vids = [ROOT / s["video"]["file"] for s in b["scenes"] if (s.get("video") or {}).get("file")]
    vids = [v for v in vids if v.is_file()]
    if not vids:
        raise ValueError("이어 붙일 장면 영상이 없어요")
    W, H = ASPECTS.get(b.get("aspect"), (1080, 1920))
    ins, flt, cat = [], [], ""
    for i, v in enumerate(vids):
        ins += ["-i", str(v)]
        info = probe(v)
        flt.append(f"[{i}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps=30,setsar=1[v{i}]")
        # 소리 없는 클립(Kling 등)은 같은 길이의 무음을 채워, 소리 있는 클립(Muse Video 2 등)의 소리를 살린다
        if info["audio"]:
            flt.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo[a{i}]")
        else:
            flt.append(f"anullsrc=r=44100:cl=stereo,atrim=duration={info['dur']:.3f}[a{i}]")
        cat += f"[v{i}][a{i}]"
    flt.append(cat + f"concat=n={len(vids)}:v=1:a=1[v][a]")
    out = folder / "final.mp4"
    cmd = [ffmpeg(), "-y", *ins, "-filter_complex", ";".join(flt), "-map", "[v]", "-map", "[a]",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(out)]
    r = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise ValueError("ffmpeg 실패: " + r.stderr[-400:])
    b["final"] = f"boards/{slug}/final.mp4"
    b["stage"] = "done"
    save(b)
    return out


def table_md(b):
    rows = ["| # | 시간 | 화면 | 소리 | 카메라 구도 | 동작(뮤비) |", "|---|---|---|---|---|---|"]
    for s in b["scenes"]:
        rows.append(f"| {s['n']} | {s['start']:g}–{s['end']:g}초 ({s['dur']:g}초) | {s['visual']} | {s['sound']} | {s['camera']} | {s.get('action') or ''} |")
    return "\n".join(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new"); p.add_argument("--file", required=True); p.add_argument("--seconds", type=float)
    p.add_argument("--aspect", default="16:9"); p.add_argument("--title", default=""); p.add_argument("--style", default="")
    p.add_argument("--shotlist", default="")
    p = sub.add_parser("show"); p.add_argument("slug")
    p = sub.add_parser("set"); p.add_argument("slug"); p.add_argument("--scene", type=int, required=True)
    for k in ("text", "visual", "sound", "camera", "action"):
        p.add_argument(f"--{k}")
    p.add_argument("--start", type=float); p.add_argument("--end", type=float)
    p = sub.add_parser("place"); p.add_argument("slug"); p.add_argument("--stage", required=True, choices=list(STAGE_EXT))
    p.add_argument("--scene", type=int, required=True); p.add_argument("--file", required=True); p.add_argument("--via", default="cli")
    p = sub.add_parser("latest"); p.add_argument("slug"); p.add_argument("--stage", required=True, choices=list(STAGE_EXT))
    p.add_argument("--scene", type=int, required=True); p.add_argument("--minutes", type=int, default=30)
    p = sub.add_parser("blockout"); p.add_argument("slug"); p.add_argument("--scenes")
    p = sub.add_parser("join"); p.add_argument("slug")
    p = sub.add_parser("song"); p.add_argument("slug"); p.add_argument("--file", required=True)
    p.add_argument("--bpm", type=float); p.add_argument("--beat", type=float, default=0.0); p.add_argument("--sfx", type=float, default=0.22)
    p = sub.add_parser("animatic"); p.add_argument("slug"); p.add_argument("--draft", action="store_true")
    p = sub.add_parser("stage"); p.add_argument("slug"); p.add_argument("stage", choices=STAGES)
    p = sub.add_parser("cost"); p.add_argument("slug")
    p = sub.add_parser("covered"); p.add_argument("slug"); p.add_argument("--scene", type=int, required=True); p.add_argument("--by", type=int, required=True)
    p = sub.add_parser("daily"); p.add_argument("slug")
    p = sub.add_parser("mode"); p.add_argument("slug"); p.add_argument("mode", choices=list(MODES))
    p = sub.add_parser("appcost"); p.add_argument("slug"); p.add_argument("app", choices=list(VIDEO_APPS)); p.add_argument("credits", type=float)
    p = sub.add_parser("balance"); p.add_argument("app", choices=list(VIDEO_APPS)); p.add_argument("value", type=int)
    p = sub.add_parser("balances")
    p = sub.add_parser("reply"); p.add_argument("slug"); p.add_argument("--msg", required=True); p.add_argument("--text", required=True)
    p.add_argument("--file", action="append", default=[])
    a = ap.parse_args()
    try:
        if a.cmd == "new":
            b = create(Path(a.file).read_text(encoding="utf-8"), a.seconds, a.aspect, a.title, a.style)
            if a.shotlist:
                b = update(b["slug"], {"shotlist": a.shotlist})
            print(b["slug"]); print(table_md(b))
        elif a.cmd == "show":
            b = load(a.slug); print(f"{b['title']} · {b['aspect']} · {b['seconds']:g}초 · 단계 {b['stage']} · 영상 모델 {b['video_model']}")
            print(table_md(b)); print(); print(flow_md(b)); print(); print(estimate_md(b))
        elif a.cmd == "set":
            p = {"n": a.scene, **{k: getattr(a, k) for k in ("text", "visual", "sound", "camera", "action", "start", "end") if getattr(a, k) is not None}}
            b = update(a.slug, {"scenes": [p]}); print(table_md(b))
        elif a.cmd == "place":
            print(place(a.slug, a.stage, a.scene, a.file, a.via))
        elif a.cmd == "latest":
            info, f = latest(a.slug, a.stage, a.scene, a.minutes); print(f"{f.name} → {info['file']}")
        elif a.cmd == "blockout":
            for f in blockout(a.slug, [int(x) for x in a.scenes.split(",")] if a.scenes else None):
                print(f)
        elif a.cmd == "join":
            print(join(a.slug))
        elif a.cmd == "song":
            print(json.dumps(set_song(a.slug, a.file, a.bpm, a.beat, a.sfx), ensure_ascii=False))
        elif a.cmd == "animatic":
            print(animatic(a.slug, a.draft))
        elif a.cmd == "cost":
            print(estimate_md(load(a.slug)))
        elif a.cmd == "covered":
            covered(a.slug, a.scene, a.by); print(f"장면 {a.scene} ← 장면 {a.by} 영상에 포함")
        elif a.cmd == "daily":
            print(json.dumps(daily_plan(load(a.slug)), ensure_ascii=False))
        elif a.cmd == "appcost":
            print(json.dumps(set_app_cost(a.slug, a.app, a.credits), ensure_ascii=False))
        elif a.cmd == "balance":
            print(json.dumps(record_balance(a.app, a.value) or {"note": "myfolder 잔액 파일이 없어 기록만 건너뜀"}, ensure_ascii=False))
        elif a.cmd == "balances":
            print(json.dumps(free_balances(), ensure_ascii=False, indent=1))
        elif a.cmd == "mode":
            print(update(a.slug, {"flow": {"mode": a.mode}})["flow"]["mode"])
        elif a.cmd == "reply":
            print(reply(a.slug, a.msg, a.text, a.file)["id"])
        elif a.cmd == "stage":
            update(a.slug, {"stage": a.stage}); print(a.stage)
    except ValueError as e:
        print(f"오류: {e}")
        sys.exit(2)
