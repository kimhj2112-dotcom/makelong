"""AI 강사 후보 만들기 — 20대 여성 가상 인물 한 명을 이미지 AI 에게 그려 받는다.

  python tools/cast.py gen --source meta|chatgpt|adot|gemini --persona idol|anchor|athlete|racing|medical --out <폴더/후보id>
      → <out>.png (원본, 초록 배경) · <out>_cut.png (배경을 뺀 것, 되면) · 마지막 줄에 결과 JSON
  python tools/cast.py animate --source meta|gemini --image <후보.png> --out <폴더/후보id_anim> [--chat <메타 대화 주소>] [--seconds 5]
      → <out>.mp4 (AI 가 만든 영상) · <out>.webm (배경을 뺀 왕복 반복 영상, 되면)
      gemini = Omni 1.2 Flash (720p 초당 약 0.07달러 · 5초 약 0.35달러) · meta = ego 로 메타AI 'Animate' 요청 (계정에 영상 생성이 열려 있어야 함)

meta · chatgpt · adot 는 ego 브라우저(로그인된 계정)로, gemini 는 API(장당 약 0.04달러)로 만든다.
모두 실존 인물이 아닌 가상 인물로 요청한다. 종료 코드 2 = 실패 (로그인 필요·한도 초과·거절 등, JSON 의 error 에 이유).
"""
import argparse
import json
import random
import sys
import time
from pathlib import Path

from PIL import Image

from common import ego

PERSONAS = {  # 직업을 대표하는 20대 여성 — 옷차림과 분위기 (모두 단정하게)
    "idol": ("걸그룹 미녀", ["a K-pop girl group member in a stylish pastel stage jacket", "a K-pop idol singer in a chic cropped tweed jacket and earrings",
                         "a K-pop girl group member in a trendy white blouse with a ribbon"]),
    "anchor": ("아나운서 미녀", ["a TV news announcer in a neat navy blazer", "a TV news anchor in an elegant ivory suit jacket",
                            "a broadcast announcer in a soft pink tailored blazer"]),
    "athlete": ("미녀 스포츠 선수", ["a professional volleyball player in a team track jacket", "a professional golfer in a polo shirt and visor",
                               "a figure skater in a team warm-up jacket", "a tennis player in a white sports top and headband"]),
    "racing": ("레이싱 모델", ["a motorsport racing team promotional model in a racing team jacket zipped up to the neck, with plain patches",
                           "a racing circuit grid model in a sleek red-and-white team jacket zipped up, with a team cap"]),
    "medical": ("의료인", ["a young doctor in a white coat with a stethoscope", "a nurse in a clean light-blue medical uniform",
                         "a pharmacist in a white gown with a name badge (blank)"]),
}
HAIR = ["long straight black hair", "long wavy dark brown hair", "shoulder-length bob", "high ponytail", "half-up long hair", "short chic bob",
        "long hair with see-through bangs", "low ponytail with soft side bangs"]
LOOK = ["bright confident smile", "warm gentle smile", "friendly smile with dimples", "calm intelligent expression with a slight smile"]


def prompt(persona, seed=None):
    rnd = random.Random(seed)
    who = rnd.choice(PERSONAS[persona][1])
    return (f"Photorealistic waist-up portrait of a fictional Korean woman in her mid 20s, very beautiful, {who}, {rnd.choice(HAIR)}, "
            f"{rnd.choice(LOOK)}, facing the camera, both shoulders visible, head fully inside the frame with space above. "
            "Modest, professional outfit fully closed up to the collarbone, suitable for an educational lecture video. "
            "Background: perfectly flat solid pure green (#00FF00) chroma-key background, no shadows, no props. "
            "Soft even studio lighting, high detail, natural skin. Vertical 3:4. No text, no logo, no watermark. "
            "This is an original fictional person — do not resemble any real person, celebrity or idol.")


