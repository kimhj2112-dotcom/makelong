"""작업 상태 기록 + 준비/완료 때 윈도우 알림. 작업마다 파일 하나라 서버와 에이전트가 동시에 써도 안 섞인다.

  python tools/job.py <job_id> --status scripting [--topic X] [--slug Y] [--note "한 줄"]
"""
import argparse
import os
import subprocess
from datetime import datetime

from common import JOBS, SLUG_RE, VIDEOS, read_json, write_json

STEPS = ["queued", "topic", "analyzing", "scripting", "reviewing", "polishing", "graphics", "footage", "ready"]
RENDER_STEPS = ["voice", "rendering", "done"]
BOARD_STEPS = ["visuals"]  # 장면 보드 · 구글 Flow 영상 제작 (board.html)
ACTIVE = {*STEPS[:-1], "voice", "rendering", *BOARD_STEPS}

TOAST = r"""
[void][Windows.UI.Notifications.ToastNotificationManager,Windows.UI.Notifications,ContentType=WindowsRuntime]
$x=[Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent(1)
$t=$x.GetElementsByTagName('text')
[void]$t.Item(0).AppendChild($x.CreateTextNode($env:ML_TITLE))
[void]$t.Item(1).AppendChild($x.CreateTextNode($env:ML_BODY))
$id='{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($id).Show([Windows.UI.Notifications.ToastNotification]::new($x))
"""


def notify(title, body):
    if os.name != "nt":
        return
    try:
        subprocess.run(["powershell.exe", "-NoProfile", "-Command", TOAST], timeout=20, capture_output=True,
                       env={**os.environ, "ML_TITLE": title, "ML_BODY": body})
    except Exception:
        pass  # 알림이 안 떠도 작업은 계속


def update(job_id, note=None, **kw):
    path = JOBS / f"{job_id}.json"
    job = read_json(path) or {"id": job_id, "created": datetime.now().isoformat(timespec="seconds")}
    before = job.get("status")
    job.update({k: v for k, v in kw.items() if v is not None})
    if note:
        job.setdefault("log", []).append(note)
    job["updated"] = datetime.now().isoformat(timespec="seconds")
    write_json(path, job)
    if job.get("status") != before:
        name = job.get("topic") or job.get("slug") or ""
        msg = {"ready": None if job.get("auto") else ("영상 준비가 끝났어요", f"{name} · 사이트에서 '영상 생성'을 눌러 주세요"),
               "done": None if str(job.get("kind", "")).startswith(("board", "shotlist")) and job.get("kind") != "board-flow" else ("영상이 완성됐어요", name), "failed": ("작업이 멈췄어요", f"{name} · {note or ''}")}.get(job.get("status"))
        if msg:
            notify(*msg)
    return job


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("job_id")
    ap.add_argument("--status", choices=STEPS + RENDER_STEPS + BOARD_STEPS + ["failed", "canceled"])
    ap.add_argument("--topic")
    ap.add_argument("--slug")
    ap.add_argument("--note")
    a = ap.parse_args()
    if not (JOBS / f"{a.job_id}.json").is_file():
        ap.error(f"없는 작업입니다: {a.job_id}")
    if a.slug and not SLUG_RE.match(a.slug):
        ap.error("slug 는 2026-12-04-english-words 형식이어야 합니다")
    if a.status == "ready":  # 준비 안 된 채로 알림이 가지 않게
        slug = a.slug or (read_json(JOBS / f"{a.job_id}.json") or {}).get("slug", "")
        from check import problems
        bad = problems(slug) if slug and (VIDEOS / slug).is_dir() else ["slug 가 없습니다"]
        if bad:
            ap.error("아직 준비가 안 됐습니다:\n - " + "\n - ".join(bad))
    j = update(a.job_id, note=a.note, status=a.status, topic=a.topic, slug=a.slug)
    print(f"{a.job_id}: {j.get('status')} {j.get('topic', '')} {j.get('slug', '')}")
