"""makelong 로컬 서버 — 롱폼 영상 제작 작업실.   python server.py → http://localhost:8773

  GET  /api/videos /api/video?slug= /api/jobs /api/variants /api/health
  POST /api/refs     {"topic"}                                     제미나이가 찾은 유튜브 조회수 상위 5개
  POST /api/meta     {"topic"}   메타AI로 인스타·페이스북·쓰레드 게시물 찾기 → {"text"} (리눅스 Claude in Chrome · 윈도우 ego)
  POST /api/make     {"topic"?, "refs"?: [url], "refs_mode"?: auto|pick|none, "minutes", "variant", "review"?, "meta"?: 붙여넣은 메타 AI 답}  버튼 한 번 → Paseo로 Claude 실행
                     주제·참조 영상이 비면 알아서 고르고, 준비가 끝나면 이어서 렌더까지 (review=true 면 렌더 전에 멈춤)
                     "script" 를 주면 주제 대신 그 대본으로 만든다 (topic 은 제목 · prompts/script.md)
                     "template": {"url", "aspects": [structure|pace|captions|look|footage|audio|tone], "strength": close|light, "note"}
                       → 에이전트가 그 영상의 형식을 먼저 분석해 같은 틀로 만든다 (makeshort 의 숏폼 템플릿과 같은 방식)
                     "materials": {"batch", "files": [{"file", "role": auto|use|style|content, "note"}], "links": [url], "brief"}
                       → 올린 자료(템플릿·사진·영상·문서·링크)를 에이전트가 먼저 보고 기획서(research/plan.md)를 쓴 뒤 만든다
                     "motionzip": {"url"}   MotionZip(8765)에서 고른 링크 (/p/<id> 프롬프트 · /#v=<id> 내 영상) · {"auto": true} 는 에이전트가 목록에서 자동 선정
                       → 에이전트가 그 모션그래픽을 분석해 색 · 움직임 · 전환 · 배경 효과를 맞춘다 (지시서 Z 단계)
                     "presenter": {"batch", "front", "face", "back", "name", "style": prompt|general|product, "amount": few|half|most, "ai", "consent"}
                       → 인물 사진으로 강사를 만들어 화면에서 프롬프트·내용을 설명하게 한다 (tools/presenter.py)
  GET  /api/motionzip?url= (또는 ?auto=1)   MotionZip 링크 확인 → {"title", "cat", "kind", "prompt", "image"}
  POST /api/upload?batch=&name=   (본문 = 파일, Content-Type: application/octet-stream, X-Makelong-Upload: 1)  참고 자료·인물 사진 올리기
  POST /api/cast/start   {"plan": {"meta": 3, "gemini": 2, "chatgpt": 1, "adot": 1}}   AI 강사 후보(20대 여성 가상 인물) 만들기 → {"set", "candidates"}
  POST /api/cast/change  {"set", "id", "persona"?}   그 후보를 다른 인물로 다시 만들기
  POST /api/cast/animate {"set", "id", "source": meta|gemini, "seconds"?}   그 후보를 짧게 움직이는 영상으로 (제미나이 720p 초당 약 0.07달러)
  GET  /api/cast/all   지금까지 만든 강사 전부 (보관함) · POST /api/cast/delete {"set", "id"}   보관함에서 지우기
  GET  /api/cast?set=   후보 상태 · GET /api/cast/img?set=&id=   후보 그림 (배경 뺀 것이 있으면 그것) · GET /api/cast/anim?set=&id=   움직이는 영상
                     /api/make 의 "presenter": {"ai_cast": {"set", "id"}, ...} → 고른 AI 강사가 설명자로 나온다
  POST /api/channel  {"url"}                                       유튜브 채널 링크 → 채널 id · 이름 (업로드 화면 열기용)
  POST /api/render   {"slug"}                                      준비된 영상을 이 PC에서 렌더

장면 보드 (board.html · higsmake 와 같은 흐름 → 마지막 영상 제작은 구글 Flow · tools/board.py · tools/shotlist.py)
  POST /api/board/daily {slug, on, mode, confirm, consent} — 🆓 날마다 무료 크레딧으로 만들기
  POST /api/job/cancel {id} — ⏹ 작업 취소 (에이전트 멈춤 · 렌더 끄기)
  GET  /api/boards · /api/board?slug= · /api/board/options · /api/shotlists · /api/shotlist?slug= · /api/shotlist/options
  POST /api/shotlist/new|add|save   샷리스트 (대본 전 인물 · 소품 · 배경)      POST /api/shotlist/fill {"slug"}  Claude 가 줄거리에서 채움
  POST /api/shotlist/images {"slug", "pins"?}   구글 Flow · Nano Banana 3 로 샷 참고 그림
  POST /api/board/script {"shotlist", "seconds", "aspect", "mode", "note"}   Claude 가 줄거리 + 샷리스트로 대본(장면 글) → 장면표
  POST /api/board/new|save|refine|blockout|animatic|join   장면표 · 덩어리 모션 (higsmake 와 같음)
  POST /api/board/flow {"slug", "model"}      🎬 영상 제작 — Nano Banana 3 → Veo 3.1 → (몫이 떨어지면) Omni 1.2 Flash → final.mp4
  POST /api/board/mv   {"slug"}               🎵 뮤직비디오 — Omni 1.2 Ingredients · 얼굴/전신 사진 · 720p · 프레임별 동작 → Animate
  POST /api/board/chat {"slug", "text", "kind": image|video, "photos": [face|body|daily]}   Flow 뮤직 채팅 한 마디 → 에이전트가 만들어 답을 단다
  POST /api/board/photo_from {"slug", "file", "kind"}   채팅 답 그림을 얼굴 · 전신 · 일상 사진 칸에 넣기
  PUT  /api/board/file?slug=&stage=image|video&scene=N&name= · ?slug=&stage=photo&kind=face|body|daily&name= · /api/shotlist/file?slug=&item=&shot=&name=
       (본문 = 파일, X-Makelong-Upload: 1)

환경변수: MAKELONG_HOST(127.0.0.1) · MAKELONG_PORT(8773) · MAKELONG_PROVIDER(claude) · MAKELONG_MODE(auto | default)
"""
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime
import platform
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

sys.path.insert(0, str(Path(__file__).parent / "tools"))
import elevoices  # noqa: E402
import variant as variants  # noqa: E402
from check import problems  # noqa: E402
from common import JOBS, LOCAL, ROOT, SLUG_RE, VIDEOS, browser, read_json, write_json  # noqa: E402
from job import ACTIVE, update  # noqa: E402
from refs import channel, find, video_id  # noqa: E402
import meta_search  # noqa: E402
import motionzip  # noqa: E402
import board as boardtool  # noqa: E402
import shotlist as shottool  # noqa: E402

HOST = os.environ.get("MAKELONG_HOST", "127.0.0.1")
PORT = int(os.environ.get("MAKELONG_PORT", "8773"))
PROVIDER = os.environ.get("MAKELONG_PROVIDER", "claude")
MODE = os.environ.get("MAKELONG_MODE", "auto")  # 결제가 아니면 묻지 않고 진행 (사용자 지시 2026-12-01). default = 매번 허가
MINUTES = (3, 5, 8, 12, 15)
PUBLIC = re.compile(r"^/(?:|index\.html|video\.html|board\.html|favicon\.ico|assets/[\w.-]+|docs/[\w.-]+|videos/[\w-]+/(?:final\.mp4|thumb\.jpg|captions\.srt|stills/s\d+\.jpg|presenter/[\w-]+\.png)|boards/[\w-]+/(?:(?:blockout|image|video)/scene\d+\.(?:png|jpg|webp|mp4|mov|webm)|flow/(?:face|body|daily)\.(?:png|jpg|webp)|flow/chat/m\d+-\d+\.(?:png|jpg|webp|mp4|mov|webm)|(?:animatic|animatic_draft|final|final_mv)\.mp4)|shotlists/[\w-]+/ref/[\w-]+\.(?:png|jpg|webp))$")
UPLOADS = LOCAL / "uploads"  # 만들기 전에 올린 자료 → 만들기를 누르면 작업 폴더(tmp/<job>)로 옮긴다
BATCH_RE = re.compile(r"^[a-z0-9]{12,32}$")
FILE_KINDS = {
    "image": {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"},
    "video": {".mp4", ".mov", ".webm", ".mkv", ".m4v", ".avi"},
    "audio": {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"},
    "doc": {".pdf", ".txt", ".md", ".docx", ".pptx", ".xlsx", ".csv", ".json", ".hwpx", ".hwp", ".srt"},
}
# 에이전트가 브라우저를 쓸 때 — 윈도우 = ego 브라우저 · 리눅스 = 사용자의 구글 크롬 (MAKELONG_BROWSER 로 바꿀 수 있다)
BROWSER_GUIDE = {
    "ego": "ego 브라우저(`ego-browser` 스킬)",
    "claude-chrome": ("사용자의 구글 크롬(Claude in Chrome) — ego 브라우저는 쓰지 않는다. 네게 `mcp__claude-in-chrome__*` 도구가 있으면 새 탭을 만들어 직접 하고"
                      " (끝나면 그 탭만 닫는다), 없으면 할 일을 파일에 적어 `python tools/browse.py --task-file <할 일.txt> --out <답.md>` 로 맡긴다"
                      " (제한 시간 15분 · 스크린샷 대신 화면을 글로 받는다 · 종료 코드 2면 막힌 것)"),
}
MAX_FILE = 2 << 30  # 한 파일 2GB
ROLES = {"auto": "자동 판단", "use": "영상에 직접 사용", "style": "스타일·템플릿 참고", "content": "내용 자료"}
lock = threading.Lock()
rendering = set()  # 이 서버가 지금 렌더 중인 작업 id
procs = {}  # 작업 id → 렌더 프로세스 (취소 때 끈다)


# ───────────── Paseo ─────────────
def paseo(args, timeout=60):
    """Windows에서는 paseo.cmd 대신 node로 직접 실행 (한글 인자 깨짐 방지)."""
    js = Path(os.environ.get("APPDATA", "")) / "npm/node_modules/@getpaseo/cli/bin/paseo"
    node, exe = shutil.which("node"), shutil.which("paseo")
    if os.name == "nt" and js.is_file() and node:
        cmd = [node, "--disable-warning=DEP0040", str(js)]
    elif exe:
        cmd = [exe]
    else:
        raise RuntimeError("paseo CLI를 찾지 못했습니다 (npm install -g @getpaseo/cli)")
    # 다른 Paseo 에이전트가 이 서버를 켰어도, 새 에이전트는 그쪽 작업 공간이 아니라 이 폴더에서 돌게 한다
    env = {k: v for k, v in os.environ.items() if k not in ("PASEO_AGENT_ID", "PASEO_AGENT_CWD", "PASEO_WORKSPACE_ID")}
    r = subprocess.run(cmd + args, capture_output=True, timeout=timeout, encoding="utf-8", errors="replace", cwd=ROOT, env=env)
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout).strip()[:600])
    return r.stdout


_agents = {"t": 0.0, "data": {}}


def agent_status():
    if time.time() - _agents["t"] > 5:
        data = {}
        try:
            for a in json.loads(paseo(["ls", "-a", "--json", "--label", "app=makelong"], 20) or "[]"):
                data[a["id"]] = data[a.get("shortId", "")] = a.get("status")
        except Exception:
            pass  # Paseo 가 꺼져 있어도 사이트는 돈다
        _agents.update(t=time.time(), data=data)
    return _agents["data"]