# ── ego 브라우저 사이트별 ──
COMMON = r"""
const OUT = __OUT__, PROMPT = __PROMPT__, ARG = __ARG__;
let task = null, page = null;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let lastErr = "";
async function ev(fn, arg) { for (let k = 0; k < 3; k++) { try { return await (arg === undefined ? page.evaluate(fn) : page.evaluate(fn, arg)); } catch (e) { lastErr = String(e).slice(0, 200); await sleep(1500); } } return null; }
async function until(fn, ms) { for (let t = 0; t < ms; t += 1000) { if (await ev(fn)) return true; await sleep(1000); } return false; }
async function save(src) {
  const fs = await import("node:fs/promises");
  if (/^https?:/.test(src)) {  // 공개 CDN 이미지는 바로 받는다
    try { const r = await fetch(src); if (r.ok) { await fs.writeFile(OUT, Buffer.from(await r.arrayBuffer())); return true; } } catch (e) {}
  }
  const r = await page.fetch(src, { saveAs: OUT }).catch((e) => ({ ok: false, statusText: String(e) }));
  return !!r.ok;
}
let result = { ok: false, error: "" };
try {
__OPEN__
__BODY__
} catch (e) { result.error = String(e?.message || e).slice(0, 300); }
// 한글이 깨지지 않게 ASCII 로만 내보낸다
console.log("__RESULT__" + JSON.stringify(result).replace(/[\u007f-\uffff]/g, (c) => "\\u" + c.charCodeAt(0).toString(16).padStart(4, "0")));
__CLOSE__
"""
OPEN_NEW = 'task = await taskSpace("makelong 강사 후보 __SRC__ " + Date.now()); page = task.page("p1");'
CLOSE_NEW = 'if (task) await task.finish({ keep: [] });'
# 에이닷올은 로그인이 스페이스마다 따로라, 한 스페이스를 계속 살려 두고 다시 쓴다 (사용자가 그 창에서 한 번 로그인)
ADOT_SPACE = "makelong 에이닷올 (로그인 유지)"
OPEN_KEEP = r"""
  const NAME = __SPACE__;
  const ent = (await listTaskSpaces()).find((s) => s.name === NAME);
  if (ent && ent.ownership === "agentDelegatedToUser") throw new Error("에이닷올 창(" + NAME + ")을 사용자가 쓰는 중 — 그 창에서 로그인을 마치고 ego 에서 작업을 돌려준 뒤 체인지를 눌러 주세요");
  task = !ent ? await taskSpace(NAME) : ent.ownership === "user" ? await claimTaskSpace(ent.id) : await taskSpace(ent.id);
  page = (await task.pages())[0] ?? ((await task.tabs())[0] ? await task.adopt((await task.tabs())[0].page) : await task.newPage());
"""
CLOSE_KEEP = 'if (task && page) await task.finish({ keep: [page.label] }).catch(() => {});  // 창(과 로그인)을 남겨 둔다'
SPACES = {"adot": (OPEN_KEEP, CLOSE_KEEP)}

META = r"""
  await page.goto("https://www.meta.ai/", { timeout: 60000 });
  if (!await until(() => !!document.querySelector('div[contenteditable="true"]'), 30000)) throw new Error("메타AI 입력창을 찾지 못함 (로그인 확인) " + lastErr);
  await sleep(1500);
  await ev(() => document.querySelector('div[contenteditable="true"]').focus());
  await page.keyboard.insertText("이미지 만들어줘: " + PROMPT);
  await sleep(800);
  await page.keyboard.press("Enter");
  let src = "";
  for (let k = 0; k < 60 && !src; k++) {
    await sleep(3000);
    src = await ev(() => ([...document.querySelectorAll("img")].find((i) => i.naturalWidth >= 700 && /scontent|fbcdn/.test(i.src) && !/rsrc\.php/.test(i.src)) || {}).src || "") || "";
    if (!src && k % 10 === 9) { const u = await page.url(); if (/\/prompt\//.test(u)) await page.goto(u, { timeout: 60000 }).catch(() => {}); }
  }
  if (!src) { const t = await ev(() => document.querySelector("main")?.innerText.slice(-300) || ""); throw new Error("메타AI 이미지가 나오지 않음: " + (t || "").replace(/\s+/g, " ")); }
  await sleep(2500);  // 같은 자리의 고화질 그림으로 바뀌기를 잠깐 기다린다
  src = (await ev(() => ([...document.querySelectorAll("img")].filter((i) => i.naturalWidth >= 700 && /scontent|fbcdn/.test(i.src)).pop() || {}).src || "")) || src;
  result = { ok: await save(src), error: "", url: await page.url() };
  if (!result.ok) result.error = "메타AI 이미지를 내려받지 못함";
"""

