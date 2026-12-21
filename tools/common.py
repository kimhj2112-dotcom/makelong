"""공용 경로·입출력 (makelong).

프로젝트 폴더는 구글 드라이브 안이라, 자주 바뀌거나 큰 파일(작업 상태 · 원본 클립 · 중간 영상)은
이 PC의 %LOCALAPPDATA%/makelong 에 둔다. 완성본과 대본만 프로젝트 videos/<slug>/ 에 남는다.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VIDEOS = ROOT / "videos"
LOCAL = Path(os.environ.get("MAKELONG_LOCAL") or Path(os.environ.get("LOCALAPPDATA", Path.home())) / "makelong")
JOBS = LOCAL / "jobs"
MUSIC = Path(os.environ.get("MAKELONG_MUSIC", "G:/내 드라이브/music" if os.name == "nt" else Path.home() / "GoogleDrive" / "music"))  # 노래를 모으는 구글 드라이브 폴더
W, H, FPS = 1920, 1080, 30
SLUG_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9-]+$")

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")


def read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    for k in range(6):  # 드라이브 동기화가 잠깐 파일을 잡고 있을 수 있다
        try:
            return os.replace(tmp, path)
        except PermissionError:
            if k == 5:
                raise
            time.sleep(0.3)


def env_key(name):
    """환경변수 → 없으면 Windows 사용자 환경변수에서 바로 읽는다 (등록 직후 서버를 다시 켜지 않아도 되게)."""
    key = os.environ.get(name, "").strip()
    if not key and os.name == "nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                key = str(winreg.QueryValueEx(k, name)[0]).strip()
        except OSError:
            pass
    return key


def load_video(slug):
    if not SLUG_RE.match(slug):
        sys.exit(f"slug 형식이 아닙니다: {slug}")
    v = read_json(VIDEOS / slug / "video.json")
    if not v:
        sys.exit(f"videos/{slug}/video.json 을 읽지 못했습니다")
    return v


def save_video(v):
    write_json(VIDEOS / v["slug"] / "video.json", v)


def media(slug):
    """이 PC에만 두는 큰 파일 폴더."""
    d = LOCAL / "media" / slug
    d.mkdir(parents=True, exist_ok=True)
    return d


def ffmpeg_exe():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def ffmpeg(args, cwd=None, **kw):
    r = subprocess.run([ffmpeg_exe(), "-hide_banner", "-v", "error", "-y", *map(str, args)], cwd=cwd,
                       capture_output=True, **kw)
    if r.returncode:
        raise RuntimeError("ffmpeg: " + r.stderr.decode("utf-8", "replace")[-900:])
    return r.stdout


def probe_duration(path):
    r = subprocess.run([ffmpeg_exe(), "-hide_banner", "-i", str(path)], capture_output=True)
    m = re.search(rb"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    return int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) if m else 0.0


def ego(script, timeout=300):
    """ego 브라우저 스크립트 실행 (사용자의 로그인된 브라우저)."""
    exe = shutil.which("ego-browser")
    if not exe:
        raise RuntimeError("ego-browser 를 찾지 못했습니다")
    r = subprocess.run([exe, "nodejs"], input=script, capture_output=True, encoding="utf-8",
                       errors="replace", timeout=timeout)
    if r.returncode:
        raise RuntimeError("ego: " + (r.stderr or r.stdout)[-900:])
    return r.stdout + r.stderr  # ego 는 console.log 를 stderr 로 낸다
