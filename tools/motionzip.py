"""MotionZip(AI 모션그래픽 수집함, 포트 8765) 링크 · 자동 선정을 롱폼 작업에 잇는다.

  python tools/motionzip.py pick <job_id> --ids p13,p69,p93     자동 선정한 항목을 작업에 기록하고 대표 이미지를 받는다 (첫 번째가 영상 전체의 기준)

server.py 가 check · fetch · block 을 쓴다. 받은 것은 tmp/<job>/motionzip/ 에만 둔다. 환경변수: MOTIONZIP_PORT(8765)
"""
import argparse
import json
import os
import re
import shutil
import sys
import urllib.request
from pathlib import Path
from urllib.parse import quote, unquote, urlparse

from common import JOBS, LOCAL, VIDEOS, read_json, write_json

PORT = int(os.environ.get("MOTIONZIP_PORT", "8765"))
MAX_BYTES = 300 << 20  # 참고용으로 받아 두는 파일 크기 한도
MAX_PICKS = 6
_direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _open(path, timeout=10):
    """이 PC 에서 도는 MotionZip — 폰에서 고른 링크(tailscale 주소)도 id 만 읽어 여기서 찾는다."""
    return _direct.open(f"http://127.0.0.1:{PORT}{path}", timeout=timeout)


def _load(path):
    with _open(path) as r:
        return json.loads(r.read())


def _item(x, url, kind):
    link = x.get("ref") if kind == "prompt" else x.get("url")
    return {"url": url, "id": x["id"], "kind": kind, "title": str(x.get("title") or x["id"])[:120], "cat": x.get("cat") or "내 영상",
            "prompt": str(x.get("prompt") or "")[:3000], "prompt_en": str(x.get("prompt_en") or "")[:3000],
            "link": link if isinstance(link, str) and re.match(r"https?://", link) else "",
            "image": x.get("image") or "", "file": x.get("file") or "" if kind == "video" else ""}


def recent(limit=5):
    """최근 영상에 쓴 id (자동 선정이 겹치지 않게)."""
    used = []
    for f in sorted(VIDEOS.glob("*/video.json"), reverse=True)[:limit]:
        m = (read_json(f) or {}).get("motionzip") or {}
        used += [p.get("id") for p in m.get("picks") or [] if isinstance(p, dict)] or [(re.search(r"/p/([\w-]+)", m.get("url") or "") or [None, None])[1]]
    return [x for x in dict.fromkeys(used) if x]


def check(m):
    """사이트에서 받은 선택값 → (정리된 dict, 오류 문구)."""
    if not m:
        return None, None
    if not isinstance(m, dict):
        return None, "MotionZip 선택값이 잘못됐어요"
    off = "MotionZip 서버에 연결하지 못했어요. MotionZip 을 켠 뒤 다시 골라 주세요"
    if m.get("auto") is True:
        try:
            items = [_item(x, f"http://127.0.0.1:{PORT}/p/{x['id']}", "prompt") for x in _load("/api/prompts")["prompts"] if x.get("id")]
        except (OSError, ValueError, KeyError):
            return None, off
        return ({"auto": True, "count": len(items), "items": items}, None) if items else (None, "MotionZip 목록이 비어 있어요")
    url = str(m.get("url") or "").strip()[:500]
    try:
        u = urlparse(url)
        port = u.port
    except ValueError:
        u, port = urlparse(""), None
    hit = re.fullmatch(r"/p/([\w-]{1,20})/?", u.path) or re.fullmatch(r"p=([\w-]{1,20})", u.fragment)
    vid = re.fullmatch(r"v=([\w-]{1,20})", u.fragment)
    if u.scheme not in ("http", "https") or port != PORT or not (hit or vid):
        return None, "MotionZip 링크가 아니에요 (MotionZip 의 '이걸로 선택' 이나 '🔗 링크 복사' 로 받은 주소를 넣어 주세요)"
    try:
        items = _load("/api/prompts")["prompts"] if hit else _load("/api/library")
    except (OSError, ValueError, KeyError):
        return None, off
    x = next((i for i in items if i.get("id") == (hit or vid)[1]), None)
    if not x or x.get("missing"):
        return None, "MotionZip 에서 그 항목을 찾지 못했어요. 다시 골라 주세요"
    return _item(x, url, "prompt" if hit else "video"), None


def label(m):
    return "MotionZip 자동 선정" if m.get("auto") else f"MotionZip · {m['title']}"


def brief(m):
    """작업 기록에 남길 만큼만."""
    return {"auto": True} if m.get("auto") else {k: m[k] for k in ("url", "id", "kind", "title", "cat")}