CHATGPT = r"""
  let ready = false;  // 첫 화면이 로그아웃 상태로 잠깐 뜰 때가 있어 세 번까지 다시 연다
  for (let k = 0; k < 3 && !ready; k++) {
    await (k ? page.reload({ timeout: 60000 }) : page.goto("https://chatgpt.com/", { timeout: 60000 })).catch(() => {});
    ready = await until(() => !!document.querySelector("[contenteditable=true]") && !/^ChatGPT:/.test(document.title), 20000);
  }
  if (!ready) {
    const s = await ev(() => fetch("/api/auth/session").then((r) => r.json()).then((j) => !!j.user).catch(() => null));
    throw new Error(s === false ? "ChatGPT 로그인 필요 — ego 브라우저에서 chatgpt.com 에 로그인한 뒤 체인지를 눌러 주세요" : "ChatGPT 화면이 열리지 않음 (잠시 뒤 체인지)");
  }
  await sleep(3000);
  await ev(() => document.querySelector("[contenteditable=true]").focus());
  await page.keyboard.insertText("이미지를 생성해 줘 (세로 3:4): " + PROMPT);
  await sleep(800);
  await page.keyboard.press("Enter");
  let r = {};
  for (let k = 0; k < 75; k++) {
    await sleep(4000);
    r = await ev(() => ({ src: ([...document.querySelectorAll("main img")].filter((i) => /^(생성된 이미지|Generated image)/.test(i.alt) && i.naturalWidth >= 700).pop() || {}).src || "",
      text: [...document.querySelectorAll('[data-message-author-role="assistant"]')].pop()?.innerText.slice(0, 300) || "",
      busy: !!document.querySelector('[data-testid="stop-button"]') })) || {};
    if (r.src && !r.busy) break;
    if (!r.busy && r.text && k > 15) break;
  }
  if (!r.src) throw new Error("ChatGPT 이미지가 나오지 않음: " + (r.text || "시간 초과").replace(/\s+/g, " "));
  await sleep(2000);
  result = { ok: await save(r.src), error: "", url: await page.url() };
  if (!result.ok) result.error = "ChatGPT 이미지를 내려받지 못함";
"""

