"""영상에 맞는 노래를 제미나이(구글 공식 API)로 만들어 구글 드라이브 music 폴더에 mp3 로 저장.

  python tools/song.py <slug>          video.json 의 song{title, style, lyrics} 로 생성 → 저장. 이미 저장한 곡이 있으면 아무것도 하지 않음
  python tools/song.py <slug> --new    마음에 안 들 때 새로 만들기 (요금이 다시 든다)

makemusic 의 make_song.py 를 불러 같은 API 키를 쓴다. 저장만 실패했으면 다시 실행할 때 저장부터 이어서 한다.
종료 코드 2 = 키 · 결제 · 한도 등으로 막힘. Suno 로 만들려면 tools/suno.py (다운로드는 유료).
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

from common import MUSIC, load_video, media, probe_duration, save_video

MAKE_SONG = Path.home() / "makemusic" / "make_song.py"


def main():
    video = load_video(sys.argv[1])
    song = video.get("song") or {}
    if not all(song.get(k) for k in ("title", "style", "lyrics")):
        sys.exit("video.json 에 song{title, style, lyrics} 가 필요합니다")
    if song.get("files") and "--new" not in sys.argv:
        return print("이미 만든 노래가 있습니다:", ", ".join(song["files"]))
    try:
        MUSIC.mkdir(exist_ok=True)
    except OSError as e:
        print("드라이브 music 폴더를 열 수 없습니다:", e, file=sys.stderr)
        sys.exit(2)
    made = media(video["slug"]) / "song.mp3"  # 드라이브 저장이 막혀도 만든 곡을 잃지 않게 먼저 이 PC에 둔다
    prompt = (f"Title: {song['title']}\nMusical direction: {song['style']}\n"
              "Length: about 3 minutes, a complete song with a clear ending.\n"
              f"Sing in the language of the lyrics. Sing exactly these lyrics.\n\nLyrics:\n{song['lyrics']}")
    if subprocess.run([sys.executable, str(MAKE_SONG), str(made), prompt]).returncode:
        sys.exit(2)
    name = f"{video['date']} {re.sub(r'[^\w가-힣 -]', '', song['title']).strip()}"
    out, n = MUSIC / f"{name}.mp3", 1
    while out.exists():  # 먼저 만든 곡을 덮어쓰지 않는다
        n += 1
        out = MUSIC / f"{name} {n}.mp3"
    shutil.move(made, out)
    video = load_video(video["slug"])
    video["song"] = {**song, "files": [*song.get("files", []), out.name]}
    save_video(video)
    print(f"저장: {out} ({probe_duration(out):.0f}초)")


if __name__ == "__main__":
    main()