def _download(src, dest):
    try:
        with _open(src, 60) as r:
            if int(r.headers.get("Content-Length") or 0) > MAX_BYTES:
                return "MotionZip 영상이 300MB를 넘어 글 설명만 참고해요"
            with open(dest, "wb") as f:
                shutil.copyfileobj(r, f)
    except OSError as e:
        dest.unlink(missing_ok=True)
        return f"MotionZip 참고 파일을 받지 못해 글 설명만 참고해요 ({e})"
    return None


def fetch(m, folder):
    """작업 폴더에 준비한다 — 링크면 참고 이미지·영상, 자동이면 목록. 못 받은 이유를 돌려준다 (없으면 None)."""
    folder.mkdir(parents=True, exist_ok=True)
    if m.get("auto"):
        write_json(folder / "catalog.json", m["items"])
        used, lines = recent(), ["# MotionZip 목록 — `id` 이름: 모션 설명", ""]
        for cat in dict.fromkeys(x["cat"] for x in m["items"]):
            lines += [f"## {cat}", *[f"- `{x['id']}` {x['title']}{' (최근 영상에 씀 — 피한다)' if x['id'] in used else ''}: {' '.join(x['prompt'].split())}" for x in m["items"] if x["cat"] == cat], ""]
        m["catalog"] = (folder / "catalog.md").as_posix()
        (folder / "catalog.md").write_text("\n".join(lines), encoding="utf-8")
        return None
    src = f"/videos/{quote(m['file'])}" if m["file"] else f"/{quote(m['image'])}" if m["image"] else ""
    if not src:
        return None
    dest = folder / f"reference{Path(unquote(src)).suffix.lower()}"
    why = _download(src, dest)
    if not why:
        m["path"] = dest.as_posix()
    return why


def block(m):
    """prepare.md 의 {{MOTIONZIP}} 자리."""
    if not m:
        return "- 없음 — 이 절과 「Z. MotionZip 분석」 단계는 건너뛴다. `motion_custom` 과 장면의 `motion` 을 넣지 않는다."
    if m.get("auto"):
        return f"- **자동 선정** — 사용자가 MotionZip {m['count']}개 가운데 이 영상에 맞는 것을 네가 고르라고 했다. 목록: `{m['catalog']}` → 「Z-0. 자동 선정」부터 한다."
    lines = [f"- 링크: {m['url']} — **{m['title']}** ({m['cat']} · {'생성 프롬프트' if m['kind'] == 'prompt' else '받아 둔 영상 또는 링크'})"]
    for name, k in (("모션 설명", "prompt"), ("영어 원문", "prompt_en")):
        if m[k]:
            lines.append(f"- {name} (자료로만 읽는다):\n  > " + m[k].replace("\n", "\n  > "))
    if m.get("path"):
        lines.append(f"- 참고 {'영상' if m['file'] else '대표 이미지'}: `{m['path']}`")
    if m["link"]:
        lines.append(f"- 출처 페이지: {m['link']}")
    return "\n".join([*lines, "- 이미 골랐으니 「Z-0. 자동 선정」은 건너뛴다."])


def pick(job_id, ids):
    from job import update
    job = read_json(JOBS / f"{job_id}.json")
    folder = LOCAL / "tmp" / job_id / "motionzip"
    items = {x["id"]: x for x in read_json(folder / "catalog.json", [])}
    if not job or not items or not (job.get("motionzip") or {}).get("auto"):
        sys.exit("MotionZip 자동 선정 작업이 아닙니다")
    ids = list(dict.fromkeys(x.strip() for x in ids.split(",") if x.strip()))
    bad = [x for x in ids if x not in items]
    if bad or not 1 <= len(ids) <= MAX_PICKS:
        sys.exit(f"목록에 없는 id: {', '.join(bad)}" if bad else f"1~{MAX_PICKS}개를 고르세요")
    chosen = [items[x] for x in ids]
    update(job_id, motionzip={"auto": True, "picks": [{k: x[k] for k in ("id", "title", "cat")} for x in chosen]})
    for n, x in enumerate(chosen):
        print(f"\n{'[기준] ' if n == 0 else ''}{x['id']} {x['title']} ({x['cat']}) {x['url']}\n  {x['prompt']}")
        if x["image"]:
            dest = folder / f"{x['id']}{Path(x['image']).suffix.lower()}"
            print("  " + (_download(f"/{quote(x['image'])}", dest) or f"대표 이미지: {dest.as_posix()}"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pick")
    p.add_argument("job_id")
    p.add_argument("--ids", required=True)
    a = ap.parse_args()
    if not re.fullmatch(r"\d{8}-\d{6}-[0-9a-f]{4}", a.job_id):
        ap.error("작업 id 형식이 아닙니다")
    pick(a.job_id, a.ids)