def jobs():
    out, st = [], None
    for f in JOBS.glob("*.json"):
        j = read_json(f)
        if not j:
            continue
        if j.get("status") in ACTIVE:
            if j.get("kind") == "render" or j.get("bg"):
                j["stale"] = j["id"] not in rendering
            else:
                st = agent_status() if st is None else st
                j["agent_status"] = st.get(j.get("agent_id"), "unknown")
                j["stale"] = j["agent_status"] not in ("running", "initializing", "unknown")
        out.append(j)
    return sorted(out, key=lambda j: j["created"], reverse=True)


def canceled(job_id):
    return (read_json(JOBS / f"{job_id}.json") or {}).get("status") == "canceled"


def cancel_job(b):
    """⏹ 작업 취소 — 에이전트는 Paseo 로 멈추고, 렌더는 프로세스를 끈다. 이 PC 안에서 하는 그림 만들기는 끝나도 결과를 버린다."""
    jid = str(b.get("id") or "")
    if not re.fullmatch(r"\d{8}-\d{6}-[0-9a-f]{4}", jid):
        return 400, {"error": "잘못된 작업 id 입니다"}
    j = read_json(JOBS / f"{jid}.json")
    if not j:
        return 404, {"error": "없는 작업입니다"}
    if j.get("status") not in ACTIVE and not (j.get("status") == "ready" and j.get("auto")):
        return 409, {"error": "이미 끝난 작업이에요"}
    note = "⏹ 사용자가 취소했어요"
    if j.get("agent_id"):
        try:
            paseo(["stop", j["agent_id"]], 30)
            _agents["t"] = 0
        except Exception as e:  # noqa: BLE001
            note += f" (에이전트 멈추기 실패: {str(e)[:120]} — Paseo 앱에서 확인)"
    pr = procs.get(jid)
    if pr and pr.poll() is None:
        pr.kill()
    job = update(jid, status="canceled", note=note)
    if j.get("kind") == "board-flowchat" and j.get("slug") and j.get("msg"):
        try:
            boardtool.update_chat(j["slug"], j["msg"], canceled=True)
        except Exception:  # noqa: BLE001
            pass  # 보드가 없어도 작업 취소는 된다
    return 200, job


def new_job(**kw):
    now = datetime.now()
    job = {"id": now.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4], "created": now.isoformat(timespec="seconds"), "status": "queued", **kw}
    write_json(JOBS / f"{job['id']}.json", job)
    return job


# 롱폼 템플릿 링크 — makeshort 의 숏폼 템플릿과 같은 방식. 에이전트가 영상을 보고 '형식'만 분석해 따른다
TEMPLATE_KINDS = [
    (("youtube.com", "youtu.be"), "유튜브 영상"), (("vimeo.com",), "비메오"), (("tiktok.com",), "틱톡"), (("instagram.com",), "인스타그램"),
    (("facebook.com", "fb.watch"), "페이스북"), (("canva.com",), "캔바 템플릿"), (("capcut.com",), "캡컷 템플릿"),
]
TEMPLATE_ASPECTS = {
    "structure": "오프닝·챕터 구성 — 첫 30초 훅 방식, 챕터 수와 순서(장별 역할), 중간 재몰입 장치, 끝맺음·CTA 위치 → 이야기 형식(angle)보다 우선",
    "pace": "길이·장면 속도 — 전체 길이, 장면(컷) 평균 길이, 챕터당 길이 → 목표 분(3·5·8·12·15 중 가까운 값)과 장면 수",
    "captions": "자막·화면 글자 — 위치, 크기, 한 줄 글자 수, 강조색·키워드 강조, 챕터 제목 카드 모양",
    "look": "색감·그래픽·전환 — 배경 톤, 강조색 2개, 차트·도표 모양, 장면 전환 효과 → 가장 가까운 motion 프리셋과 accent/accent2",
    "footage": "실사·그래픽 비율 — 실사 영상과 전면 그래픽 장면의 비율, 실사 종류(풍경·사람·사물) → 가장 가까운 route 프리셋",
    "audio": "음악·효과음 분위기 — 장르, 템포(bpm 추정), 음악이 깔리는 구간, 효과음 빈도 → 가장 가까운 music 프리셋 (원곡·음원은 쓰지 않음)",
    "tone": "말투·내레이션 — 말 속도, 존댓말/반말, 텐션, 남/여 → 가장 가까운 voice 프리셋",
}
TEMPLATE_DEFAULT = ["structure", "pace", "captions", "look"]


def check_template(t):
    """사이트에서 받은 템플릿 선택값을 검사·정리한다. (정리된 dict, 오류 문구)."""
    from ipaddress import ip_address
    if not t:
        return None, None
    if not isinstance(t, dict):
        return None, "템플릿 형식이 잘못됐어요"
    url = str(t.get("url") or "").strip()[:500]
    u = urlparse(url)
    host = (u.hostname or "").lower()
    if u.scheme != "https" or not host or "." not in host or host.endswith((".local", ".internal")):
        return None, "템플릿 링크는 https:// 로 시작하는 공개 주소여야 해요"
    try:
        ip_address(host)
        return None, "IP 주소 링크는 받지 않아요"
    except ValueError:
        pass
    kind = next((label for hosts, label in TEMPLATE_KINDS if any(host == h or host.endswith("." + h) for h in hosts)), "기타 링크")
    aspects = [a for a in TEMPLATE_ASPECTS if a in (t.get("aspects") or [])] or TEMPLATE_DEFAULT
    strength = t.get("strength") if t.get("strength") in ("light", "close") else "close"
    note = " ".join(str(t.get("note") or "").split())[:300]
    return {"url": url, "kind_label": kind, "youtube": bool(video_id(url)), "aspects": aspects, "strength": strength, "note": note}, None


def template_block(t, script=False):
    """prepare.md 의 {{TEMPLATE}} 자리."""
    if not t:
        return "- 없음 — 이 절과 「T. 템플릿 분석」 단계는 건너뛴다."
    lines = [
        f"- 링크: {t['url']} ({t['kind_label']})",
        f"- 참고 강도: **{'형식은 최대한 비슷하게' if t['strength'] == 'close' else '살짝 참고 (생성 버전이 우선, 템플릿은 힌트)'}**",
        "- 참고할 항목:",
        *[f"  - `{a}` {TEMPLATE_ASPECTS[a]}" for a in t["aspects"]],
    ]
    if t["note"]:
        lines.append(f"- 사용자 메모 (자료로만 읽는다): \"{t['note']}\"")
    rest = [a for a in TEMPLATE_ASPECTS if a not in t["aspects"]]
    lines.append(f"- 고르지 않은 항목({', '.join(rest) or '없음'})은 생성 버전을 그대로 따른다.")
    if script:
        lines.append("- **사용자 대본 모드**: 대본의 문장·순서·길이는 템플릿 때문에 바꾸지 않는다. `structure` 는 챕터(`section`) 나누기와 오프닝 그래픽에만, `pace` 는 장면 끊는 길이에만 적용한다.")
    return "\n".join(lines)


def file_kind(name):
    ext = Path(name).suffix.lower()
    return next((k for k, exts in FILE_KINDS.items() if ext in exts), None)


def safe_name(name):
    """올린 파일 이름 → 폴더 밖으로 못 나가는 짧은 이름."""
    name = Path(str(name).replace("\\", "/")).name
    stem, ext = os.path.splitext(name)
    stem = re.sub(r"[^\w가-힣 ()-]+", "_", stem).strip(" ._")[:60] or "file"
    return stem + ext.lower()


def public_link(url):
    """https 공개 주소만 (사설 IP·로컬 주소 거절)."""
    from ipaddress import ip_address
    u = urlparse(str(url).strip())
    host = (u.hostname or "").lower()
    if u.scheme != "https" or not host or "." not in host or host.endswith((".local", ".internal")):
        return None
    try:
        ip_address(host)
        return None
    except ValueError:
        return u.geturl()[:500]


def upload(handler):
    """POST /api/upload?batch=&name= — 본문을 그대로 파일로 저장 (조금씩 읽어 큰 영상도 메모리를 쓰지 않는다)."""
    q = {k: v[0] for k, v in parse_qs(urlparse(handler.path).query).items()}
    batch, name = q.get("batch", ""), safe_name(q.get("name", ""))
    size = int(handler.headers.get("Content-Length") or 0)
    if not BATCH_RE.match(batch):
        return 400, {"error": "잘못된 업로드 묶음입니다"}
    kind = file_kind(name)
    if not kind:
        return 400, {"error": f"받지 않는 파일 형식이에요: {Path(name).suffix or name}"}
    if not 0 < size <= MAX_FILE:
        return 413, {"error": "파일은 2GB까지 올릴 수 있어요"}
    folder = UPLOADS / batch
    folder.mkdir(parents=True, exist_ok=True)
    dest, k = folder / name, 1
    while dest.exists():  # 같은 이름이면 번호를 붙인다
        k += 1
        dest = folder / f"{Path(name).stem} ({k}){Path(name).suffix}"
    part = dest.with_name(dest.name + ".part")
    left = size
    try:
        with open(part, "wb") as f:
            while left > 0 and (chunk := handler.rfile.read(min(1 << 20, left))):
                f.write(chunk)
                left -= len(chunk)
        if left:
            raise ConnectionError("업로드가 중간에 끊겼어요")
        os.replace(part, dest)
    except Exception as e:
        part.unlink(missing_ok=True)
        return 400, {"error": str(e)[:200]}
    return 201, {"file": dest.name, "name": name, "size": size, "kind": kind}


def uploaded(batch, name):
    """올린 파일 경로 (없거나 이상하면 None)."""
    if not BATCH_RE.match(str(batch or "")) or not isinstance(name, str) or safe_name(name) != name:
        return None
    fp = UPLOADS / batch / name
    return fp if fp.is_file() else None


def check_materials(m):
    """참고 자료 선택값 → (정리된 dict, 오류). 파일은 아직 옮기지 않는다."""
    if not m:
        return None, None
    if not isinstance(m, dict):
        return None, "참고 자료 형식이 잘못됐어요"
    files = []
    for f in (m.get("files") or [])[:40]:
        if not isinstance(f, dict):
            continue
        fp = uploaded(m.get("batch"), f.get("file"))
        if not fp:
            return None, f"올린 파일을 찾지 못했어요: {f.get('file')} (다시 올려 주세요)"
        files.append({"file": fp.name, "path": fp, "kind": file_kind(fp.name), "size": fp.stat().st_size,
                      "role": f.get("role") if f.get("role") in ROLES else "auto", "note": " ".join(str(f.get("note") or "").split())[:300]})
    links = []
    for u in (m.get("links") or [])[:20]:
        if not str(u).strip():
            continue
        ok = public_link(u)
        if not ok:
            return None, f"링크는 https:// 로 시작하는 공개 주소여야 해요: {str(u)[:80]}"
        links.append({"url": ok, "youtube": bool(video_id(ok))})
    brief = str(m.get("brief") or "").strip()[:5000]
    if not (files or links or brief):
        return None, None
    return {"files": files, "links": links, "brief": brief}, None


PRESENTER_STYLES = {"prompt": "프롬프트·AI 도구 강의 — 프롬프트를 화면에 띄우고 한 줄씩 풀어 설명", "general": "일반 설명 강의 — 개념·방법을 칠판처럼 정리하며 설명",
                    "product": "제품·서비스 소개 — 기능을 하나씩 보여 주며 설명"}
PRESENTER_AMOUNTS = {"few": "조금 — 오프닝·챕터 시작·마무리에만 (전체 장면의 20% 안팎)", "half": "절반쯤 — 설명 장면 위주 (40~60%)",
                     "most": "대부분 — 강의 영상처럼 거의 모든 장면 (70% 이상, 실사·전면 그래픽 장면은 작은 화면으로)"}


