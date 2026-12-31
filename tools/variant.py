"""생성 버전(variant) — 영상마다 이야기 형식 · 모션그래픽 · 배경음악 · 목소리 · AI 재료 경로를 바꾼다.

  python tools/variant.py            다음 버전 하나 뽑아서 출력 (최근 영상과 겹치지 않게)
  python tools/variant.py --list     고를 수 있는 프리셋 목록

server.py 가 영상 준비를 시작할 때 pick() 으로 뽑아 프롬프트에 넣고, video.json 의 "variant" 를 render.py 가 읽는다.
"""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import JOBS, VIDEOS, read_json  # noqa: E402

# 이야기 형식 — 같은 주제라도 말하는 틀을 바꾼다
ANGLES = {
    "docu": {"label": "원인 추적 다큐", "example": "새벽 4시, 텅 빈 편의점. 이 가게는 왜 사람이 없어도 돌아갈까요?", "guide": "한 장면(사람·사건)으로 시작해 '왜 이렇게 됐나'를 단서처럼 하나씩 추적하고 마지막에 원인을 드러내기"},
    "story": {"label": "한 사람의 이야기", "example": "서른둘 민지 씨는 회사에서 잘린 날, 노트북 하나로 다시 시작했습니다.", "guide": "실제 사례 한 사람을 따라가며 위기 → 선택 → 변화로 풀고, 주제의 큰 그림을 그 사람 눈높이에서 보여 주기"},
    "top": {"label": "카운트다운 TOP 5", "example": "5위부터 갑니다. 1위는 아마 처음 들어 보실 거예요.", "guide": "5위 → 1위로 갈수록 의외성이 커지게, 순위마다 근거 숫자 하나와 장면 하나"},
    "myth": {"label": "오해 vs 사실", "example": "'AI가 일자리를 뺏는다' — 절반은 틀렸습니다.", "guide": "다들 믿는 오해 3~4개를 하나씩 뒤집고, 마지막에 진짜로 중요한 것 하나를 남기기"},
    "future": {"label": "10년 뒤로 가는 여행", "example": "2036년 아침 7시, 당신의 알람은 누가 맞춰 줄까요?", "guide": "지금 → 3년 뒤 → 10년 뒤를 시간 여행처럼 보여 주되 확인된 사실과 전망을 분명히 구분하기"},
}

# 모션그래픽 형식 — motion.py 의 STYLES 와 짝을 이룬다
MOTIONS = {
    "neon": {"label": "네온 팝", "example": "유튜브 IT 리뷰 · 트렌드 소개", "desc": "보라·분홍 빛 · 톡 튀어 오르는 글자 · 사선 와이프"},
    "glitch": {"label": "글리치 사이버", "example": "해킹 · 보안 · 게임 · 미스터리", "desc": "검정 배경 · RGB 어긋남 · 날카로운 컷"},
    "kinetic": {"label": "키네틱 타이포", "example": "숫자 랭킹 · 강한 주장 · 동기부여", "desc": "강한 색 면 · 쾅 내려찍는 글자 · 색 블록 전환"},
    "cinema": {"label": "시네마 다큐", "example": "역사 · 인물 이야기 · 감성 다큐", "desc": "레터박스 · 명조 글자 · 따뜻한 톤 · 천천히 디졸브"},
    "blueprint": {"label": "블루프린트", "example": "원리 설명 · 과학 · 경제 구조", "desc": "남색 바탕 · 옆에서 밀려오는 글자 · 패널 슬라이드"},
}

