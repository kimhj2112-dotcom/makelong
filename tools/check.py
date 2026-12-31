"""video.json 검사 — 통과해야 '준비 완료' 알림과 영상 생성이 된다.  python tools/check.py <slug>"""
import sys

from common import SLUG_RE, VIDEOS, media, read_json
from motion import BESIDE_PRESENTER, GRAPHICS, custom_problems, scene_motion_problems


def problems(slug, stills=True):
    if not SLUG_RE.match(slug):
        return [f"slug 형식이 아닙니다: {slug}"]
    v = read_json(VIDEOS / slug / "video.json")
    if not v:
        return ["video.json 이 없거나 깨졌습니다"]
    bad = [f"'{k}' 가 비어 있습니다" for k in ("slug", "title", "date", "topic", "scenes", "variant") if not v.get(k)]
    if v.get("slug") != slug:
        bad.append("slug 가 폴더 이름과 다릅니다")
    bad += custom_problems(v.get("variant") or {})
    poses = (v.get("presenter") or {}).get("poses") or {}
    for k, f in poses.items():
        if not (VIDEOS / slug / f).is_file():
            bad.append(f"강사 포즈 '{k}' 파일이 없습니다: {f} (tools/presenter.py)")
    for i, s in enumerate(v.get("scenes") or [], 1):
        if not (s.get("narration") or "").strip():
            bad.append(f"{i}번 장면: narration 이 없습니다")
        if s.get("motion") is not None:
            bad += [f"{i}번 장면: {x}" for x in scene_motion_problems(s["motion"])]
        g = s.get("graphic")
        if g:
            if g.get("type") not in GRAPHICS:
                bad.append(f"{i}번 장면: 없는 그래픽 종류 {g.get('type')}")
            else:
                bad += [f"{i}번 장면: {g['type']} 에 '{k}' 가 필요합니다" for k in GRAPHICS[g["type"]][1] if g.get(k) in (None, "", [])]
        p = s.get("presenter")
        if p:
            if not poses:
                bad.append(f"{i}번 장면: presenter 가 있는데 video.json 에 강사 포즈가 없습니다 (tools/presenter.py)")
            for x in [p.get("pose")] if isinstance(p.get("pose"), str) else p.get("pose") or []:
                if poses and x not in poses:
                    bad.append(f"{i}번 장면: 없는 강사 포즈 '{x}' (있는 것: {', '.join(poses)})")
            if p.get("mode", "stage") not in ("stage", "full", "pip"):
                bad.append(f"{i}번 장면: presenter.mode 는 stage · full · pip 중 하나입니다")
            elif p.get("mode", "stage") != "pip" and g and g.get("type") not in BESIDE_PRESENTER:
                bad.append(f"{i}번 장면: 강사가 서 있는(stage·full) 장면에는 {'·'.join(sorted(BESIDE_PRESENTER))} 그래픽만 — {g.get('type')} 는 mode 를 pip 으로")
        f = s.get("footage") or {}
        for c in f.get("clips", []) if not f.get("query") else []:  # 사용자가 준 영상 (materials.py cut)
            if not (media(slug) / c.get("file", "")).is_file():
                bad.append(f"{i}번 장면: 영상 파일이 없습니다 {c.get('file')} (materials.py cut)")
        if f.get("image") and not (VIDEOS / slug / f["image"]).is_file():
            bad.append(f"{i}번 장면: 사진이 없습니다 {f['image']}")
        if f.get("query") and not any((media(slug) / c["file"]).is_file() for c in f.get("clips", [])):
            bad.append(f"{i}번 장면: Pexels 영상이 없습니다 (받거나 footage 를 지우세요)")
        if stills and not (VIDEOS / slug / "stills" / f"s{i:03d}.jpg").is_file():
            bad.append(f"{i}번 장면: 스틸이 없습니다 (render.py --stills)")
    return bad


if __name__ == "__main__":
    b = problems(sys.argv[1])
    print("\n".join(b) or "이상 없음")
    sys.exit(bool(b))