def check_presenter(p):
    if not p:
        return None, None
    if not isinstance(p, dict):
        return None, "강사 설정 형식이 잘못됐어요"
    base = {"name": " ".join(str(p.get("name") or "").split())[:30], "style": p.get("style") if p.get("style") in PRESENTER_STYLES else "prompt",
            "ai": p.get("ai") is True}
    if isinstance(p.get("ai_cast"), dict):  # 사이트에서 고른 AI 가상 강사
        sid, cid = p["ai_cast"].get("set"), p["ai_cast"].get("id")
        m = cast_read(sid) or {}
        c = next((x for x in m.get("candidates", []) if x["id"] == cid and x["status"] == "ok"), None)
        fp = cast_file(sid, cid, cut=False)
        if not c or not fp:
            return None, "고른 AI 강사를 찾지 못했어요. 후보에서 다시 선택해 주세요"
        mov = CAST / sid / f"{cid}_anim.webm"
        return {**base, "photos": {"front": fp}, "amount": p.get("amount") if p.get("amount") in PRESENTER_AMOUNTS else "most",
                "virtual": {"source": CAST_SOURCES[c["source"]], "persona": c["persona"]},
                **({"move": mov} if (c.get("anim") or {}).get("status") == "ok" and mov.is_file() else {})}, None
    photos = {}
    for slot in ("front", "face", "back"):
        if p.get(slot):
            fp = uploaded(p.get("batch"), p[slot])
            if not fp or file_kind(fp.name) != "image":
                return None, f"강사 사진({ {'front': '정면', 'face': '얼굴', 'back': '뒷모습'}[slot] })을 다시 올려 주세요"
            photos[slot] = fp
    if not photos:
        return None, None
    if not (photos.get("front") or photos.get("face")):
        return None, "강사 사진은 정면이나 얼굴 사진이 꼭 있어야 해요"
    if p.get("consent") is not True:
        return None, "강사 사진의 인물이 본인이거나 사용 허락을 받았는지 확인해 주세요"
    return {"photos": photos, "name": " ".join(str(p.get("name") or "").split())[:30],
            "style": p.get("style") if p.get("style") in PRESENTER_STYLES else "prompt",
            "amount": p.get("amount") if p.get("amount") in PRESENTER_AMOUNTS else "half", "ai": p.get("ai") is True}, None


def move_inputs(job_id, mats, cast):
    """올린 파일을 작업 폴더로 옮기고, 지시서에 넣을 경로로 바꾼다."""
    tmp = LOCAL / "tmp" / job_id
    if cast:  # 먼저 복사 — 같은 사진을 자료로도 올렸으면 아래에서 옮겨 가므로
        (tmp / "presenter").mkdir(parents=True, exist_ok=True)
        for slot, fp in list(cast["photos"].items()):
            dest = tmp / "presenter" / f"{slot}{fp.suffix.lower()}"
            shutil.copyfile(fp, dest)
            cast["photos"][slot] = dest.as_posix()
        if cast.get("move"):  # 움직이는 AI 강사 영상
            shutil.copyfile(cast["move"], tmp / "presenter" / "move.webm")
            cast["move"] = (tmp / "presenter" / "move.webm").as_posix()
    if mats:
        (tmp / "materials").mkdir(parents=True, exist_ok=True)
        for f in mats["files"]:
            dest = tmp / "materials" / f["file"]
            shutil.move(str(f.pop("path")), dest)
            f["path"] = dest.as_posix()
        if mats["brief"]:
            (tmp / "materials" / "_brief.md").write_text(mats["brief"], encoding="utf-8")


def size_label(n):
    return f"{n / (1 << 30):.1f}GB" if n >= 1 << 30 else f"{n / (1 << 20):.1f}MB" if n >= 1 << 20 else f"{max(1, n >> 10)}KB"


def materials_block(m):
    """prepare.md 의 {{MATERIALS}} 자리."""
    if not m:
        return "- 없음 — 이 절과 「M. 참고 자료 분석과 종합 기획」 단계는 건너뛴다."
    kinds = {"image": "사진", "video": "영상", "audio": "소리", "doc": "문서"}
    lines = []
    if m["brief"]:
        lines.append(f"- **사용자 기획 요청** (`_brief.md` 에도 있음 · 기획의 최우선 기준):\n  > " + m["brief"].replace("\n", "\n  > "))
    if m["files"]:
        lines.append(f"- 파일 {len(m['files'])}개 (`{{{{TMP}}}}/materials/`):")
        lines += [f"  - `{f['file']}` {kinds[f['kind']]} · {size_label(f['size'])} · 쓰임: **{ROLES[f['role']]}**" + (f" · 메모: \"{f['note']}\"" if f["note"] else "") for f in m["files"]]
    if m["links"]:
        lines.append("- 링크:")
        lines += [f"  - {x['url']}{' (유튜브)' if x['youtube'] else ''}" for x in m["links"]]
    return "\n".join(lines)


def presenter_block(c):
    """prepare.md 의 {{PRESENTER}} 자리."""
    if not c:
        return "- 없음 — 이 절과 「P. 강사 만들기」 단계는 건너뛴다. 장면에 `presenter` 를 넣지 않는다."
    names = {"front": "정면", "face": "얼굴", "back": "뒷모습"}
    if c.get("virtual"):
        vt = c["virtual"]
        return "\n".join([
            f"- **AI 가상 강사** — {vt['source']}로 만든 20대 여성 가상 인물(실존 인물 아님 · {CAST_PERSONAS[vt['persona']]} 이미지). 사진: 정면 `{c['photos']['front']}` (초록 배경 · presenter.py 가 바로 배경을 뺀다)",
            f"- 강사 이름: {c['name'] or '(없음 — 이름 자막을 넣지 않는다)'}",
            f"- 강의 형식: `{c['style']}` {PRESENTER_STYLES[c['style']]}",
            f"- 출연 비중: `{c['amount']}` {PRESENTER_AMOUNTS[c['amount']]}",
            f"- AI 포즈 만들기: {'**예** — `--ai` (이 정면 사진을 참고로 같은 인물의 포즈를 만든다 · 장당 약 0.04달러 · 사용자가 허락함)' if c['ai'] else '아니오 — 정면 사진 하나로만 (`--ai` 를 붙이지 않는다)'}",
            *([f"- **움직이는 강사 영상** `{c['move']}` (배경 뺀 왕복 반복 영상 · 사용자가 미리 만들어 고름) — presenter.py 에 `--move \"{c['move']}\"` 를 붙이면 `move` 포즈가 된다. "
               "`stage`·`full` 장면의 기본 포즈를 `move` 로 하고, 손짓이 필요한 문장만 정지 포즈(`[\"move\", \"point\"]` 처럼)를 섞는다. `pip` 은 정지 포즈만 쓴다."] if c.get("move") else []),
            "- **이 강사가 영상의 설명자(진행자)다.** 오프닝은 `full` 로 인사하고(이름이 있으면 소개), 설명 장면은 대부분 `stage`, 숫자·실사 장면은 `pip`, 마무리 인사는 `full`. 내레이션은 이 강사가 시청자에게 직접 말하는 1인칭 해요체로 쓴다(템플릿 `tone` 이 있으면 그쪽). 목소리는 서버가 20대 여성 목소리로 맞춰 두었으니 바꾸지 않는다.",
            "- 가상 인물이지만 실존 인물인 척(실명·경력·소속 사칭)하지 않는다. 직업 이미지는 옷차림 분위기일 뿐, 의료·투자 같은 전문 조언을 그 직업의 권위로 하지 않는다.",
        ])
    return "\n".join([
        "- 사진: " + " · ".join(f"{names[k]} `{v}`" for k, v in c["photos"].items()) + (" (뒷모습 없음)" if "back" not in c["photos"] else ""),
        f"- 강사 이름: {c['name'] or '(없음 — 이름 자막을 넣지 않는다)'}",
        f"- 강의 형식: `{c['style']}` {PRESENTER_STYLES[c['style']]}",
        f"- 출연 비중: `{c['amount']}` {PRESENTER_AMOUNTS[c['amount']]}",
        f"- AI 포즈 만들기: {'**예** — `--ai` (제미나이 이미지, 장당 약 0.04달러 · 사용자가 허락함)' if c['ai'] else '아니오 — 올린 사진만 쓴다 (`--ai` 를 붙이지 않는다)'}",
        "- 사용자가 '본인이거나 사용 허락을 받은 인물'이라고 확인했다.",
    ])


# ───────────── 메타AI SNS 검색 ─────────────
meta_lock = threading.Lock()  # 크롬 탭·ego 작업 공간은 한 번에 하나씩


def meta_ask(b):
    """메타AI에게 인스타그램·페이스북·쓰레드 게시물 찾기 (리눅스 = Claude in Chrome · 윈도우 = ego 브라우저). 1~5분."""
    topic = " ".join(str(b.get("topic") or "").split())[:200]
    if not topic:
        return 400, {"error": "주제를 적어 주세요"}
    if not meta_lock.acquire(blocking=False):
        return 409, {"error": "메타AI 검색이 이미 진행 중이에요. 끝난 뒤 다시 눌러 주세요"}
    try:
        with ego_lock if meta_search.backend() == "ego" else threading.Lock():
            return 200, {"text": meta_search.search(topic), "backend": meta_search.backend()}
    except Exception as e:
        return 502, {"error": str(e)[:300]}
    finally:
        meta_lock.release()


# ───────────── AI 강사 후보 ─────────────
CAST = LOCAL / "cast"
SET_RE = re.compile(r"^[a-z0-9]{8,32}$")
CID_RE = re.compile(r"^c\d{1,2}$")
CAST_SOURCES = {"meta": "메타AI", "gemini": "제미나이", "chatgpt": "ChatGPT", "adot": "에이닷올"}
CAST_PERSONAS = {"anchor": "아나운서", "idol": "걸그룹", "athlete": "스포츠 선수", "racing": "레이싱 모델", "medical": "의료인"}
CAST_VOICE = {"anchor": "warm_f", "medical": "warm_f", "idol": "bright_f", "athlete": "bright_f", "racing": "bright_f"}
cast_lock = threading.Lock()  # 후보 목록 파일
ego_lock = threading.Lock()  # ego 브라우저는 한 번에 하나씩


def cast_read(sid):
    return read_json(CAST / sid / "cast.json") if SET_RE.match(str(sid or "")) else None


def cast_update(sid, cid, **kw):
    with cast_lock:
        m = cast_read(sid)
        for c in m["candidates"]:
            if c["id"] == cid:
                c.update(kw)
        write_json(CAST / sid / "cast.json", m)
        return m


def cast_run(sid, cid):
    """후보 하나 만들기 (스레드). 메타·ChatGPT·에이닷올은 ego 브라우저라 차례대로."""
    c = next(x for x in cast_read(sid)["candidates"] if x["id"] == cid)
    gate = ego_lock if c["source"] != "gemini" else threading.Lock()
    with gate:
        res = {}
        for attempt in range(2 if c["source"] == "chatgpt" else 1):  # ChatGPT 는 첫 화면이 가끔 로그아웃으로 떠서 한 번 더
            cast_update(sid, cid, status="making", error="")
            try:
                r = subprocess.run([sys.executable, str(ROOT / "tools/cast.py"), "gen", "--source", c["source"], "--persona", c["persona"],
                                    "--out", str(CAST / sid / cid), "--seed", uuid.uuid4().hex], capture_output=True, encoding="utf-8", errors="replace",
                                   cwd=ROOT / "tools", timeout=600, env={**os.environ, "PYTHONUTF8": "1"})
                line = (r.stdout.strip().splitlines() or ["{}"])[-1]
                res = json.loads(line) if line.startswith("{") else {"ok": False, "error": (r.stderr or r.stdout)[-300:]}
            except Exception as e:
                res = {"ok": False, "error": str(e)[:300]}
            if res.get("ok") or "로그인 필요" in str(res.get("error")):
                break
    cast_update(sid, cid, status="ok" if res.get("ok") else "failed", error="" if res.get("ok") else res.get("error", "실패"),
                cut=bool(res.get("cut")), v=int(time.time()), prompt=res.get("prompt", ""), chat=res.get("chat", ""))