# 배경음악 — render.py 가 직접 합성 (저작권 없음). AI 음악 파일이 있으면 그걸 쓴다
MUSICS = {
    "lofi": {"label": "로파이 테크 100bpm", "example": "차분한 설명 · 공부 영상", "desc": "Am-F-C-G 패드 · 아르페지오 · 부드러운 킥"},
    "synthwave": {"label": "신스웨이브 116bpm", "example": "테크 · 미래 · 레트로", "desc": "Dm-Bb-F-C 톱니 베이스 · 8비트 아르페지오 · 스네어"},
    "ambient": {"label": "앰비언트 72bpm", "example": "다큐 · 감성 · 진지한 주제", "desc": "Cmaj7-Am7-Fmaj7-G 긴 패드 · 드럼 없음 · 잔잔"},
    "house": {"label": "업비트 하우스 124bpm", "example": "밝은 정보 · 랭킹 · 꿀팁", "desc": "C-G-Am-F 4비트 킥 · 오프비트 하이햇 · 클랩"},
    "trap": {"label": "트랩 140bpm", "example": "강한 텐션 · 반전 · 스포츠", "desc": "Fm-Db-Ab-Eb 808 서브 · 하이햇 롤 · 하프타임"},
}

# 목소리 — 일레븐랩스 우선 (ELEVENLABS_API_KEY 또는 ego 브라우저 로그인), 안 되면 edge-tts 로 대신
VOICES = {
    "bright_f": {"label": "밝은 20대 여성", "example": "안녕하세요! 오늘은 정말 재밌는 이야기 들고 왔어요.", "eleven": {"hint": "young bright female, energetic", "names": ["Yeonhee", "Jessica", "Laura"]},
                 "edge": {"name": "ko-KR-SunHiNeural", "pitch": "+3Hz"}, "speed": 1.08},
    "calm_m": {"label": "차분한 남성 내레이터", "example": "이 이야기는 아주 작은 질문 하나에서 시작됩니다.", "eleven": {"hint": "calm deep male narrator", "names": ["Brian", "Daniel", "George"]},
               "edge": {"name": "ko-KR-InJoonNeural", "pitch": "-2Hz"}, "speed": 1.0},
    "news_m": {"label": "또렷한 뉴스 앵커(남)", "example": "지난달 기준, 국내 이용자는 천만 명을 넘었습니다.", "eleven": {"hint": "clear confident male news anchor", "names": ["Eric", "Chris", "Liam"]},
               "edge": {"name": "ko-KR-HyunsuMultilingualNeural", "pitch": "+0Hz"}, "speed": 1.05},
    "warm_f": {"label": "따뜻한 여성 진행자", "example": "오늘도 와 주셔서 고마워요. 천천히 같이 알아볼게요.", "eleven": {"hint": "warm friendly female host", "names": ["Sarah", "Matilda", "Alice"]},
               "edge": {"name": "ko-KR-SunHiNeural", "pitch": "-3Hz"}, "speed": 1.0},
    "hype_m": {"label": "텐션 높은 유튜버(남)", "example": "와, 이거 진짜 미쳤습니다. 끝까지 보세요!", "eleven": {"hint": "energetic hyped young male youtuber", "names": ["Will", "Charlie", "Callum"]},
               "edge": {"name": "ko-KR-InJoonNeural", "pitch": "+4Hz"}, "speed": 1.12},
}

# 영상 재료 비율
ROUTES = {
    "pexels": {"label": "Pexels 실사 위주", "graphic": 20, "example": "여행 · 생활 · 사람 이야기", "plan": "거의 모든 장면에 Pexels 영상을 깔고 그래픽은 그 위에 얹는다"},
    "balance": {"label": "실사 + 그래픽 반반", "graphic": 50, "example": "대부분의 정보 영상", "plan": "이야기 장면은 Pexels 영상, 숫자·비교·흐름 장면은 움직이는 그라데이션 배경의 전면 그래픽"},
    "graphic": {"label": "모션그래픽 위주", "graphic": 75, "example": "숫자 · 비교 · 원리 설명", "plan": "그래픽 장면이 60% 이상. 오프닝·전환·엔딩에만 Pexels 영상"},
}