ADOT = r"""
  await page.goto("https://all.adot.ai/modu/home", { timeout: 60000 });
  const BOX = 'textarea[aria-label^="메시지 입력창"]';
  const LOGIN = "에이닷올 로그인 필요 — ego 의 '" + __SPACE__ + "' 창에서 all.adot.ai 에 로그인한 뒤 체인지를 눌러 주세요";
  if (!await until(() => !!document.querySelector('textarea[aria-label^="메시지 입력창"]'), 30000)) throw new Error("에이닷올 입력창을 찾지 못함");
  await sleep(4000);  // 옆 메뉴(로그인 단추)가 늦게 뜬다
  if (await ev(() => [...document.querySelectorAll("button, a")].some((b) => (b.textContent || "").trim() === "로그인"))) throw new Error(LOGIN);
  // 이미 화면에 있는 그림은 빼고 새로 생긴 것만 받는다
  const FIND = () => {
    const seen = [], walk = (root) => { for (const el of root.querySelectorAll("*")) {
      if (el.shadowRoot) walk(el.shadowRoot);
      let u = "";
      if (el.tagName === "IMG" && (el.naturalWidth >= 400 || el.clientWidth >= 250)) u = el.currentSrc || el.src;
      else if (el.clientWidth >= 250 && el.clientHeight >= 250) { const m = /url\(["']?([^"')]+)/.exec(getComputedStyle(el).backgroundImage); if (m) u = m[1]; }
      if (u && !/\.svg(\?|$)/.test(u) && !/_nuxt\//.test(u)) seen.push(u);
    } };
    walk(document); return { all: seen, text: document.body.innerText.slice(-400) };
  };
  const before = new Set(((await ev(FIND)) || {}).all || []);
  await page.fill(BOX, "이미지를 생성해 줘 (세로 3:4): " + PROMPT);
  await page.click('button[aria-label="전송 버튼"]', { label: "send prompt" });
  let r = {};
  for (let k = 0; k < 60; k++) {
    await sleep(4000);
    r = (await ev(FIND)) || {};
    r.src = (r.all || []).filter((u) => !before.has(u)).pop() || "";
    if (r.src) break;
    if (/할 수 없|해 드릴 수 없|어려워요|불가|지원하지/.test(r.text || "") && k > 3) break;
  }
  if (!r.src && /로그인/.test(r.text || "")) throw new Error(LOGIN);
  if (!r.src) {
    if (/생성되어|보여 드렸|만들어 드렸/.test(r.text || "")) await page.screenshot({ path: OUT.replace(/\.png$/, "_debug.png"), fullPage: false }).catch(() => {});
    throw new Error("에이닷올 이미지가 나오지 않음: " + (r.text || "시간 초과").replace(/\s+/g, " ").slice(-160));
  }
  await sleep(2000);
  result = { ok: await save(r.src), error: "", url: await page.url() };
  if (!result.ok) result.error = "에이닷올 이미지를 내려받지 못함";
"""
# 메타AI 이미지 움직이기 — 그 후보를 만든 대화(ARG.chat)에서, 없으면 그림을 올려서 요청한다
META_ANIM = r"""
  await page.goto(ARG.chat || "https://www.meta.ai/", { timeout: 60000 });
  if (!await until(() => !!document.querySelector('div[contenteditable="true"]'), 30000)) throw new Error("메타AI 입력창을 찾지 못함 (로그인 확인) " + lastErr);
  await sleep(2000);
  if (!ARG.chat) {
    await page.setInputFiles("input[type=file]", [ARG.image]);
    if (!await until(() => [...document.querySelectorAll("img")].some((i) => /^blob:|scontent|fbcdn/.test(i.src) && i.clientWidth > 30 && i.closest("form, [role=dialog], footer, div")), 20000)) throw new Error("메타AI 에 그림을 올리지 못함");
    await sleep(2000);
  }
  const before = (await ev(() => [...document.querySelectorAll("video")].map((v) => v.currentSrc || v.src))) || [];
  await ev(() => document.querySelector('div[contenteditable="true"]').focus());
  await page.keyboard.insertText((ARG.chat ? "방금 만든 이 이미지를" : "올린 이 이미지를") + " 움직이게 해줘(Animate, 짧은 동영상). " + PROMPT);
  await sleep(800);
  await page.keyboard.press("Enter");
  let r = {}, last = "", same = 0;
  const NO = /이용하실 수 없|이용할 수 없|지원하지 않|만들 수 없|만들어 ?드릴 수는|만들어 ?드릴 수 없|생성할 수 없|어려워요/;
  for (let k = 0; k < 60; k++) {
    await sleep(4000);
    r = await ev(() => ({ vids: [...document.querySelectorAll("video")].map((v) => v.currentSrc || v.src).filter(Boolean), text: (document.querySelector("main")?.innerText || "").slice(-400) })) || {};
    r.src = (r.vids || []).filter((u) => !before.includes(u)).pop() || "";
    if (r.src) break;
    if (NO.test(r.text || "") && k > 1) break;
    same = r.text === last ? same + 1 : 0; last = r.text;
    if (same >= 6 && k > 10) break;  // 답이 끝났는데 영상이 없다
  }
  if (!r.src && NO.test(r.text || "")) throw new Error("메타AI 영상 생성 이용 불가 — 메타AI가 '영상 생성은 현재 이용하실 수 없어요'라고 답함 (계정·지역 제한). 제미나이로 움직여 주세요");
  if (!r.src) throw new Error("메타AI 영상이 나오지 않음: " + (r.text || "시간 초과").replace(/\s+/g, " ").slice(-160));
  await sleep(3000);
  result = { ok: await save(r.src), error: "", url: await page.url() };
  if (!result.ok) result.error = "메타AI 영상을 내려받지 못함";
"""
SITES = {"meta": META, "chatgpt": CHATGPT, "adot": ADOT, "meta_anim": META_ANIM}


def via_ego(source, text, out, arg=None):
    opener, closer = SPACES.get(source, (OPEN_NEW, CLOSE_NEW))
    script = (COMMON.replace("__OPEN__", opener).replace("__CLOSE__", closer).replace("__BODY__", SITES[source])
              .replace("__SRC__", source).replace("__SPACE__", json.dumps(ADOT_SPACE, ensure_ascii=False))
              .replace("__OUT__", json.dumps(str(out).replace("\\", "/"))).replace("__PROMPT__", json.dumps(text, ensure_ascii=False))
              .replace("__ARG__", json.dumps(arg, ensure_ascii=False)))
    log = ego(script, timeout=420)
    line = next((x for x in log.splitlines() if x.startswith("__RESULT__")), None)
    if not line:
        raise RuntimeError("ego 결과 없음: " + log[-300:])
    r = json.loads(line[10:])
    if not r.get("ok"):
        raise RuntimeError(r.get("error") or "실패")
    return r.get("url", "")