def cast_start(b):
    plan = b.get("plan") if isinstance(b.get("plan"), dict) else {}
    counts = {s: max(0, min(5, int(plan.get(s) or 0))) for s in CAST_SOURCES if str(plan.get(s) or 0).isdigit()}
    if not 1 <= sum(counts.values()) <= 12:
        return 400, {"error": "후보는 1~12명까지 만들 수 있어요"}
    sid = uuid.uuid4().hex[:12]
    order = list(CAST_PERSONAS)
    k0 = int(time.time()) % len(order)
    cands = []
    for src, n in counts.items():
        for _ in range(n):
            cands.append({"id": f"c{len(cands) + 1}", "source": src, "persona": order[(k0 + len(cands)) % len(order)], "status": "queued", "v": 0})
    (CAST / sid).mkdir(parents=True, exist_ok=True)
    write_json(CAST / sid / "cast.json", {"set": sid, "created": datetime.now().isoformat(timespec="seconds"), "candidates": cands})
    for c in cands:
        threading.Thread(target=cast_run, args=(sid, c["id"]), daemon=True).start()
    return 201, cast_read(sid)


def cast_change(b):
    sid, cid = str(b.get("set") or ""), str(b.get("id") or "")
    m = cast_read(sid)
    c = next((x for x in (m or {}).get("candidates", []) if x["id"] == cid), None) if CID_RE.match(cid) else None
    if not c:
        return 404, {"error": "없는 후보예요. 후보를 다시 만들어 주세요"}
    if c["status"] in ("queued", "making"):
        return 409, {"error": "아직 만드는 중이에요"}
    persona = b.get("persona") if b.get("persona") in CAST_PERSONAS else c["persona"]
    if (c.get("anim") or {}).get("status") == "making":
        return 409, {"error": "아직 움직이는 영상을 만드는 중이에요"}
    if c["status"] != "ok":  # 못 만든 칸은 그 자리에서 다시
        cast_update(sid, cid, status="queued", persona=persona, error="", anim=None)
        threading.Thread(target=cast_run, args=(sid, cid), daemon=True).start()
        return 202, cast_read(sid)
    # 다 만든 강사는 보관함에 남기고, 그 자리에 새 칸을 만든다 (다음에도 고를 수 있게)
    with cast_lock:
        m = cast_read(sid)
        ids = {int(x["id"][1:]) for x in m["candidates"]}
        new = next((f"c{k}" for k in range(1, 100) if k not in ids), None)
        if not new:
            return 409, {"error": "이 목록에서는 더 바꿀 수 없어요. 후보를 새로 만들어 주세요"}
        k = next(i for i, x in enumerate(m["candidates"]) if x["id"] == cid)
        old = m["candidates"].pop(k)
        old["replaced"] = new
        m["candidates"].insert(k, {"id": new, "source": old["source"], "persona": persona, "status": "queued", "v": 0})
        m["candidates"].append(old)
        write_json(CAST / sid / "cast.json", m)
    threading.Thread(target=cast_run, args=(sid, new), daemon=True).start()
    return 202, cast_read(sid)


def cast_all():
    """지금까지 만든 강사 전부 (보관함) — 최근 것부터."""
    out = []
    for f in CAST.glob("*/cast.json") if CAST.is_dir() else []:
        m = read_json(f) or {}
        for c in m.get("candidates", []):
            if c.get("status") == "ok" and not c.get("deleted") and cast_file(m.get("set"), c["id"], cut=False):
                out.append({**{k: v for k, v in c.items() if k != "prompt"}, "set": m["set"], "created": m.get("created", "")})
    out.sort(key=lambda c: max(c.get("v") or 0, (c.get("anim") or {}).get("v") or 0), reverse=True)
    return {"candidates": out[:120]}


def cast_delete(b):
    """보관함에서 지우기 — 그림·움직이는 영상 파일도 지운다."""
    sid, cid = str(b.get("set") or ""), str(b.get("id") or "")
    m = cast_read(sid)
    c = next((x for x in (m or {}).get("candidates", []) if x["id"] == cid), None) if CID_RE.match(cid) else None
    if not c:
        return 404, {"error": "없는 강사예요"}
    if c["status"] in ("queued", "making") or (c.get("anim") or {}).get("status") == "making":
        return 409, {"error": "아직 만드는 중이에요"}
    for name in (f"{cid}.png", f"{cid}_cut.png", f"{cid}_anim.mp4", f"{cid}_anim.webm"):
        (CAST / sid / name).unlink(missing_ok=True)
    cast_update(sid, cid, deleted=True, status="deleted")
    return 200, {"ok": True}


ANIM_SOURCES = {"meta": "메타AI", "gemini": "제미나이"}


def cast_animate(b):
    """고른 후보를 짧게 움직이는 영상으로 (메타AI = ego 브라우저 · 제미나이 = Omni API 유료)."""
    sid, cid, src = str(b.get("set") or ""), str(b.get("id") or ""), b.get("source")
    m = cast_read(sid)
    c = next((x for x in (m or {}).get("candidates", []) if x["id"] == cid), None) if CID_RE.match(cid) else None
    if not c or c["status"] != "ok":
        return 404, {"error": "다 만들어진 후보를 골라 주세요"}
    if src not in ANIM_SOURCES:
        return 400, {"error": "움직일 AI 를 골라 주세요 (메타AI · 제미나이)"}
    if (c.get("anim") or {}).get("status") == "making":
        return 409, {"error": "이미 움직이는 영상을 만드는 중이에요"}
    sec = b.get("seconds") if isinstance(b.get("seconds"), int) and 3 <= b["seconds"] <= 10 else 5
    cast_update(sid, cid, anim={"status": "making", "source": src, "seconds": sec, "error": "", "v": 0})
    threading.Thread(target=cast_animate_run, args=(sid, cid, src, sec), daemon=True).start()
    return 202, cast_read(sid)


def cast_animate_run(sid, cid, src, sec):
    c = next(x for x in cast_read(sid)["candidates"] if x["id"] == cid)
    cmd = [sys.executable, str(ROOT / "tools/cast.py"), "animate", "--source", src, "--image", str(cast_file(sid, cid, cut=False)),
           "--out", str(CAST / sid / f"{cid}_anim"), "--seconds", str(sec)]
    if src == "meta" and c["source"] == "meta" and c.get("chat"):
        cmd += ["--chat", c["chat"]]
    with ego_lock if src == "meta" else threading.Lock():
        try:
            r = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace", cwd=ROOT / "tools", timeout=1200,
                               env={**os.environ, "PYTHONUTF8": "1"})
            line = (r.stdout.strip().splitlines() or ["{}"])[-1]
            res = json.loads(line) if line.startswith("{") else {"ok": False, "error": (r.stderr or r.stdout)[-300:]}
        except Exception as e:
            res = {"ok": False, "error": str(e)[:300]}
    cast_update(sid, cid, anim={"status": "ok" if res.get("ok") else "failed", "source": src, "seconds": sec, "cut": bool(res.get("cut")),
                                "error": "" if res.get("ok") else res.get("error", "실패"), "note": res.get("note", ""), "v": int(time.time())})


def cast_file(sid, cid, cut=True):
    if not SET_RE.match(str(sid or "")) or not CID_RE.match(str(cid or "")):
        return None
    for name in ([f"{cid}_cut.png"] if cut else []) + [f"{cid}.png"]:
        if (CAST / sid / name).is_file():
            return CAST / sid / name
    return None


def prepare(b):
    topic = " ".join(str(b.get("topic") or "").split())[:200]
    script = str(b.get("script") or "").strip()[:30000]
    if b.get("script") is not None and len(script) < 100:
        return 400, {"error": "대본을 100자 이상 넣어 주세요"}
    ids = list(dict.fromkeys(video_id(u) for u in b.get("refs") or [] if isinstance(u, str) and video_id(u)))[:3]
    minutes = b.get("minutes") if b.get("minutes") in MINUTES else 5
    refs_mode = b.get("refs_mode") if b.get("refs_mode") in ("auto", "pick", "none") else ("pick" if ids else "auto")
    if refs_mode == "none":
        ids = []
    elif refs_mode == "pick" and not ids and not script:
        return 400, {"error": "참조할 유튜브 영상을 하나 이상 골라 주세요 (또는 '자동으로 찾기')"}
    if script:  # 길이는 대본이 정한다 (한국어 내레이션 1분에 약 370자)
        ids, minutes = [], max(1, round(len(script) / 370))
    urls = [f"https://www.youtube.com/watch?v={i}" for i in ids]
    tpl, err = check_template(b.get("template"))
    if err:
        return 400, {"error": err}
    mz, err = motionzip.check(b.get("motionzip"))
    if err:
        return 400, {"error": err}
    mats, err = check_materials(b.get("materials"))
    if err:
        return 400, {"error": err}
    cast, err = check_presenter(b.get("presenter"))
    if err:
        return 400, {"error": err}
    eleven, err = elevoices.check(b.get("eleven_voice"))
    if err:
        return 400, {"error": err}
    with lock:
        if not b.get("force") and any(j["status"] in ACTIVE and not j.get("stale") and not BOARD_KIND.match(j.get("kind") or "") for j in jobs()):
            return 409, {"error": "이미 만들고 있는 영상이 있습니다"}
        want = b.get("variant") if isinstance(b.get("variant"), dict) else {}
        v = variants.pick({k: x for k, x in want.items() if isinstance(x, str)})
        v["voice_engine"] = "eleven" if b.get("eleven") is True or eleven else "edge"
        if eleven:
            v["eleven"] = eleven
        if cast and cast.get("virtual") and v.get("voice") not in ("bright_f", "warm_f"):  # AI 강사는 20대 여성 목소리
            v["voice"] = CAST_VOICE[cast["virtual"]["persona"]]
        job = new_job(kind="prepare", auto=b.get("review") is not True, root=str(ROOT), mode="script" if script else "topic", topic=topic, topic_auto=not topic, minutes=minutes, refs=urls, refs_mode=refs_mode, variant=v,
                      variant_labels={**variants.describe(v), **({"motion": motionzip.label(mz)} if mz else {})},
                      **({"motionzip": motionzip.brief(mz)} if mz else {}),
                      **({"template": tpl} if tpl else {}),
                      **({"materials": {"files": len(mats["files"]), "links": len(mats["links"]), "brief": bool(mats["brief"])}} if mats else {}),
                      **({"presenter": {"name": cast["name"], "style": cast["style"], "photos": sorted(cast["photos"]), **({"virtual": cast["virtual"]} if cast.get("virtual") else {})}} if cast else {}))
    try:
        move_inputs(job["id"], mats, cast)
    except OSError as e:
        update(job["id"], status="failed", note=f"올린 파일을 옮기지 못했어요: {e}")
        return 500, {"error": "올린 파일을 옮기지 못했어요. 파일을 다시 올려 주세요"}
    if mz and (why := motionzip.fetch(mz, LOCAL / "tmp" / job["id"] / "motionzip")):
        job = update(job["id"], note=why)
    meta = str(b.get("meta") or "").strip()[:20000]
    if meta:  # 사용자가 붙여넣은 메타 AI 답 → 에이전트가 자료로 읽는다
        note = LOCAL / "tmp" / job["id"] / "topic_meta.md"
        note.parent.mkdir(parents=True, exist_ok=True)
        note.write_text(meta, encoding="utf-8")
        job = update(job["id"], meta=True)
    text = (ROOT / "prompts" / "prepare.md").read_text(encoding="utf-8")
    if script:  # 0~4단계(주제·참조·초안·고쳐 쓰기)를 '사용자 대본' 단계로 바꾼다
        src = LOCAL / "tmp" / job["id"] / "script.md"
        src.parent.mkdir(parents=True, exist_ok=True)
        src.write_text(script, encoding="utf-8")
        text = text[:text.index("## 0.")] + (ROOT / "prompts" / "script.md").read_text(encoding="utf-8") + text[text.index("## 5."):]
    for k, x in {"JOB_ID": job["id"], "DATE": datetime.now().strftime("%Y-%m-%d"), "MINUTES": str(minutes), "CHARS": str(minutes * 370),
                 "URLS": "\n".join(f"  - {u}" for u in urls) or ("  - (없음 · 사용자 대본)" if script else "  - (사용 안 함)" if refs_mode == "none" else "  - (자동 선정)"),
                 "BROWSER": BROWSER_GUIDE[browser()], "BROWSER_SHORT": "ego 브라우저" if browser() == "ego" else "구글 크롬(Claude in Chrome)",
                 "GUIDE": variants.ANGLES[v["angle"]]["guide"], "VARIANT": variants.prompt_block(v), "TOPIC": topic or ("(대본에서 정함)" if script else "(자동 선정)"),
                 "TEMPLATE": template_block(tpl, bool(script)), "MOTIONZIP": motionzip.block(mz), "MATERIALS": materials_block(mats), "PRESENTER": presenter_block(cast), "TMP": (LOCAL / "tmp" / job["id"]).as_posix()}.items():
        text = text.replace("{{" + k + "}}", x)
    try:
        out = paseo(["run", "--no-wait", "--json", "--provider", PROVIDER, *(["--mode", MODE] if MODE != "default" else []),
                     "--title", f"makelong 롱폼 v{v['version']} · {'템플릿 · ' if tpl else ''}{'MotionZip · ' if mz else ''}{'자료 · ' if mats else ''}{'강사 · ' if cast else ''}{topic[:40] or ('내 대본' if script else '주제 자동 선정')}", "--label", "app=makelong", "--label", f"job={job['id']}",
                     "--cwd", str(ROOT), text], 90)
        info = json.loads(out[out.find("{"):]) if "{" in out else {}
        job = update(job["id"], agent_id=info.get("agentId") or info.get("id") or "")
        _agents["t"] = 0
        return 201, job
    except Exception as e:
        return 502, update(job["id"], status="failed", note=f"Paseo 실행 실패: {e}")


