"""사용자가 올린 참고 자료를 에이전트가 읽기 쉬운 모양으로 바꾼다 (원본은 그대로 둔다).

  python tools/materials.py prep <폴더>
      영상 → 장면 모음 사진(contact sheet) · 길이,  워드·파워포인트·엑셀·한글(hwpx) → 글자(.txt),
      큰 사진 → 줄인 사본,  소리 → 길이.  결과 목록은 <폴더>/_index.md (파생 파일은 <폴더>/_read/)
  python tools/materials.py cut <slug> <영상> --start 12 --end 20 [--name 이름]
      사용자 영상의 한 구간을 잘라 장면 배경으로 쓸 수 있게 → footage.clips 에 넣을 "file" 을 출력
  python tools/materials.py image <slug> <사진> [--name 이름]
      사용자 사진을 videos/<slug>/images/ 로 복사 → footage.image 에 넣을 경로를 출력
"""
import argparse
import re
import shutil
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from common import SLUG_RE, VIDEOS, ffmpeg, media, probe_duration

IMAGE = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}
VIDEO = {".mp4", ".mov", ".webm", ".mkv", ".m4v", ".avi"}
AUDIO = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"}


def clock(x):
    return f"{int(x // 60)}:{int(x % 60):02d}"


def xml_text(data, tag):
    """XML 안의 글자 조각(tag 로 끝나는 요소)을 문단 단위로."""
    root = ElementTree.fromstring(data)
    out, para = [], []
    for el in root.iter():
        name = el.tag.rsplit("}", 1)[-1]
        if name in ("p", "br") and para:
            out.append("".join(para))
            para = []
        if name == tag and el.text:
            para.append(el.text)
    if para:
        out.append("".join(para))
    return "\n".join(x for x in out if x.strip())


def office_text(fp):
    ext = fp.suffix.lower()
    with zipfile.ZipFile(fp) as z:
        names = z.namelist()
        if ext == ".docx":
            return xml_text(z.read("word/document.xml"), "t")
        if ext == ".pptx":
            slides = sorted((n for n in names if re.match(r"ppt/slides/slide\d+\.xml$", n)), key=lambda n: int(re.findall(r"\d+", n)[-1]))
            parts = []
            for k, n in enumerate(slides, 1):
                notes = f"ppt/notesSlides/notesSlide{k}.xml"
                body = xml_text(z.read(n), "t")
                memo = xml_text(z.read(notes), "t") if notes in names else ""
                parts.append(f"## 슬라이드 {k}\n{body}" + (f"\n(발표자 메모) {memo}" if memo else ""))
            return "\n\n".join(parts)
        if ext == ".xlsx":
            shared = []
            if "xl/sharedStrings.xml" in names:
                root = ElementTree.fromstring(z.read("xl/sharedStrings.xml"))
                shared = ["".join(t.text or "" for t in si.iter() if t.tag.endswith("}t")) for si in root if si.tag.endswith("}si")]
            parts = []
            for n in sorted(x for x in names if re.match(r"xl/worksheets/sheet\d+\.xml$", x)):
                rows = []
                for row in ElementTree.fromstring(z.read(n)).iter():
                    if not row.tag.endswith("}row"):
                        continue
                    cells = []
                    for c in row:
                        v = next((x.text for x in c.iter() if x.tag.endswith("}v") or x.tag.endswith("}t")), None) or ""
                        if c.get("t") == "s" and v.isdigit() and int(v) < len(shared):
                            v = shared[int(v)]
                        cells.append(v)
                    rows.append(" | ".join(cells))
                parts.append(f"## {Path(n).stem}\n" + "\n".join(rows[:400]))
            return "\n\n".join(parts)
        if ext == ".hwpx":
            secs = sorted(n for n in names if re.match(r"Contents/section\d+\.xml$", n))
            return "\n\n".join(xml_text(z.read(n), "t") for n in secs)
    return ""


def to_pdf(fp, out):
    """리브레오피스가 있으면 문서 모양 그대로 PDF 로 (Read 로 슬라이드 그림까지 볼 수 있게)."""
    exe = shutil.which("soffice") or shutil.which("soffice.exe")
    if not exe:
        for c in (Path("C:/Program Files/LibreOffice/program/soffice.exe"), Path("C:/Program Files (x86)/LibreOffice/program/soffice.exe")):
            if c.is_file():
                exe = str(c)
    if not exe:
        return None
    import subprocess
    try:
        subprocess.run([exe, "--headless", "--convert-to", "pdf", "--outdir", str(out), str(fp)], capture_output=True, timeout=180)
    except Exception:
        return None
    pdf = out / (fp.stem + ".pdf")
    return pdf if pdf.is_file() else None


def sheet(fp, out, frames=12):
    """영상 → 4×3 장면 모음 사진. 10분이 넘으면 두 장."""
    dur = probe_duration(fp)
    pages = 2 if dur > 600 else 1
    n = frames * pages
    rate = n / max(dur, 1)
    pat = out / f"{fp.stem}_sheet%d.jpg"
    ffmpeg(["-i", fp, "-vf", f"fps={rate:.6f},scale=480:-2,tile=4x3:padding=6:color=black", "-frames:v", pages, "-q:v", 4, pat])
    return dur, sorted(out.glob(f"{fp.stem}_sheet*.jpg")), dur / n