def via_gemini(text, out):
    from presenter import image_api
    im, model = image_api([{"text": text}])
    im.save(out)
    return model


# ── 움직이는 강사 (짧은 영상) ──
ANIM_PROMPT = ("Animate this exact person — keep her face, identity, hair, outfit and framing identical. She is a friendly lecturer in front of the camera: "
               "subtle natural idle motion only — gentle breathing, soft blinking, a warm smile and a slight head tilt, small shoulder movement. "
               "Camera completely static (locked-off tripod), no zoom, no pan, no cuts. Keep the background a perfectly flat solid pure green (#00FF00) "
               "chroma-key screen for the whole clip, no shadows on it. No text, no logo, no speech.")
INTERACTIONS = "https://generativelanguage.googleapis.com/v1beta/interactions"
OMNI = "gemini-omni-1.2-flash"


def animate_gemini(image, out, seconds):
    """제미나이 Omni (Interactions API) — 사진 → 세로 영상. 720p 초당 약 0.07달러."""
    import base64
    import io
    import urllib.error
    import urllib.request
    import gemini_gate as gate
    # 유료(초당 약 0.07달러) → 대시보드 승인을 받은 결제 키로만. 없으면 NeedApproval 로 멈춘다
    key = gate.paid_key("makelong", f"강사 움직이는 영상 {seconds}초", f"약 {0.07 * float(seconds):.2f}달러", detail=str(image))
    im = Image.open(image).convert("RGB")
    im.thumbnail((1024, 1024))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=92)
    body = {"model": OMNI, "input": [{"type": "image", "data": base64.b64encode(buf.getvalue()).decode(), "mime_type": "image/jpeg"},
                                     {"type": "text", "text": ANIM_PROMPT}],
            "response_format": {"type": "video", "aspect_ratio": "9:16", "resolution": "720p", "duration": f"{seconds}s"}}
    hdr = {"x-goog-api-key": key, "Content-Type": "application/json"}
    d = None
    for k in range(2):  # 거절(400)이면 image_to_video 작업을 밝혀 한 번 더 — 400 은 과금되지 않는다
        try:
            with urllib.request.urlopen(urllib.request.Request(INTERACTIONS, data=json.dumps(body).encode(), headers=hdr), timeout=900) as r:
                d = json.load(r)
            break
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")[:300]
            if e.code == 400 and not k:
                body["generation_config"] = {"video_config": {"task": "image_to_video"}}
                continue
            raise RuntimeError(f"제미나이 영상 {e.code}: {msg}")
    vid = None
    for st in d.get("steps") or []:
        for c in st.get("content") or [] if st.get("type") == "model_output" else []:
            if c.get("type") == "video":
                vid = c
    if not vid:
        raise RuntimeError("제미나이가 영상을 돌려주지 않음: " + json.dumps(d, ensure_ascii=False)[:300])
    if vid.get("data"):
        Path(out).write_bytes(base64.b64decode(vid["data"]))
    else:
        uri = vid.get("uri") or ""
        name = uri.split("/files/")[-1].split(":")[0].split("?")[0]
        if not name:
            raise RuntimeError("제미나이 영상 주소가 없음")
        info = "https://generativelanguage.googleapis.com/v1beta/files/" + name
        for _ in range(120):  # 파일이 준비될 때까지
            with urllib.request.urlopen(urllib.request.Request(info, headers=hdr), timeout=60) as r:
                stt = (json.load(r).get("state") or "ACTIVE")
            if stt == "ACTIVE":
                break
            if stt == "FAILED":
                raise RuntimeError("제미나이 영상 생성 실패")
            time.sleep(5)
        with urllib.request.urlopen(urllib.request.Request(info + ":download?alt=media", headers=hdr), timeout=300) as r:
            Path(out).write_bytes(r.read())
    return OMNI