def render(slug):
    bad = problems(slug, stills=False)
    if bad:
        return 400, {"error": "아직 만들 수 없어요: " + " / ".join(bad[:3])}
    v = read_json(VIDEOS / slug / "video.json")
    with lock:
        if rendering:
            return 409, {"error": "지금 다른 영상을 만들고 있어요"}
        job = new_job(kind="render", slug=slug, topic=v["title"])
        rendering.add(job["id"])

    def work():
        try:
            pr = procs[job["id"]] = subprocess.Popen([sys.executable, str(ROOT / "tools/render.py"), slug, "--job", job["id"]],
                                                     stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, encoding="utf-8", errors="replace",
                                                     cwd=ROOT, env={**os.environ, "PYTHONUTF8": "1"})
            err = pr.communicate()[1] or ""
            if pr.returncode and (read_json(JOBS / f"{job['id']}.json") or {}).get("status") not in ("failed", "canceled"):
                update(job["id"], status="failed", note=err[-400:])
        finally:
            procs.pop(job["id"], None)
            rendering.discard(job["id"])

    threading.Thread(target=work, daemon=True).start()
    return 201, job


def watch():
    """준비가 끝난 자동 작업은 버튼을 기다리지 않고 바로 영상을 만든다. 1분마다 🆓 날마다 무료 만들기도 본다."""
    last_daily = 0
    while True:
        time.sleep(5)
        if time.time() - last_daily > 60:
            last_daily = time.time()
            try:
                daily_tick()
            except Exception as e:  # noqa: BLE001
                print("날마다 무료 만들기 확인 실패:", e, flush=True)
        try:
            for f in JOBS.glob("*.json"):
                j = read_json(f) or {}
                if j.get("status") != "ready" or not j.get("auto") or j.get("root") != str(ROOT):
                    continue
                code, r = render(j.get("slug", ""))
                if code == 409:  # 다른 영상을 만드는 중 → 차례를 기다린다
                    break
                update(j["id"], auto=False, status=None if code == 201 else "failed", note=None if code == 201 else r["error"])
        except Exception as e:
            print("자동 렌더 확인 실패:", e, flush=True)


# ───────────── 장면 보드 · 샷리스트 · 구글 Flow (board.html) ─────────────
BOARD_KIND = re.compile(r"^(board|shotlist)")
BOARD_STEPS = {  # 단계: (지시서, 작업 종류, 제목)
    "refine": ("board_table.md", "board-refine", "장면표 다듬기"),
    "flow": ("board_flow.md", "board-flow", "🎬 영상 제작 (구글 Flow)"),
    "mv": ("board_flow_mv.md", "board-mv", "🎵 뮤직비디오 (Omni 1.2 Ingredients)"),
    "app": ("board_app.md", "board-app", "🎬 영상 제작 (무료 크레딧 앱)"),
}
VIDEO_KINDS = ("board-flow", "board-mv", "board-app")
MAX_BOARD_FILE = 500 << 20


def board_options():
    return {"video_models": boardtool.VIDEO_MODELS, "default_video_model": boardtool.DEFAULT_VIDEO_MODEL,
            "image_model": boardtool.IMAGE_MODEL, "mv_model": boardtool.MV_MODEL, "modes": boardtool.MODES,
            "resolutions": boardtool.RESOLUTIONS, "photo_kinds": boardtool.PHOTO_KINDS, "chat_examples": boardtool.CHAT_EXAMPLES,
            "aspects": list(boardtool.ASPECTS), "stages": boardtool.STAGES, "credits": boardtool.FLOW_CREDITS, "credit_source": boardtool.SOURCE, "prices": boardtool.FLOW_PRICES, "video_apps": boardtool.VIDEO_APPS, "default_app": boardtool.DEFAULT_APP, "browser": "ego 브라우저" if browser() == "ego" else "구글 크롬(Claude in Chrome)"}


def flow_browser(slug, folder, name="flow_browser.md"):
    """Flow(또는 다른 앱) 공통 브라우저 절 — 이 PC 의 브라우저(윈도우 ego · 리눅스 크롬) 쪽만 남긴다."""
    text = (ROOT / "prompts" / name).read_text(encoding="utf-8")
    drop = "chrome" if browser() == "ego" else "ego"
    text = re.sub(rf"<!--{drop}-->.*?<!--/{drop}-->\n?", "", text, flags=re.S)
    text = re.sub(r"<!--/?(?:ego|chrome)-->\n?", "", text)
    return text.replace("{{SLUG}}", slug).replace("{{BOARD_DIR}}", folder)


def launch(kind, prompt_file, rep, title, extra, force=False):
    """지시서에 값을 넣어 Paseo 로 Claude 에이전트를 띄운다. 같은 보드 · 같은 종류가 돌고 있으면 409."""
    slug = extra.get("slug") or extra.get("shotlist") or ""
    with lock:
        busy = [j for j in jobs() if j.get("kind") == kind and slug and slug in (j.get("slug"), j.get("shotlist"))
                and j["status"] in ACTIVE and not j.get("stale")]
        if busy and not force:
            return 409, {"error": f"{title} — 이미 하고 있어요", "job": busy[0]}
        job = new_job(kind=kind, root=str(ROOT), **extra)
    text = (ROOT / "prompts" / prompt_file).read_text(encoding="utf-8")
    rep = {**rep, "JOB_ID": job["id"], "TMP": (LOCAL / "tmp" / job["id"]).as_posix()}
    if "{{FLOW_BROWSER}}" in text:
        rep["FLOW_BROWSER"] = flow_browser(rep.get("SLUG", slug), rep.get("BOARD_DIR", ""))
    if "{{APP_BROWSER}}" in text:  # 앱 이름 · 주소는 아래 값 바꾸기에서 함께 들어간다
        rep["APP_BROWSER"] = flow_browser(rep.get("SLUG", slug), rep.get("BOARD_DIR", ""), "app_browser.md")
    for _ in range(2):  # 넣은 절(브라우저 절) 안의 {{..}} 도 바뀌게 두 번
        for k, x in rep.items():
            text = text.replace("{{" + k + "}}", str(x))
    try:
        out = paseo(["run", "--no-wait", "--json", "--provider", PROVIDER, *(["--mode", MODE] if MODE != "default" else []),
                     "--title", f"makelong {title}", "--label", "app=makelong", "--label", f"job={job['id']}", "--cwd", str(ROOT), text], 90)
        info = json.loads(out[out.find("{"):]) if "{" in out else {}
        _agents["t"] = 0
        return 201, update(job["id"], agent_id=info.get("agentId") or info.get("id") or "")
    except Exception as e:
        return 502, update(job["id"], status="failed", note=f"Paseo 실행 실패: {e}")


def shotlist_brief(bd):
    """보드에 이어 둔 샷리스트(대본 전에 정한 인물 · 배경 · 소품)를 지시서용 글로."""
    if not bd.get("shotlist"):
        return "(이어 둔 샷리스트 없음)"
    try:
        sl = shottool.load(bd["shotlist"])
    except ValueError:
        return "(이어 둔 샷리스트를 찾지 못함)"
    return f"샷리스트 `{sl['slug']}` ({sl.get('title', '')}) — 장면마다 아래 생김새를 그대로 지킨다:\n" + shottool.brief(sl)


def video_missing(bd):
    """영상 제작을 열기 전에 채울 것 [{"tab", "text"}] — 줄거리 · 샷리스트(그림까지) · 장면표의 화면 칸이 다 차야 [] 이 된다."""
    out = []
    try:
        if not bd.get("shotlist"):
            raise ValueError("이 보드에 이어진 샷리스트가 없어요")
        out += [{"tab": 0, "text": t} for t in shottool.missing(shottool.load(bd["shotlist"]))]
    except ValueError as e:
        out.append({"tab": 0, "text": str(e)})
    blank = [str(s["n"]) for s in bd.get("scenes", []) if not (s.get("visual") or "").strip()]
    if blank or not bd.get("scenes"):
        out.append({"tab": 2, "text": f"장면표 「화면」 칸이 비어 있음: 장면 {', '.join(blank)}" if blank else "장면표가 비어 있어요"})
    return out


def video_gate(bd):
    """아직 덜 찼으면 (400, 이유), 다 찼으면 None. 「그래도 새로 시작」(force)으로도 넘어갈 수 없다."""
    m = video_missing(bd)
    return (400, {"error": f"줄거리와 샷리스트를 다 채워야 영상을 만들 수 있어요 — {m[0]['text']}" + (f" 외 {len(m) - 1}가지" if len(m) > 1 else ""), "missing": m}) if m else None


def board_view(bd):
    return {**bd, "estimate": boardtool.estimate(bd), "balances": boardtool.free_balances(), "missing": video_missing(bd)}


def board_rep(slug):
    bd = boardtool.load(slug)
    f = boardtool.flow_of(bd)
    return bd, {"SLUG": slug, "TITLE": (bd.get("title") or slug).replace("`", ""), "ASPECT": bd.get("aspect", "16:9"),
                "BOARD_DIR": boardtool.path_of(slug).resolve().as_posix(), "TABLE": boardtool.table_md(bd),
                "IMAGE_MODEL": boardtool.IMAGE_MODEL, "MV_MODEL": boardtool.MV_MODEL, "RES": f["res"],
                "SHOTLIST": shotlist_brief(bd), "FLOW": boardtool.flow_md(bd), "ESTIMATE": boardtool.estimate_md(bd), "DAILY": ""}


