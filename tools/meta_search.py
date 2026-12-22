"""메타AI에게 인스타그램·페이스북·쓰레드 게시물 찾기 (사용자의 로그인된 브라우저).

  python tools/meta_search.py --topic "주제" [--out a.md]

리눅스(기본 claude-chrome): `claude -p --chrome`이 평소 쓰는 구글 크롬(Claude 확장 설치 ·
  meta.ai 로그인)에 새 탭을 열어 meta.ai에 묻고 탭을 닫는다. 크롬이 켜져 있어야 한다.
윈도우(기본 ego): ego 브라우저 작업 공간에서 meta.ai에 묻는다.
META_AI_BACKEND=claude-chrome|ego 로 바꿀 수 있다. 모델은 META_AI_CLAUDE_MODEL (기본 sonnet).

출력은 에이전트가 자료로 읽을 마크다운 (게시물마다 플랫폼 · 작성자 · 링크 · 요약).
종료 코드 2 = 실패 (로그인·첫 사용 화면 등) → 이유를 stderr 에 쓴다.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

from common import ego

META_URL = "https://www.meta.ai/"
PLATFORMS = {"instagram": "인스타그램", "facebook": "페이스북", "threads": "쓰레드"}


def backend():
    """'ego'(윈도우 기본) 또는 'claude-chrome'(리눅스 기본)."""
    default = "ego" if os.name == "nt" else "claude-chrome"
    return (os.environ.get("META_AI_BACKEND") or default).strip().lower()


def question(topic):
    return (
        f"{date.today():%Y-%m-%d} 기준으로 웹 검색해서, 인스타그램(instagram.com) · 페이스북(facebook.com) · 쓰레드(threads.net)에서 "
        f"'{topic}'에 대해 사람들이 올린 게시물을 최대 10개 찾아줘. 게시물마다 플랫폼, 작성자, 게시물 URL, "
        "글에 적힌 사실·주장·반응 요약을 적어줘. 실제로 찾은 게시물만 쓰고 지어내지 마. 찾지 못했으면 빈 배열을 줘. "
        '다른 말 없이 JSON 배열로만 답해: [{"platform": "instagram" 또는 "facebook" 또는 "threads", '
        '"author": "", "url": "", "summary": ""}]'
    )


def parse(text):
    """답 속 JSON 배열. 빈 배열([])도 유효한 답(찾은 게시물 없음). 없으면 None."""
    for m in re.finditer(r"\[\s*(?:\{.*?\}\s*)?\]", text, re.S):
        try:
            data = json.loads(m.group(0))
        except json.JSONDecodeError:
            continue
        if isinstance(data, list) and all(isinstance(d, dict) for d in data):
            return data
    return None


# ── 리눅스: Claude in Chrome ──
CLAUDE_TASK = """Claude in Chrome 도구로만 작업해. 다른 도구는 쓰지 마.
1) 새 탭을 만들어 {url} 을 연다. 사용자의 다른 탭은 건드리지 않는다.
2) Meta AI 채팅 입력창에 아래 [질문]을 한 글자도 바꾸지 말고 그대로 넣고 전송한다.
3) Meta AI가 웹 검색을 마치고 답을 끝낼 때까지 기다린다(1~2분 걸릴 수 있다). 답이 더 이상 바뀌지 않으면 끝난 것이다.
4) 그 답에 있는 JSON 배열을 그대로 옮긴다. 네가 지어내거나 고치거나 보태지 마. 배열이 비어 있으면 [] 그대로.
5) 만든 탭을 닫는다.
최종 답은 다른 말 없이 JSON 배열만 쓴다.
로그인 창·생년월일 입력·약관 동의 같은 첫 사용 화면이 떠서 질문할 수 없으면 "GATE: <무엇이 떴는지>" 한 줄로만 답한다.

