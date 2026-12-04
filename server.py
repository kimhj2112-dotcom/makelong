"""makelong 로컬 서버 — 롱폼 영상 제작 작업실.   python server.py → http://localhost:8773

  GET  /api/videos /api/video?slug= /api/jobs /api/variants /api/health
  POST /api/refs     {"topic"}                                     제미나이가 찾은 유튜브 조회수 상위 5개
  POST /api/make     {"topic"?, "refs"?: [url], "minutes", "variant", "review"?}  버튼 한 번 → Paseo로 Claude 실행
                     주제·참조 영상이 비면 알아서 고르고, 준비가 끝나면 이어서 렌더까지 (review=true 면 렌더 전에 멈춤)
  POST /api/render   {"slug"}                                      준비된 영상을 이 PC에서 렌더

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
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

sys.path.insert(0, str(Path(__file__).parent / "tools"))
import variant as variants  # noqa: E402
from check import problems  # noqa: E402
from common import JOBS, LOCAL, ROOT, SLUG_RE, VIDEOS, read_json, write_json  # noqa: E402
from job import ACTIVE, update  # noqa: E402
from refs import find, video_id  # noqa: E402

HOST = os.environ.get("MAKELONG_HOST", "127.0.0.1")
PORT = int(os.environ.get("MAKELONG_PORT", "8773"))
PROVIDER = os.environ.get("MAKELONG_PROVIDER", "claude")
MODE = os.environ.get("MAKELONG_MODE", "auto")  # 결제가 아니면 묻지 않고 진행 (사용자 지시 2026-12-01). default = 매번 허가
MINUTES = (3, 5, 8, 12, 15)
PUBLIC = re.compile(r"^/(?:|index\.html|video\.html|favicon\.ico|assets/[\w.-]+|docs/[\w.-]+|videos/[\w-]+/(?:final\.mp4|thumb\.jpg|captions\.srt|stills/s\d+\.jpg))$")
lock = threading.Lock()
rendering = set()  # 이 서버가 지금 렌더 중인 작업 id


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
            if j.get("kind") == "render":
                j["stale"] = j["id"] not in rendering
            else:
                st = agent_status() if st is None else st
                j["agent_status"] = st.get(j.get("agent_id"), "unknown")
                j["stale"] = j["agent_status"] not in ("running", "initializing", "unknown")
        out.append(j)
    return sorted(out, key=lambda j: j["created"], reverse=True)


def new_job(**kw):
    now = datetime.now()
    job = {"id": now.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4], "created": now.isoformat(timespec="seconds"), "status": "queued", **kw}
    write_json(JOBS / f"{job['id']}.json", job)
    return job


def prepare(b):
    topic = " ".join(str(b.get("topic") or "").split())[:200]
    ids = list(dict.fromkeys(video_id(u) for u in b.get("refs") or [] if isinstance(u, str) and video_id(u)))[:3]
    minutes = b.get("minutes") if b.get("minutes") in MINUTES else 5
    urls = [f"https://www.youtube.com/watch?v={i}" for i in ids]
    with lock:
        if not b.get("force") and any(j["status"] in ACTIVE and not j.get("stale") for j in jobs()):
            return 409, {"error": "이미 만들고 있는 영상이 있습니다"}
        want = b.get("variant") if isinstance(b.get("variant"), dict) else {}
        v = variants.pick({k: x for k, x in want.items() if isinstance(x, str)})
        v["voice_engine"] = "eleven" if b.get("eleven") is True else "edge"
        job = new_job(kind="prepare", auto=b.get("review") is not True, root=str(ROOT), topic=topic, minutes=minutes, refs=urls, variant=v, variant_labels=variants.describe(v))
    text = (ROOT / "prompts" / "prepare.md").read_text(encoding="utf-8")
    for k, x in {"JOB_ID": job["id"], "DATE": datetime.now().strftime("%Y-%m-%d"), "MINUTES": str(minutes), "CHARS": str(minutes * 370),
                 "URLS": "\n".join(f"  - {u}" for u in urls) or "  - (자동 선정)",
                 "GUIDE": variants.ANGLES[v["angle"]]["guide"], "VARIANT": variants.prompt_block(v), "TOPIC": topic or "(자동 선정)", "TMP": (LOCAL / "tmp" / job["id"]).as_posix()}.items():
        text = text.replace("{{" + k + "}}", x)
    try:
        out = paseo(["run", "--no-wait", "--json", "--provider", PROVIDER, *(["--mode", MODE] if MODE != "default" else []),
                     "--title", f"makelong 롱폼 v{v['version']} · {topic[:40] or '주제 자동 선정'}", "--label", "app=makelong", "--label", f"job={job['id']}",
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
            r = subprocess.run([sys.executable, str(ROOT / "tools/render.py"), slug, "--job", job["id"]], capture_output=True,
                               encoding="utf-8", errors="replace", cwd=ROOT, env={**os.environ, "PYTHONUTF8": "1"})
            if r.returncode and (read_json(JOBS / f"{job['id']}.json") or {}).get("status") != "failed":
                update(job["id"], status="failed", note=r.stderr[-400:])
        finally:
            rendering.discard(job["id"])

    threading.Thread(target=work, daemon=True).start()
    return 201, job


def watch():
    """준비가 끝난 자동 작업은 버튼을 기다리지 않고 바로 영상을 만든다."""
    while True:
        time.sleep(5)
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


class Server(ThreadingHTTPServer):
    allow_reuse_address = False  # 윈도우에서 서버 두 개가 같은 주소로 뜨지 않게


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
        if path == "/api/videos":
            return self.send_json(200, {"videos": videos()})
        if path == "/api/variants":
            v = variants.pick(q)
            return self.send_json(200, {"catalog": variants.catalog(), "next": v})
        if path == "/api/video":
            slug = q.get("slug", "")
            v = read_json(VIDEOS / slug / "video.json") if SLUG_RE.match(slug) else None
            if not v:
                return self.send_json(404, {"error": "없는 영상입니다"})
            d = VIDEOS / slug
            return self.send_json(200, {"video": v, "problems": problems(slug, stills=False), "labels": variants.describe(v.get("variant") or {}),
                                        "final": (d / "final.mp4").is_file(), "stills": sorted(p.name for p in (d / "stills").glob("s*.jpg"))})
        if not PUBLIC.match(path):
            return self.send_error(404)
        if path.endswith(".mp4"):
            fp = ROOT / path.lstrip("/")
            return self.send_video(fp) if fp.is_file() else self.send_error(404)
        return super().do_GET()

    do_HEAD = do_GET

    def do_POST(self):
        # 다른 웹사이트가 몰래 버튼을 누르지 못하게
        origin = self.headers.get("Origin")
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
        if self.path == "/api/make":
            return self.send_json(*prepare(b))
        if self.path == "/api/render":
            return self.send_json(*render(str(b.get("slug") or "")))
        return self.send_json(404, {"error": "없는 주소입니다"})


if __name__ == "__main__":
    JOBS.mkdir(parents=True, exist_ok=True)
    try:
        srv = Server((HOST, PORT), Handler)
    except OSError:
        sys.exit(f"이미 켜져 있습니다 → http://localhost:{PORT}")
    threading.Thread(target=watch, daemon=True).start()
    print(f"makelong → http://{'localhost' if HOST == '127.0.0.1' else HOST}:{PORT}")
    srv.serve_forever()