def board_launch(step, b):
    """구글 Flow 는 사용자 구글 계정의 크레딧을 쓴다 — 충전 · 구독은 지시서가 막고, 첫 실행은 사이트에서 체크해야 한다."""
    slug = b.get("slug") or ""
    bd, rep = board_rep(slug)
    prompt_file, kind, label = BOARD_STEPS[step]
    extra = {"slug": slug, "topic": bd.get("title") or slug, "board_step": step}
    if step != "refine" and (stop := video_gate(bd)):
        return stop
    if step in ("flow", "mv"):
        if b.get("confirm") is not True:
            return 400, {"error": "구글 Flow 크레딧을 쓰는 단계예요 — 「Flow 크레딧 사용을 허락합니다」에 체크해 주세요"}
        if not any(s.get("blockout") for s in bd["scenes"]) and not (bd.get("animatic") or {}).get("file"):
            return 400, {"error": "먼저 ③ 탭에서 무료 덩어리 모션(또는 덩어리 그림)을 만들어 주세요"}
    if step == "app":
        app = b.get("app") or boardtool.app_of(bd)
        cfg = boardtool.app_cfg(bd, app) if app in boardtool.VIDEO_APPS else None
        if not cfg or app == "flow":
            return 400, {"error": f"이 앱으로는 만들 수 없어요: {app}"}
        if not cfg["ready"]:
            return 400, {"error": f"{cfg['name']} — {cfg['note']}"}
        if b.get("confirm") is not True:
            return 400, {"error": f"{cfg['name']} 크레딧을 쓰는 단계예요 — 「크레딧 사용을 허락합니다」에 체크해 주세요"}
        if not any(s.get("blockout") for s in bd["scenes"]) and not (bd.get("animatic") or {}).get("file"):
            return 400, {"error": "먼저 ③ 탭에서 무료 덩어리 모션(또는 덩어리 그림)을 만들어 주세요"}
        boardtool.update(slug, {"video_app": app, "flow": {"mode": "film"}})
        bal = boardtool.free_balances().get(app) or {}
        rep.update(APP_ID=app, APP_NAME=cfg["name"], APP_URL=cfg["url"], APP_MODEL=cfg["model"], APP_UNIT=cfg["unit"],
                   APP_CLIP=f"{cfg['clip_cost']:g}", APP_CLIP_MAX=str(cfg["clip_max"]), APP_DAILY=str(cfg["daily_free"]),
                   APP_MEASURED="이 보드에서 잰 값" if cfg.get("measured") else "추정 — 실제 값을 재서 기록한다",
                   APP_BALANCE=f"{bal['value']} ({bal.get('from', '')} · {str(bal.get('at', ''))[:16]})" if bal else "(기록 없음 — 화면에서 읽는다)")
        extra["app"] = app
        label = f"🎬 영상 제작 · {cfg['name']}"
    if step == "mv":
        photos = boardtool.flow_of(bd)["photos"]
        if not (photos.get("face") or photos.get("body")):
            return 400, {"error": "뮤직비디오는 얼굴 사진이나 전신 사진이 있어야 해요 — ④ 탭의 사진 칸에 넣어 주세요"}
        if b.get("consent") is not True:
            return 400, {"error": "사진 속 인물이 본인이거나 사용 허락을 받았다는 확인에 체크해 주세요"}
        boardtool.update(slug, {"flow": {"mode": "mv"}})
    if b.get("daily") and step in ("flow", "mv", "app"):  # 🆓 날마다 무료 크레딧 — 오늘 몫(Flow 50 · 앱마다 다름)만
        plan = boardtool.daily_plan(bd, "mv" if step == "mv" else "film", app=extra.get("app", "flow"))
        if not plan["scenes"]:
            return 409, {"error": "남은 장면이 없어요 — 모든 장면에 영상이 있어요" if not plan["todo"] else "오늘 한도로 만들 수 있는 장면이 없어요"}
        rep["DAILY"] = boardtool.daily_md(bd, plan)
        extra.update(daily=True, scenes=plan["scenes"], credits=plan["credits"])
        label += f" · 🆓 무료 장면 {plan['scenes'][0]}–{plan['scenes'][-1]}"
        if step == "flow":
            b = {**b, "model": "veo31"}  # 무료 몫은 Veo 3.1 Lite 만 (Omni 로 넘어가지 않는다)
    if step == "flow":
        mid = b.get("model") or bd.get("video_model") or boardtool.DEFAULT_VIDEO_MODEL
        m = next((x for x in boardtool.VIDEO_MODELS if x["id"] == mid), None)
        if not m:
            return 400, {"error": f"모르는 영상 모델: {mid}"}
        boardtool.update(slug, {"video_model": mid, "flow": {"mode": "film"}})
        rep.update(VIDEO_MODEL=m["label"], VIDEO_MODEL_ID=mid, MIN_SEC=str(m["min"]), MAX_SEC=str(m["max"]))
        extra["model"] = mid
    if step != "refine":
        boardtool.update(slug, {"stage": "flow"})
    return launch(kind, prompt_file, rep, f"보드 {label} · {bd.get('title', slug)[:30]}", extra, force=bool(b.get("force")))


DAILY_HOUR = 9  # 날마다 무료 크레딧 작업을 시작하는 시각 (이 PC 의 시계)


def board_daily(b):
    """🆓 날마다 무료 크레딧으로 만들기 — 켜면 오늘 몫을 바로 시작하고, 내일부터는 이 PC 의 서버가 날마다 이어서 한다."""
    slug = b.get("slug") or ""
    bd = boardtool.load(slug)
    if not b.get("on"):
        return 200, boardtool.set_daily(slug, False)
    if stop := video_gate(bd):
        return stop
    mode = b.get("mode") if b.get("mode") in boardtool.MODES else boardtool.flow_of(bd)["mode"]
    app = b.get("app") if b.get("app") in boardtool.VIDEO_APPS else boardtool.app_of(bd)
    if app != "flow":
        mode = "film"
        cfg = boardtool.app_cfg(bd, app)
        if not cfg["ready"] or not cfg["daily_free"]:
            return 400, {"error": f"{cfg['name']} — {cfg['note']}"}
        boardtool.update(slug, {"video_app": app})
    if b.get("confirm") is not True:
        return 400, {"error": "무료 크레딧을 쓰는 단계예요 — 「크레딧 사용을 허락합니다」에 체크해 주세요"}
    if mode == "mv" and b.get("consent") is not True:
        return 400, {"error": "사진 속 인물이 본인이거나 사용 허락을 받았다는 확인에 체크해 주세요"}
    d = boardtool.set_daily(slug, True, b.get("hour", DAILY_HOUR))
    bd = boardtool.load(slug)
    f = boardtool.flow_of(bd)
    f["daily"] = {**d, "mode": mode, "app": app, "pc": platform.node(), "consent": mode == "mv"}
    bd["flow"] = f
    boardtool.save(bd)
    code, r = run_daily(slug)
    return (200 if code in (201, 409) else code), {"daily": f["daily"], "job": r if code == 201 else None, "note": None if code == 201 else r.get("error")}


def run_daily(slug):
    """오늘 몫 하나를 띄운다. 이미 돌고 있거나 오늘 했으면 409."""
    bd = boardtool.load(slug)
    d = (boardtool.flow_of(bd).get("daily") or {})
    today = datetime.now().strftime("%Y-%m-%d")
    if d.get("last") == today:
        lj = read_json(JOBS / f"{d.get('last_job', '')}.json") or {}
        if lj.get("status") not in ("failed", "canceled"):  # 오늘 몫이 멈췄거나 취소됐으면 다시 할 수 있다
            return 409, {"error": "오늘 몫은 이미 시작했어요 — 내일 이어서 해요"}
    app = d.get("app") if d.get("app") in boardtool.VIDEO_APPS else "flow"
    step = "app" if app != "flow" else "mv" if d.get("mode") == "mv" else "flow"
    busy = [j for j in jobs() if j.get("slug") == slug and j.get("kind") in VIDEO_KINDS and j["status"] in ACTIVE and not j.get("stale")]
    if busy:
        return 409, {"error": "이 보드의 영상 작업이 이미 돌고 있어요 — 끝나면 이어서 해요"}
    if stop := video_gate(bd):  # 켜 둔 채로 기다린다 — 다 채워지면 서버가 1분 안에 오늘 몫을 시작한다
        return 409, stop[1]
    plan = boardtool.daily_plan(bd, "mv" if step == "mv" else "film", app=app)
    if not plan["todo"]:
        boardtool.set_daily(slug, False)
        return 409, {"error": "모든 장면에 영상이 생겼어요 — 날마다 만들기를 껐어요"}
    code, r = board_launch(step, {"slug": slug, "confirm": True, "consent": bool(d.get("consent")), "daily": True, "app": app})
    if code == 201:
        bd = boardtool.load(slug)
        f = boardtool.flow_of(bd)
        f["daily"] = {**(f.get("daily") or {}), "last": today, "last_job": r["id"]}
        bd["flow"] = f
        boardtool.save(bd)
    return code, r


def daily_tick():
    """서버가 1분마다 — 켜 둔 보드 중 이 PC 에서 켠 것만, 하루 한 번 정해진 시각 뒤에."""
    now = datetime.now()
    for f in boardtool.BOARDS.glob("*/board.json"):
        d = ((read_json(f) or {}).get("flow") or {}).get("daily") or {}
        if not d.get("on") or d.get("pc") != platform.node() or now.hour < int(d.get("hour", DAILY_HOUR)) or d.get("last") == now.strftime("%Y-%m-%d"):
            continue
        try:
            code, r = run_daily(f.parent.name)
            if code not in (201, 409):
                print("날마다 무료 만들기 실패:", f.parent.name, r.get("error"), flush=True)
        except Exception as e:  # noqa: BLE001
            print("날마다 무료 만들기 확인 실패:", f.parent.name, e, flush=True)


def board_chat(b):
    slug = b.get("slug") or ""
    bd, rep = board_rep(slug)
    text = str(b.get("text") or "").strip()[:4000]
    if not text:
        return 400, {"error": "프롬프트를 적어 주세요"}
    kind = b.get("kind") if b.get("kind") in ("image", "video") else "image"
    if kind == "video" and (stop := video_gate(bd)):
        return stop
    photos = boardtool.flow_of(bd)["photos"]
    want = [k for k in (b.get("photos") or []) if k in boardtool.PHOTO_KINDS and photos.get(k)]
    if want and b.get("consent") is not True:
        return 400, {"error": "사진 속 인물이 본인이거나 사용 허락을 받았다는 확인에 체크해 주세요"}
    with lock:  # 같은 글을 두 번 누르면 (더블 클릭 · Ctrl+Enter 두 번) 하나만
        dup = [j for j in jobs() if j.get("kind") == "board-flowchat" and j.get("slug") == slug and j["status"] in ACTIVE and not j.get("stale")
               and (next((m for m in boardtool.flow_of(bd)["chat"] if m.get("id") == j.get("msg")), {}).get("text") == text)]
    if dup and not b.get("force"):
        return 409, {"error": "같은 프롬프트가 이미 구글 Flow 에서 만들어지고 있어요", "job": dup[0]}
    msg = boardtool.chat_add(slug, "user", text, [photos[k]["file"] for k in want])
    files = "\n".join(f"- {boardtool.PHOTO_KINDS[k]}: `{(ROOT / photos[k]['file']).resolve().as_posix()}`" for k in want) or "- (없음 — 보드의 사진을 쓴다)"
    rep.update(MSG_ID=msg["id"], CHAT_TEXT=text.replace("\n", "\n> "), CHAT_FILES=files,
               CHAT_KIND="이미지 (Nano Banana 3)" if kind == "image" else f"영상 (Omni 1.2 Ingredients · {rep['RES']})")
    code, job = launch("board-flowchat", "board_flow_chat.md", rep, f"Flow 뮤직 채팅 {msg['id']} · {bd.get('title', slug)[:24]}",
                       {"slug": slug, "topic": bd.get("title") or slug, "msg": msg["id"]}, force=True)
    if code == 201:
        boardtool.update_chat(slug, msg["id"], job=job["id"])
    return code, {**job, "msg": msg["id"]}