[질문]
{prompt}"""


def via_claude_chrome(topic, timeout=420):
    claude = shutil.which("claude")
    if not claude:
        raise RuntimeError("claude 명령을 찾지 못했습니다 (Claude Code CLI 설치·로그인 필요)")
    env = dict(os.environ)
    # API 키가 넘어가면 claude CLI가 구독 로그인 대신 API 요금으로 돈다. 중첩 실행 표시도 지운다.
    for k in ("ANTHROPIC_API_KEY", "CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT"):
        env.pop(k, None)
    cmd = [claude, "-p", "--chrome", "--model", os.environ.get("META_AI_CLAUDE_MODEL", "sonnet"),
           "--allowedTools", "mcp__claude-in-chrome__*", "--output-format", "json", "--no-session-persistence",
           CLAUDE_TASK.format(url=META_URL, prompt=question(topic))]
    try:
        r = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace", timeout=timeout,
                           cwd=tempfile.gettempdir(), env=env, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        raise RuntimeError("Claude in Chrome이 시간 안에 메타AI 답을 가져오지 못했습니다")
    try:
        data = json.loads(r.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"claude 실행 실패: {(r.stderr or r.stdout).strip()[:200]}")
    answer = (data.get("result") or "").strip()
    if data.get("is_error"):
        raise RuntimeError(f"Claude in Chrome 오류: {answer[:200]}")
    if answer.startswith("GATE"):
        raise RuntimeError(f"크롬의 meta.ai에서 로그인·첫 사용 설정이 필요합니다 ({answer[5:].strip()[:120]})")
    return answer


# ── 윈도우: ego 브라우저 ──
EGO_SCRIPT = r"""
const PROMPT = __PROMPT__;
const task = await taskSpace("makelong 메타AI 검색 " + Date.now());
const page = task.page("p1");
const BOX = 'div[contenteditable="true"]';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const read = () => page.evaluate(() => document.querySelector("main")?.innerText || document.body.innerText || "").catch(() => "");
let text = "", err = "";
try {
  await page.goto("__URL__", { timeout: 60000 });
  await page.waitForSelector(BOX, { state: "visible", timeout: 30000 });
  await sleep(1500);
  await page.evaluate((s) => document.querySelector(s).focus(), BOX);
  await page.keyboard.insertText(PROMPT);
  await sleep(800);
  await page.keyboard.press("Enter");
  let same = 0;
  for (let i = 0; i < 90 && same < 4; i++) {  // 답이 8초 동안 그대로면 끝
    await sleep(2000);
    const t = await read();
    same = t && t === text ? same + 1 : 0;
    text = t;
  }
} catch (e) { err = String(e?.message || e).slice(0, 300); }
// 한글이 깨지지 않게 ASCII 로만 내보낸다
const asc = (o) => JSON.stringify(o).replace(/[\u007f-\uffff]/g, (c) => "\\u" + c.charCodeAt(0).toString(16).padStart(4, "0"));
console.log("__OUT__" + asc({ text, err }));
if (text) await task.finish({ keep: [] }); else await task.handOff();
"""


def via_ego(topic):
    prompt = question(topic)
    script = EGO_SCRIPT.replace("__PROMPT__", json.dumps(prompt, ensure_ascii=False)).replace("__URL__", META_URL)
    log = ego(script, timeout=330)
    line = next((x for x in log.splitlines() if x.startswith("__OUT__")), None)
    if not line:
        raise RuntimeError("ego 결과 없음: " + log[-300:])
    r = json.loads(line[7:])
    text = r.get("text") or ""
    if not text:
        raise RuntimeError("메타AI 답을 받지 못했습니다 (ego 에서 meta.ai 로그인 확인) " + (r.get("err") or ""))
    tail = prompt.splitlines()[-1]
    return text[text.rfind(tail) + len(tail):] if tail in text else text  # 화면에 보이는 질문(예시 JSON 포함) 뒤만


def to_markdown(topic, posts):
    head = f"# 메타AI가 찾은 SNS 게시물 — {topic} ({date.today():%Y-%m-%d})\n\n인스타그램 · 페이스북 · 쓰레드. 링크는 직접 확인하지 않았다.\n"
    if not posts:
        return head + "\n찾은 게시물 없음.\n"
    lines = []
    for p in posts:
        plat = PLATFORMS.get(str(p.get("platform") or "").lower(), p.get("platform") or "?")
        who = f" · {p['author']}" if p.get("author") else ""
        url = f" ({p['url']})" if p.get("url") else ""
        lines.append(f"- [{plat}{who}]{url} {str(p.get('summary') or '').strip()}")
    return head + "\n" + "\n".join(lines) + "\n"


def search(topic):
    """주제 → 마크다운. 실패하면 RuntimeError."""
    answer = via_claude_chrome(topic) if backend() == "claude-chrome" else via_ego(topic)
    posts = parse(answer)
    if posts is None:
        raise RuntimeError(f"메타AI 답에서 게시물 목록을 찾지 못했습니다: {answer.strip()[:150]}")
    return to_markdown(topic, posts)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    try:
        md = search(a.topic)
    except Exception as e:
        print(str(e), file=sys.stderr)
        sys.exit(2)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(md, encoding="utf-8")
    print(md)
