"""video.json 검사 — 통과해야 '준비 완료' 알림과 영상 생성이 된다.  python tools/check.py <slug>"""
import sys

from common import SLUG_RE, VIDEOS, media, read_json
from motion import GRAPHICS


def problems(slug, stills=True):
    if not SLUG_RE.match(slug):
        return [f"slug 형식이 아닙니다: {slug}"]
    v = read_json(VIDEOS / slug / "video.json")
    if not v:
        return ["video.json 이 없거나 깨졌습니다"]
    bad = [f"'{k}' 가 비어 있습니다" for k in ("slug", "title", "date", "topic", "scenes", "variant") if not v.get(k)]
    if v.get("slug") != slug:
        bad.append("slug 가 폴더 이름과 다릅니다")
    for i, s in enumerate(v.get("scenes") or [], 1):
        if not (s.get("narration") or "").strip():
            bad.append(f"{i}번 장면: narration 이 없습니다")
        g = s.get("graphic")
        if g:
            if g.get("type") not in GRAPHICS:
                bad.append(f"{i}번 장면: 없는 그래픽 종류 {g.get('type')}")
            else:
                bad += [f"{i}번 장면: {g['type']} 에 '{k}' 가 필요합니다" for k in GRAPHICS[g["type"]][1] if g.get(k) in (None, "", [])]
        f = s.get("footage") or {}
        if f.get("query") and not any((media(slug) / c["file"]).is_file() for c in f.get("clips", [])):
            bad.append(f"{i}번 장면: Pexels 영상이 없습니다 (받거나 footage 를 지우세요)")
        if stills and not (VIDEOS / slug / "stills" / f"s{i:03d}.jpg").is_file():
            bad.append(f"{i}번 장면: 스틸이 없습니다 (render.py --stills)")
    return bad


if __name__ == "__main__":
    b = problems(sys.argv[1])
    print("\n".join(b) or "이상 없음")
    sys.exit(bool(b))