# 스타일마다 어울리는 강조색 쌍
PALETTES = {
    "neon": [("#ff3d6e", "#7c5cff"), ("#00c2ff", "#a64dff"), ("#ff5a36", "#7c5cff")],
    "glitch": [("#00ff9c", "#ff2bd6"), ("#39ff14", "#00e5ff"), ("#ff3b3b", "#00e5ff")],
    "kinetic": [("#ffd400", "#ff3d00"), ("#00e0b8", "#ff2e63"), ("#ff8a00", "#3a86ff")],
    "cinema": [("#ffb347", "#c0392b"), ("#e8c07d", "#8e44ad"), ("#f4a261", "#2a9d8f")],
    "blueprint": [("#4fc3f7", "#ffca28"), ("#80deea", "#ff7043"), ("#90caf9", "#ffee58")],
}

KINDS = {"angle": ANGLES, "motion": MOTIONS, "music": MUSICS, "voice": VOICES, "route": ROUTES}


def _history():
    """최근 생성 버전 (최신 순). 준비 중인 작업과 완성된 영상 모두."""
    out = {}
    for f in [*JOBS.glob("*.json"), *VIDEOS.glob("*/video.json")]:
        d = read_json(f) or {}
        v = d.get("variant")
        if isinstance(v, dict) and d.get("status") != "failed":
            out[v.get("version")] = v
    return [out[k] for k in sorted(out, key=lambda x: int(x or 0), reverse=True)]


def pick(overrides=None, seed=None):
    """최근 영상에 쓴 값은 피해서 하나씩 고른다. overrides 로 특정 값 고정 가능."""
    rng = random.Random(seed)
    hist = _history()
    v = {"version": int(hist[0].get("version") or 0) + 1 if hist else 1}
    for kind, table in KINDS.items():
        want = (overrides or {}).get(kind)
        if want in table:
            v[kind] = want
            continue
        used = {h.get(kind) for h in hist[:1 if kind == "route" else 3]}
        v[kind] = rng.choice([k for k in table if k not in used] or list(table))
    v["accent"], v["accent2"] = rng.choice(PALETTES[v["motion"]])
    v["seed"] = rng.randint(1, 9999)
    return v


def describe(v):
    out = {k: t[v[k]]["label"] for k, t in KINDS.items() if v.get(k) in t}
    if v.get("eleven"):  # 사용자가 고른 일레븐랩스 목소리
        out["voice"] = f"{v['eleven'].get('name')} (일레븐랩스)"
    return out


def prompt_block(v):
    """prepare.md 의 {{VARIANT}} 자리."""
    L = describe(v)
    return "\n".join([
        f"- 생성 버전 **v{v['version']}** — 아래 값은 바꾸지 않는다",
        f"- 이야기 형식 `{v['angle']}` {L['angle']}: {ANGLES[v['angle']]['guide']}",
        f"- 모션그래픽 `{v['motion']}` {L['motion']}: {MOTIONS[v['motion']]['desc']}",
        f"- 배경음악 `{v['music']}` {L['music']} · 목소리 `{v['voice']}` {L['voice']} (렌더러가 처리)",
        f"- 영상 재료 `{v['route']}` {L['route']}: {ROUTES[v['route']]['plan']}",
        "", "video.json 의 `variant` 에 그대로 넣을 JSON:", "```json", json.dumps(v, ensure_ascii=False), "```"])


def catalog():
    """사이트의 스타일 고르기 카드 — 이름 · 설명 · 예시."""
    keep = ("label", "desc", "guide", "plan", "example", "graphic")
    out = {k: {kk: {x: vv[x] for x in keep if x in vv} for kk, vv in t.items()} for k, t in KINDS.items()}
    for kk, vv in out["motion"].items():
        vv["palette"] = PALETTES[kk][0]
    return out


if __name__ == "__main__":
    if "--list" in sys.argv:
        print(json.dumps(catalog(), ensure_ascii=False, indent=2))
    else:
        v = pick()
        print(json.dumps({**v, "labels": describe(v)}, ensure_ascii=False, indent=2))