def board_script(b):
    """줄거리 + 샷리스트 → Claude 가 대본(장면 글)을 쓰고 장면표를 만든다."""
    sl = shottool.load(str(b.get("shotlist") or ""))
    if not (sl.get("story") or "").strip():
        return 400, {"error": "먼저 ⓪ 탭의 「줄거리」 칸을 채워 주세요 — Claude 가 거기서 대본을 써요"}
    try:
        sec = float(b.get("seconds") or 60)
    except (TypeError, ValueError):
        sec = 60
    if not 10 <= sec <= 600:
        return 400, {"error": "전체 길이는 10~600초"}
    aspect = b.get("aspect") if b.get("aspect") in boardtool.ASPECTS else "16:9"
    mode = b.get("mode") if b.get("mode") in boardtool.MODES else "film"
    safe = lambda x: str(x or "").replace('"', "'").replace("`", "'")  # noqa: E731 — 지시서의 명령 줄에 들어간다
    return launch("board-script", "board_script.md",
                  {"SHOTS": sl["slug"], "TITLE": safe(sl.get("title") or sl["slug"])[:60], "SECONDS": f"{sec:g}", "ASPECT": aspect,
                   "MODE": boardtool.MODES[mode], "STORY": sl["story"], "STYLE": safe(sl.get("style"))[:200] or "",
                   "LIST": shottool.to_md(sl, prompts=False), "NOTE": str(b.get("note") or "").strip()[:1000] or "(없음)"},
                  f"보드 대본 쓰기 · {sl.get('title', '')[:30]}", {"shotlist": sl["slug"], "topic": sl.get("title") or sl["slug"]},
                  force=bool(b.get("force")))


def board_auto(b):
    """✨ 대본 하나로 자동 준비 — 샷리스트(인물 → 소품 → 배경) · 스타일 · 길이 · 비율 · 장면표를 Claude 가 고르고 덩어리 모션까지.
    images 를 켰을 때만 구글 Flow 로 샷리스트 그림도 만든다 (사용자가 화면에서 체크)."""
    text = str(b.get("text") or "").strip()[:8000]
    if len(text) < 10:
        return 400, {"error": "대본(또는 이야기)을 한두 줄 이상 적어 주세요"}
    first = next((x for x in text.splitlines() if x.strip()), text)
    title = str(b.get("title") or "").strip()[:60] or re.sub(r"^\s*\d+[.)]\s*", "", first).strip()[:40]
    sl = shottool.create(title, text, "")
    try:
        sec = float(b["seconds"]) if b.get("seconds") else None
    except (TypeError, ValueError):
        sec = None
    if sec is not None and not 10 <= sec <= 600:
        return 400, {"error": "전체 길이는 10~600초"}
    aspect = b.get("aspect") if b.get("aspect") in boardtool.ASPECTS else ""
    mode = b.get("mode") if b.get("mode") in boardtool.MODES else ""
    safe = lambda x: str(x or "").replace('"', "'").replace("`", "'")  # noqa: E731
    images = b.get("images") is True
    pics = "만들지 않는다 (사용자가 켜지 않음) — 이 단계는 건너뛴다."
    if images:
        folder = shottool.path_of(sl["slug"]).resolve().as_posix()
        pics = (ROOT / "prompts" / "board_auto_images.md").read_text(encoding="utf-8").replace("{{FLOW_BROWSER}}", flow_browser(sl["slug"], folder))
    return launch("board-auto", "board_auto.md",
                  {"IMAGES": pics,
                   "CREDIT": "**구글 Flow 는 2-1 단계의 샷리스트 그림(이미지)에만 쓴다** — 사용자가 허락했다. 영상 생성 · 다른 영상 앱 · 유료 API · 충전 · 구독은 금지." if images
                   else "**크레딧 · 결제가 드는 일은 하지 않는다** (글 · 이 PC 의 무료 도구만 — 이미지 생성 · 구글 Flow · 다른 영상 앱 · 유료 API 금지).",
                   "SHOTS": sl["slug"], "TITLE": safe(title), "SCRIPT": text,
                   "SECONDS": f"{sec:g}초 (사용자가 정함)" if sec else "자동 — 대본 분량에 맞게 고른다 (보통 30~180초)",
                   "ASPECT": f"{aspect} (사용자가 정함)" if aspect else "자동 — 대본에 맞게 16:9 · 9:16 · 1:1 중 고른다",
                   "MODE": f"{boardtool.MODES[mode]} (사용자가 정함)" if mode else "자동 — 노래 · 춤 · 가사 이야기면 뮤직비디오, 아니면 일반 영상",
                   "NOTE": safe(b.get("note")).strip()[:1000] or "(없음)"},
                  f"보드 자동 준비 · {title[:30]}", {"shotlist": sl["slug"], "topic": title, "images": images})


def shotlist_launch(step, b):
    sl = shottool.load(b.get("slug") or "")
    rep = {"SLUG": sl["slug"], "TITLE": (sl.get("title") or sl["slug"]).replace("`", "")}
    if step == "fill":
        if not (sl.get("story") or "").strip():
            return 400, {"error": "먼저 「줄거리」 칸에 한두 줄 적어 주세요 — Claude 가 거기서 인물·소품·배경을 골라요"}
        rep.update(STORY=sl["story"], STYLE=sl.get("style") or "(없음)", LIST=shottool.to_md(sl, prompts=False))
        return launch("shotlist-fill", "shotlist_fill.md", rep, f"샷리스트 채우기 · {sl.get('title', '')[:30]}",
                      {"shotlist": sl["slug"], "topic": sl.get("title") or sl["slug"]})
    if not sl["items"]:
        return 400, {"error": "먼저 인물 · 소품 · 배경을 넣어 주세요"}
    if any(j.get("kind") == "board-auto" and j.get("images") and j.get("shotlist") == sl["slug"] and j["status"] in ACTIVE and not j.get("stale") for j in jobs()):
        return 409, {"error": "자동 준비가 이 샷리스트의 그림을 이미 만들고 있어요 — 끝난 뒤 빈 샷만 다시 만들어 주세요"}
    if b.get("confirm") is not True:
        return 400, {"error": "구글 Flow 크레딧을 쓰는 단계예요 — 「Flow 크레딧 사용을 허락합니다」에 체크해 주세요"}
    pins = [u.strip() for u in b.get("pins") or [] if isinstance(u, str) and boardtool.PIN_RE.match(u.strip())][:boardtool.MAX_PINS]
    rep.update(LIST=shottool.to_md(sl), PINS=", ".join(pins) or "(없음)", BOARD_DIR=shottool.path_of(sl["slug"]).resolve().as_posix())
    return launch("shotlist-images", "shotlist_images.md", rep, f"샷리스트 그림 (Nano Banana 3) · {sl.get('title', '')[:30]}",
                  {"shotlist": sl["slug"], "topic": sl.get("title") or sl["slug"]}, force=bool(b.get("force")))


def board_bg(slug, kind, fn, done_msg):
    """이 PC 에서 바로 하는 일(덩어리 그림 · 덩어리 모션 · 이어 붙이기)을 뒤에서."""
    with lock:
        job = new_job(kind=kind, bg=True, slug=slug, topic=slug, status="rendering")
        rendering.add(job["id"])

    def work():
        try:
            fn(slug)
            if not canceled(job["id"]):
                update(job["id"], status="done", note=done_msg)
        except Exception as e:  # noqa: BLE001
            if not canceled(job["id"]):
                update(job["id"], status="failed", note=str(e)[-600:])
        finally:
            rendering.discard(job["id"])

    threading.Thread(target=work, daemon=True).start()
    return job


def board_post(path, b):
    try:
        if path == "/api/board/new":
            bd = boardtool.create(str(b.get("text") or "")[:20000], b.get("seconds") or None, b.get("aspect") or "16:9",
                                  str(b.get("title") or ""), str(b.get("style") or ""))
            if b.get("shotlist"):  # 대본 전에 만든 샷리스트를 이어 둔다
                shottool.load(b["shotlist"])
                bd = boardtool.update(bd["slug"], {"shotlist": b["shotlist"]})
            return 201, bd
        if path == "/api/board/script":
            return board_script(b)
        if path == "/api/board/auto":
            return board_auto(b)
        if path == "/api/board/daily":
            return board_daily(b)
        slug = b.get("slug") or ""
        boardtool.load(slug)  # 없는 보드면 ValueError
        if path == "/api/board/save":
            bd = boardtool.update(slug, b)
            return 200, board_view(bd)
        if path == "/api/board/blockout":
            return 201, board_bg(slug, "board-blockout", boardtool.blockout, "덩어리 그림 완료")
        if path == "/api/board/animatic":
            busy = [j for j in jobs() if j.get("kind") == "board-animatic" and j.get("slug") == slug and j["status"] in ACTIVE and not j.get("stale")]
            if busy:
                return 409, {"error": "덩어리 모션을 이미 만드는 중이에요", "job": busy[0]}
            draft = bool(b.get("draft"))
            return 201, board_bg(slug, "board-animatic", lambda s: boardtool.animatic(s, draft), "덩어리 모션 완료 → animatic.mp4 · 다음은 ④ 🎬 영상 제작")
        if path == "/api/board/join":
            return 201, board_bg(slug, "board-join", boardtool.join, "장면 영상 이어 붙이기 완료 (노래를 정했으면 노래까지)")
        if path == "/api/board/chat":
            return board_chat(b)
        if path == "/api/board/photo_from":
            src = str(b.get("file") or "")
            if not re.match(rf"^boards/{re.escape(slug)}/flow/chat/m\d+-\d+\.(?:png|jpg|webp)$", src):
                return 400, {"error": "채팅 답 그림만 사진 칸에 넣을 수 있어요"}
            return 201, boardtool.place_photo(slug, b.get("kind"), ROOT / src, f"chat:{Path(src).name}")
        step = path.rsplit("/", 1)[-1]
        if step in BOARD_STEPS:
            return board_launch(step, b)
    except ValueError as e:
        return 400, {"error": str(e)}
    return 404, {"error": "없는 주소입니다"}


def shotlist_post(path, b):
    try:
        if path == "/api/shotlist/new":
            return 201, shottool.create(str(b.get("title") or ""), str(b.get("story") or ""), str(b.get("style") or ""))
        slug = b.get("slug") or ""
        sl = shottool.load(slug)
        if path == "/api/shotlist/add":
            it = shottool.add_item(sl, b.get("kind"))
            return 201, {**shottool.save(sl), "added": it["id"]}
        if path == "/api/shotlist/save":
            return 200, shottool.update(slug, b)
        if path in ("/api/shotlist/fill", "/api/shotlist/images"):
            return shotlist_launch(path.rsplit("/", 1)[-1], b)
    except shottool.ConflictError as e:
        return 409, {"error": str(e)}
    except ValueError as e:
        return 400, {"error": str(e)}
    return 404, {"error": "없는 주소입니다"}