def small(fp, out):
    """긴 변 1600px 이 넘거나 4MB 가 넘는 사진 → 줄인 사본."""
    from PIL import Image, ImageOps
    with Image.open(fp) as im:
        w, h = im.size
        if max(w, h) <= 1600 and fp.stat().st_size < 4 << 20 and fp.suffix.lower() in (".jpg", ".jpeg", ".png"):
            return None, (w, h)
        im = ImageOps.exif_transpose(im).convert("RGB")
        im.thumbnail((1600, 1600))
        dest = out / f"{fp.stem}_small.jpg"
        im.save(dest, quality=85)
        return dest, (w, h)


def prep(folder):
    folder = Path(folder)
    out = folder / "_read"
    out.mkdir(exist_ok=True)
    lines = ["# 참고 자료 목록 (materials.py prep)", ""]
    for fp in sorted(p for p in folder.iterdir() if p.is_file() and not p.name.startswith("_")):
        ext = fp.suffix.lower()
        try:
            if ext in VIDEO:
                dur, sheets, step = sheet(fp, out)
                lines.append(f"- `{fp.name}` 영상 {clock(dur)} → 장면 모음 " + ", ".join(f"`_read/{s.name}`" for s in sheets)
                             + f" (왼쪽 위부터 약 {step:.0f}초 간격). 말 내용·자세한 장면은 `python tools/gemini.py watch --file \"{fp.as_posix()}\" --out \"{(out / (fp.stem + '_watch.md')).as_posix()}\"`")
            elif ext in IMAGE:
                dest, (w, h) = small(fp, out)
                lines.append(f"- `{fp.name}` 사진 {w}×{h}" + (f" → 읽을 때는 `_read/{dest.name}`" if dest else ""))
            elif ext in AUDIO:
                lines.append(f"- `{fp.name}` 소리 {clock(probe_duration(fp))} (분위기 참고. 영상에 넣으려면 저작권을 확인)")
            elif ext in (".docx", ".pptx", ".xlsx", ".hwpx"):
                text = office_text(fp)
                txt = out / f"{fp.stem}.txt"
                txt.write_text(text, encoding="utf-8")
                pdf = to_pdf(fp, out) if ext in (".pptx", ".docx") else None
                lines.append(f"- `{fp.name}` 문서 → 글자 `_read/{txt.name}` ({len(text):,}자)" + (f", 모양 `_read/{pdf.name}`" if pdf else ""))
            elif ext == ".hwp":
                lines.append(f"- `{fp.name}` 한글(hwp) — 직접 읽을 수 없다. 내용이 필요하면 notes 에 '한글 파일은 hwpx 나 PDF 로 다시 올려 달라' 고 적는다")
            else:  # pdf · txt · md · csv · json · srt 는 Read 로 바로 읽는다
                lines.append(f"- `{fp.name}` 문서 — Read 로 바로 읽는다")
        except Exception as e:
            lines.append(f"- `{fp.name}` 읽기 실패: {str(e)[:160]}")
    (folder / "_index.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def cut(a):
    src = Path(a.src)
    if not src.is_file():
        sys.exit(f"영상이 없습니다: {src}")
    name = re.sub(r"[^\w-]+", "_", a.name or f"{src.stem}_{a.start:g}")[:40]
    d = media(a.slug) / "user"
    d.mkdir(exist_ok=True)
    dest = d / f"{name}.mp4"
    args = ["-ss", f"{a.start:.2f}", "-i", src] + (["-t", f"{a.end - a.start:.2f}"] if a.end else [])
    ffmpeg([*args, "-an", "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", dest])
    print(f"user/{dest.name}")
    print(f'→ 장면에 "footage": {{"clips": [{{"file": "user/{dest.name}", "by": "사용자 제공"}}]}} ({probe_duration(dest):.1f}초)')


def image(a):
    src = Path(a.src)
    if not src.is_file():
        sys.exit(f"사진이 없습니다: {src}")
    from PIL import Image, ImageOps
    d = VIDEOS / a.slug / "images"
    d.mkdir(parents=True, exist_ok=True)
    name = re.sub(r"[^\w-]+", "_", a.name or src.stem)[:40]
    dest = d / f"{name}.jpg"
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        im.thumbnail((2400, 2400))
        im.save(dest, quality=90)
    print(f"images/{dest.name}")
    print(f'→ 장면에 "footage": {{"image": "images/{dest.name}"}}')


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prep")
    p.add_argument("folder")
    c = sub.add_parser("cut")
    c.add_argument("slug")
    c.add_argument("src")
    c.add_argument("--start", type=float, default=0)
    c.add_argument("--end", type=float)
    c.add_argument("--name")
    i = sub.add_parser("image")
    i.add_argument("slug")
    i.add_argument("src")
    i.add_argument("--name")
    a = ap.parse_args()
    if a.cmd != "prep" and not SLUG_RE.match(a.slug):
        sys.exit(f"slug 형식이 아닙니다: {a.slug}")
    {"prep": lambda: prep(a.folder), "cut": lambda: cut(a), "image": lambda: image(a)}[a.cmd]()