def key_clip(src, out, fps=24):
    """초록 배경 영상 → 배경이 투명한 왕복(앞으로·뒤로) 반복 영상 (.webm VP9, 알파 포함 · 수백 KB). 사진과 같은 방식으로 프레임마다 떼어 낸다."""
    import tempfile
    from common import ffmpeg
    from presenter import Fail, green_bg, key_alpha
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        ffmpeg(["-i", str(src), "-vf", f"fps={fps},scale=-2:960", str(t / "f%04d.png")])
        frames = sorted(t.glob("f*.png"))
        if len(frames) < 12:
            raise RuntimeError("영상이 너무 짧음")
        first = Image.open(frames[0]).convert("RGB")
        if not green_bg(first):
            raise Fail("초록 배경 영상이 아니라서 배경을 뗄 수 없음")
        keyed = [key_alpha(Image.open(f)) for f in frames]
        box = None  # 모든 프레임에 같은 틀을 써야 흔들리지 않는다
        for im in keyed:
            b = im.getchannel("A").point(lambda v: 255 if v > 24 else 0).getbbox()
            if b:
                box = b if not box else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
        if not box:
            raise Fail("사람을 찾지 못함")
        seq = keyed + keyed[-2:0:-1]  # 왕복이라 이음매가 튀지 않는다
        for k, im in enumerate(seq):
            im.crop(box).save(t / f"k{k:04d}.png")
        ffmpeg(["-framerate", str(fps), "-i", str(t / "k%04d.png"), "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "30",
                "-row-mt", "1", "-an", str(out)])
    return len(seq) / fps


def animate(a):
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    raw = out.with_suffix(".mp4")
    res = {"source": a.source, "seconds": a.seconds}
    try:
        if a.source == "gemini":
            res["model"] = animate_gemini(a.image, raw, a.seconds)
        else:
            res["chat"] = via_ego("meta_anim", "가만히 서 있는 강사처럼 살짝 숨 쉬고 눈을 깜빡이며 미소 짓는 자연스러운 움직임, 카메라 고정, 배경은 초록색 그대로.",
                                  raw, {"chat": a.chat or "", "image": str(Path(a.image).resolve()).replace("\\", "/")})
        try:
            res["loop"] = round(key_clip(raw, out.with_suffix(".webm")), 2)
            res["cut"] = True
        except Exception as e:  # 초록 배경이 아니면 원본 영상만 (사이트 미리보기용)
            res["cut"] = False
            res["note"] = str(e)[:200]
        res["ok"] = True
    except Exception as e:
        res.update(ok=False, error=str(e)[:300])
    print(json.dumps(res, ensure_ascii=False))
    sys.exit(0 if res["ok"] else 2)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gen")
    g.add_argument("--source", choices=["meta", "chatgpt", "adot", "gemini"], required=True)
    g.add_argument("--persona", choices=list(PERSONAS), required=True)
    g.add_argument("--out", required=True, help="확장자 없이 (…/c3)")
    g.add_argument("--seed")
    m = sub.add_parser("animate", help="후보 그림을 짧게 움직이는 영상으로 → <out>.mp4 (원본) · <out>.webm (배경 뺀 왕복 반복)")
    m.add_argument("--source", choices=["meta", "gemini"], required=True)
    m.add_argument("--image", required=True)
    m.add_argument("--out", required=True, help="확장자 없이 (…/c3_anim)")
    m.add_argument("--chat", default="", help="메타AI: 그 후보를 만든 대화 주소")
    m.add_argument("--seconds", type=int, default=5, choices=range(3, 11))
    a = ap.parse_args()
    if a.cmd == "animate":
        return animate(a)
    base = Path(a.out)
    base.parent.mkdir(parents=True, exist_ok=True)
    raw = base.with_suffix(".png")
    text = prompt(a.persona, a.seed or time.time())
    res = {"source": a.source, "persona": a.persona, "prompt": text}
    try:
        if a.source == "gemini":
            res["model"] = via_gemini(text, raw)
        else:
            res["chat"] = via_ego(a.source, text, raw)
        with Image.open(raw) as im:  # webp 등도 png 로 맞춘다
            im = im.convert("RGB")
            im.save(raw)
            res["size"] = im.size
        from presenter import Fail, green_bg, key_green
        if green_bg(im):
            try:
                key_green(im).save(base.parent / f"{base.name}_cut.png")
                res["cut"] = True
            except Fail:
                pass
        res["ok"] = True
    except Exception as e:
        res.update(ok=False, error=str(e)[:300])
    print(json.dumps(res, ensure_ascii=False))
    sys.exit(0 if res["ok"] else 2)


if __name__ == "__main__":
    main()