def board_put(handler, u):
    """PUT /api/board/file · /api/shotlist/file — 손으로 만든 그림 · 영상 · 인물 사진 넣기 (본문 = 파일)."""
    q = {k: v[0] for k, v in parse_qs(u.query).items()}
    name = Path(q.get("name", "file")).name
    ext = Path(name).suffix.lower()
    n = int(handler.headers.get("Content-Length") or 0)
    shots = u.path == "/api/shotlist/file"
    try:
        slug = q.get("slug", "")
        (shottool if shots else boardtool).load(slug)
        folder = (shottool if shots else boardtool).path_of(slug)
        stage = "ref" if shots else q.get("stage", "")
        ok = boardtool.IMAGE_EXT if stage in ("ref", "photo", "image") else boardtool.VIDEO_EXT if stage == "video" else set()
        if ext not in ok or not 0 < n <= MAX_BOARD_FILE:
            return 400, {"error": f"넣을 수 있는 파일: {' · '.join(sorted(ok)) or '(단계를 확인해 주세요)'} (500MB 이하)"}
        tmp = folder / "_tmp" / f"upload_{uuid.uuid4().hex[:6]}{ext}"
        tmp.parent.mkdir(parents=True, exist_ok=True)
        with open(tmp, "wb") as f:
            left = n
            while left > 0 and (chunk := handler.rfile.read(min(1 << 20, left))):
                f.write(chunk)
                left -= len(chunk)
        try:
            if shots:
                return 201, shottool.place(slug, q.get("item", ""), q.get("shot", ""), tmp, f"upload:{name}")
            if stage == "photo":
                return 201, boardtool.place_photo(slug, q.get("kind", ""), tmp, f"upload:{name}")
            return 201, boardtool.place(slug, stage, int(q.get("scene") or 0), tmp, f"upload:{name}")
        finally:
            tmp.unlink(missing_ok=True)
    except ValueError as e:
        return 400, {"error": str(e)}


class Server(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"  # 윈도우: 서버 두 개가 같은 주소로 뜨지 않게 끈다. 리눅스: 끄자마자 다시 켤 수 있게 켠다 (켜진 서버가 있으면 여전히 막힌다)


def videos():
    out = []
    for f in VIDEOS.glob("*/video.json"):
        v = read_json(f)
        if not v:
            continue
        s, d = f.parent.name, f.parent
        still = next(iter(sorted((d / "stills").glob("s*.jpg"))), None)
        out.append({"slug": s, "title": v.get("title"), "date": v.get("date", ""), "topic": v.get("topic"), "scenes": len(v.get("scenes", [])),
                    "duration": (v.get("render") or {}).get("duration") or v.get("estimate"), "variant_labels": variants.describe(v.get("variant") or {}),
                    "video": f"videos/{s}/final.mp4" if (d / "final.mp4").is_file() else "",
                    "thumb": f"videos/{s}/thumb.jpg" if (d / "thumb.jpg").is_file() else f"videos/{s}/stills/{still.name}" if still else ""})
    return sorted(out, key=lambda v: (v["date"], v["slug"]), reverse=True)


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".srt": "text/plain; charset=utf-8", ".md": "text/plain; charset=utf-8"}

    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT), **kw)

    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def send_json(self, code, data):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_video(self, fp):
        """앞뒤 이동을 위한 Range 응답."""
        size = fp.stat().st_size
        m = re.match(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
        a = int(m[1]) if m else 0
        b = min(int(m[2]) if m and m[2] else size - 1, size - 1)
        if a > b:
            return self.send_error(416)
        self.send_response(206 if m else 200)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(b - a + 1))
        if m:
            self.send_header("Content-Range", f"bytes {a}-{b}/{size}")
        self.end_headers()
        with open(fp, "rb") as f:
            f.seek(a)
            left = b - a + 1
            try:
                while left > 0 and (chunk := f.read(min(1 << 18, left))):
                    self.wfile.write(chunk)
                    left -= len(chunk)
            except ConnectionError:
                pass

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        path = unquote(u.path)
        if path == "/api/health":
            return self.send_json(200, {"provider": PROVIDER, "mode": MODE})
        if path == "/api/jobs":
            return self.send_json(200, {"jobs": jobs()})
        if path == "/api/cast":
            m = cast_read(q.get("set"))
            return self.send_json(200, m) if m else self.send_json(404, {"error": "없는 후보 목록이에요"})
        if path == "/api/cast/img":
            fp = cast_file(q.get("set"), q.get("id"), cut=q.get("raw") != "1")
            if not fp:
                return self.send_error(404)
            data = fp.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            return self.wfile.write(data)
        if path == "/api/cast/all":
            return self.send_json(200, cast_all())
        if path == "/api/cast/anim":
            ok = SET_RE.match(q.get("set", "")) and CID_RE.match(q.get("id", ""))
            fp = CAST / q["set"] / f"{q['id']}_anim.mp4" if ok else None
            return self.send_video(fp) if fp and fp.is_file() else self.send_error(404)
        if path == "/api/videos":
            return self.send_json(200, {"videos": videos()})
        if path == "/api/boards":
            return self.send_json(200, read_json(boardtool.BOARDS / "index.json", {"boards": []}))
        if path == "/api/board/options":
            return self.send_json(200, board_options())
        if path == "/api/board":
            try:
                bd = boardtool.load(q.get("slug", ""))
                return self.send_json(200, board_view(bd))
            except ValueError as e:
                return self.send_json(404, {"error": str(e)})
        if path == "/api/shotlists":
            return self.send_json(200, read_json(shottool.SHOTLISTS / "index.json", {"shotlists": []}))
        if path == "/api/shotlist/options":
            return self.send_json(200, {"kinds": {k: {"label": v["label"], "icon": v["icon"], "shots": [{"key": a, "label": b} for a, b, _ in v["shots"]]}
                                                  for k, v in shottool.KINDS.items()}})
        if path == "/api/shotlist":
            try:
                return self.send_json(200, shottool.load(q.get("slug", "")))
            except ValueError as e:
                return self.send_json(404, {"error": str(e)})
        if path == "/api/eleven":
            return self.send_json(200, elevoices.catalog())
        if path == "/api/motionzip":
            m, err = motionzip.check({"auto": True} if q.get("auto") else {"url": q.get("url", "")})
            return self.send_json(400, {"error": err}) if err else self.send_json(200, {k: m[k] for k in ("auto", "count", "url", "id", "kind", "title", "cat", "prompt", "image") if k in m})
        if path == "/api/variants":
            v = variants.pick(q)
            return self.send_json(200, {"catalog": variants.catalog(), "next": v})
        if path == "/api/video":
            slug = q.get("slug", "")
            v = read_json(VIDEOS / slug / "video.json") if SLUG_RE.match(slug) else None
            if not v:
                return self.send_json(404, {"error": "없는 영상입니다"})
            d = VIDEOS / slug
            plan = d / "research" / "plan.md"
            return self.send_json(200, {"video": v, "problems": problems(slug, stills=False), "labels": variants.describe(v.get("variant") or {}),
                                        "plan": plan.read_text(encoding="utf-8")[:20000] if plan.is_file() else "",
                                        "final": (d / "final.mp4").is_file(), "stills": sorted(p.name for p in (d / "stills").glob("s*.jpg"))})
        if not PUBLIC.match(path):
            return self.send_error(404)
        if path.endswith(".mp4"):
            fp = ROOT / path.lstrip("/")
            return self.send_video(fp) if fp.is_file() else self.send_error(404)
        return super().do_GET()

    do_HEAD = do_GET

    def do_PUT(self):
        """장면 보드 · 샷리스트에 파일 넣기 — 사용자 지정 헤더로 다른 사이트의 몰래 보내기를 막는다."""
        u = urlparse(self.path)
        origin = self.headers.get("Origin")
        if self.headers.get("X-Makelong-Upload") != "1" or (origin and urlparse(origin).netloc != self.headers.get("Host")):
            return self.send_json(403, {"error": "허용되지 않은 요청입니다"})
        if u.path in ("/api/board/file", "/api/shotlist/file"):
            return self.send_json(*board_put(self, u))
        return self.send_json(404, {"error": "없는 주소입니다"})

    def do_POST(self):
        # 다른 웹사이트가 몰래 버튼을 누르지 못하게
        origin = self.headers.get("Origin")
        if urlparse(self.path).path == "/api/upload":  # 파일 본문 — 사용자 지정 헤더로 다른 사이트의 몰래 보내기를 막는다
            if self.headers.get("X-Makelong-Upload") != "1" or (origin and urlparse(origin).netloc != self.headers.get("Host")):
                return self.send_json(403, {"error": "허용되지 않은 요청입니다"})
            return self.send_json(*upload(self))
        if not (self.headers.get("Content-Type") or "").startswith("application/json") or (origin and urlparse(origin).netloc != self.headers.get("Host")):
            return self.send_json(403, {"error": "허용되지 않은 요청입니다"})
        try:
            b = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            assert isinstance(b, dict)
        except (ValueError, AssertionError):
            return self.send_json(400, {"error": "잘못된 요청입니다"})
        if self.path == "/api/refs":
            topic = " ".join(str(b.get("topic") or "").split())[:200]
            if not topic:
                return self.send_json(400, {"error": "주제를 적어 주세요"})
            try:
                return self.send_json(200, find(topic))
            except Exception as e:
                return self.send_json(502, {"error": str(e)[:300]})
        if self.path == "/api/channel":
            try:
                c = channel(str(b.get("url") or "")[:300])
            except OSError as e:
                return self.send_json(502, {"error": f"유튜브에 연결하지 못했어요 ({e})"})
            return self.send_json(200, c) if c else self.send_json(400, {"error": "유튜브 채널 링크를 확인해 주세요 (예: youtube.com/@채널이름)"})
        if self.path == "/api/meta":
            return self.send_json(*meta_ask(b))
        if self.path == "/api/cast/start":
            return self.send_json(*cast_start(b))
        if self.path == "/api/cast/change":
            return self.send_json(*cast_change(b))
        if self.path == "/api/cast/animate":
            return self.send_json(*cast_animate(b))
        if self.path == "/api/cast/delete":
            return self.send_json(*cast_delete(b))
        if self.path == "/api/make":
            return self.send_json(*prepare(b))
        if self.path == "/api/job/cancel":
            return self.send_json(*cancel_job(b))
        if self.path.startswith("/api/board/"):
            return self.send_json(*board_post(self.path, b))
        if self.path.startswith("/api/shotlist/"):
            return self.send_json(*shotlist_post(self.path, b))
        if self.path == "/api/render":
            return self.send_json(*render(str(b.get("slug") or "")))
        return self.send_json(404, {"error": "없는 주소입니다"})


if __name__ == "__main__":
    JOBS.mkdir(parents=True, exist_ok=True)
    for f in CAST.glob("*/cast.json") if CAST.is_dir() else []:  # 서버가 꺼지며 멈춘 후보
        m = read_json(f) or {}
        stuck = False
        for c in m.get("candidates", []):
            if c.get("status") in ("queued", "making"):
                c.update(status="failed", error="서버가 다시 켜져서 멈췄어요. 체인지를 눌러 주세요")
                stuck = True
            if (c.get("anim") or {}).get("status") == "making":
                c["anim"].update(status="failed", error="서버가 다시 켜져서 멈췄어요. 다시 눌러 주세요")
                stuck = True
        if stuck:
            write_json(f, m)
    for old in UPLOADS.glob("*") if UPLOADS.is_dir() else []:  # 만들지 않고 버려진 업로드는 사흘 뒤 지운다
        if time.time() - old.stat().st_mtime > 3 * 86400:
            shutil.rmtree(old, ignore_errors=True)
    try:
        srv = Server((HOST, PORT), Handler)
    except OSError:
        sys.exit(f"이미 켜져 있습니다 → http://localhost:{PORT}")
    threading.Thread(target=watch, daemon=True).start()
    print(f"makelong → http://{'localhost' if HOST == '127.0.0.1' else HOST}:{PORT}")
    srv.serve_forever()
