// 장면 보드 (makelong) — 줄거리 → 샷리스트 → ✍️ 대본 → 장면표 → 화면 고치기 → 덩어리 모션 → 🎬 구글 Flow 영상 제작
let B = null;          // 지금 보드 (board.json)
let OPT = null;        // /api/board/options
let dirty = false;     // ② 에서 고친 뒤 저장 안 함
let scriptJob = "";    // ✍️ 대본 쓰기 작업
const STEP_TAB = { table: 1, edit: 2, motion: 3, flow: 4, done: 4 };
const qs = new URLSearchParams(location.search);
Object.assign(LABEL, { visuals: "구글 Flow 작업 중", scripting: "Claude 가 쓰는 중" });
const UP = { "X-Makelong-Upload": "1" };
const FL = () => B.flow || { mode: "film", res: "720p", pins: [], prompt: "", photos: {}, chat: [] };

function tab(n) {
  n = String(n);
  document.querySelectorAll("#tabs [role=tab]").forEach((b) => b.setAttribute("aria-selected", b.dataset.tab === n));
  document.querySelectorAll(".tab").forEach((p) => (p.hidden = p.dataset.panel !== n));
  syncUrl(n);
  if (n === "2") renderEdit();
  if (n === "1") renderShotLink();
}

function syncUrl(n) {
  n = n ?? document.querySelector("#tabs [aria-selected=true]")?.dataset.tab ?? "0";
  const p = new URLSearchParams();
  if (B) p.set("slug", B.slug);
  if (S) p.set("shots", S.slug);
  p.set("tab", n);
  history.replaceState(null, "", `?${p}`);
}

function fileUrl(f, at) { return f ? `${f}?v=${encodeURIComponent(at || "")}` : ""; }
const isVid = (f) => /\.(mp4|mov|webm)$/i.test(f || "");

function tableHTML(b) {
  const mv = FL().mode === "mv";
  return `<table class="stbl"><thead><tr><th>#</th><th>시간</th><th>화면</th><th>소리</th><th>카메라 구도</th>${mv ? "<th>동작(뮤비)</th>" : ""}</tr></thead><tbody>${
    b.scenes.map((s) => `<tr><td>${s.n}</td><td class="t">${s.start}–${s.end}초<br><small>${s.dur}초</small></td>
      <td>${esc(s.visual)}</td><td>${esc(s.sound)}</td><td>${esc(s.camera)}</td>${mv ? `<td>${esc(s.action || "")}</td>` : ""}</tr>`).join("")}</tbody></table>
    <p class="hint">${b.scenes.length}장면 · 전체 ${b.seconds}초 · ${esc(b.aspect)} · ${esc(OPT.modes[FL().mode])}</p>`;
}

function render() {
  if (!B) { $("#table1").innerHTML = ""; $("#act1").hidden = true; return; }
  $("#table1").innerHTML = tableHTML(B);
  $("#act1").hidden = false;
  ["#text", "#title", "#style"].forEach((id) => { const k = id.slice(1); $(id).value = k === "text" ? (B.source_text || "") : (B[k] || ""); });
  $("#aspect").value = B.aspect;
  renderEdit(); renderMotion(); renderFlow(); renderGrid(); renderFinal(); renderShotLink();
}

function renderEdit() {
  if (!B || dirty) return;
  $("#table2").innerHTML = `<table class="stbl edit"><thead><tr><th>#</th><th>시작–끝(초)</th><th>화면</th><th>소리</th><th>카메라 구도</th><th>동작(뮤비) · 핀터레스트</th></tr></thead><tbody>${
    B.scenes.map((s) => `<tr data-n="${s.n}"><td>${s.n}<div class="src" title="장면 글">${esc(s.text)}</div></td>
      <td class="t"><input type="number" step="0.5" min="0" data-k="start" value="${s.start}" aria-label="장면 ${s.n} 시작">
        <input type="number" step="0.5" min="0" data-k="end" value="${s.end}" aria-label="장면 ${s.n} 끝"></td>
      <td><textarea data-k="visual" rows="4" aria-label="장면 ${s.n} 화면">${esc(s.visual)}</textarea></td>
      <td><textarea data-k="sound" rows="3" aria-label="장면 ${s.n} 소리">${esc(s.sound)}</textarea></td>
      <td><textarea data-k="camera" rows="3" aria-label="장면 ${s.n} 카메라">${esc(s.camera)}</textarea></td>
      <td><textarea data-k="action" rows="2" placeholder="예: 팔 웨이브 → 턴 → 포인트" aria-label="장면 ${s.n} 동작">${esc(s.action || "")}</textarea>
        <input data-k="pin" value="${esc(s.pin || "")}" placeholder="pinterest.com/pin/…" aria-label="장면 ${s.n} 핀터레스트 링크"></td></tr>`).join("")}</tbody></table>`;
  $("#table2").oninput = () => (dirty = true);
}

async function save(extra = {}) {
  const scenes = [...document.querySelectorAll("#table2 tr[data-n]")].map((tr) => {
    const o = { n: +tr.dataset.n };
    tr.querySelectorAll("[data-k]").forEach((el) => (o[el.dataset.k] = el.type === "number" ? +el.value : el.value));
    return o;
  });
  B = await post("/api/board/save", { slug: B.slug, scenes, ...extra });
  dirty = false; render(); toast("저장했어요");
}

// ③ 덩어리 모션
const FLOW_STEPS = [["table", "줄거리 · 샷리스트 · 대본"], ["motion", "덩어리 모션"], ["image", "Nano Banana 3 장면 이미지"], ["video", "Veo 3.1 / Omni 영상"], ["done", "final.mp4"]];
function renderSteps() {
  const have = { table: true, motion: !!(B.animatic && B.animatic.file), image: B.scenes.some((s) => s.image && s.image.file),
    video: B.scenes.some((s) => s.video && s.video.file), done: !!B.final };
  const now = FLOW_STEPS.find(([k]) => !have[k])?.[0];
  $("#steps3").innerHTML = FLOW_STEPS.map(([k, l], i) => `<span class="${have[k] ? "done" : k === now ? "now" : ""}">${have[k] ? "✓" : i + 1} ${l}</span>`).join("")
    + (now && now !== "motion" ? `<span class="now">다음 → ④ 🎬 영상 제작</span>` : "");
}

function renderMotion() {
  renderSteps();
  const a = B.animatic;
  $("#motion").innerHTML = a && a.file ? `<video src="${fileUrl(a.file, a.at)}" controls playsinline preload="metadata"></video>
    <p class="hint">덩어리 모션 ${a.draft ? "(빠른 확인용) " : ""}· ${esc((a.at || "").slice(5, 16).replace("T", " "))} · ${a.via === "animatic.py" ? "장면 맞춤 3D 덩어리" : "덩어리 그림 이어 붙이기"} · <a href="${a.file}" download>⬇ 받기</a></p>`
    : `<p class="hint">아직 덩어리 모션이 없어요 — 🎞 버튼을 눌러 주세요.</p>`;
  const ratio = (B.aspect || "16:9").replace(":", " / ");
  $("#grid3").innerHTML = B.scenes.filter((s) => s.blockout).map((s) => `<figure class="sc" style="--ar:${ratio}"><div class="pic"><img src="${fileUrl(s.blockout, B.updated)}" alt="장면 ${s.n} 덩어리 그림"></div>
    <figcaption><b>${s.n}</b> · ${s.start}–${s.end}초 · ${esc(s.camera)}</figcaption></figure>`).join("");
}

async function runMotion(draft, e) {
  ripple(e);
  if (dirty) await save();
  try { await post("/api/board/animatic", { slug: B.slug, draft }); toast(draft ? "빠른 덩어리 모션을 만드는 중" : "덩어리 모션을 만드는 중 — 몇 분 걸려요 (아래 진행 상황)"); loadJobs(); }
  catch (err) { toast(err.message); }
}

// ④ 구글 Flow 영상 제작
const okKey = () => `makelong.flowOk.${B.slug}`;
function flowOk() { return [...document.querySelectorAll(".flowOk")].some((c) => c.checked); }

function photoSlot(kind, pick) {
  const ph = FL().photos[kind];
  const pic = ph ? `<img src="${fileUrl(ph.file, ph.at)}" alt="${esc(OPT.photo_kinds[kind])}">` : `<span class="empty">${kind === "face" ? "🙂" : kind === "body" ? "🧍" : "☕"}<small>없음</small></span>`;
  return `<figure class="ph ${ph ? "" : "none"}"><div class="pic">${pic}</div><figcaption><b>${esc(OPT.photo_kinds[kind])}</b>
    <label class="btn mini up">⬆ 넣기<input type="file" hidden accept="image/png,image/jpeg,image/webp" data-photo="${kind}"></label>
    ${pick ? `<label class="att"><input type="checkbox" data-att="${kind}" ${ph ? "" : "disabled"} ${ph && kind !== "body" ? "checked" : ""}> 붙이기</label>` : ""}</figcaption></figure>`;
}

function renderFlow() {
  const f = FL();
  document.querySelectorAll(".tab[data-panel='4'] .modes [data-mode]").forEach((b) => b.setAttribute("aria-selected", b.dataset.mode === f.mode));
  document.querySelectorAll("[data-show]").forEach((el) => (el.hidden = el.dataset.show !== f.mode));
  $("#fRes").innerHTML = OPT.resolutions.map((r) => `<option>${r}</option>`).join(""); $("#fRes").value = f.res;
  if (document.activeElement !== $("#fPrompt")) $("#fPrompt").value = f.prompt || "";
  if (document.activeElement !== $("#fPins")) $("#fPins").value = (f.pins || []).join("\n");
  $("#fModel").innerHTML = OPT.video_models.map((m) => `<option value="${m.id}">${esc(m.label)}${m.id === OPT.default_video_model ? " — 기본" : ""}</option>`).join("");
  $("#fModel").value = B.video_model || OPT.default_video_model; fNote();
  document.querySelectorAll(".flowOk").forEach((c) => (c.checked = localStorage.getItem(okKey()) === "1"));
  const ready = B.scenes.some((s) => s.blockout) || !!(B.animatic && B.animatic.file);
  ["#btnFlow", "#btnMv"].forEach((id) => { $(id).disabled = !ready; if (!ready) $(id).title = "먼저 ③ 덩어리 모션을 만들어 주세요"; });
  $("#photos").innerHTML = ["face", "body", "daily"].map((k) => photoSlot(k, false)).join("");
  $("#chatPhotos").innerHTML = ["face", "daily", "body"].map((k) => photoSlot(k, true)).join("")
    + `<label class="ok consent"><input type="checkbox" id="chatConsent"> 사진 속 인물이 본인이거나 사용 허락을 받았어요</label>`;
  if (!$("#frames").contains(document.activeElement)) {
    $("#frames").innerHTML = `<ol class="frames">${B.scenes.map((s) => `<li data-n="${s.n}"><b>프레임 ${s.n}</b> <small>${s.start}–${s.end}초 · ${esc(s.text).slice(0, 40)}</small>
      <input data-k="action" value="${esc(s.action || "")}" placeholder="동작(댄스) — 예: 왼팔 웨이브 → 반 바퀴 턴 → 오른손 포인트" aria-label="프레임 ${s.n} 동작"></li>`).join("")}</ol>
      <p class="hint">프레임(장면)마다 동작을 적으면 Flow 에서 프레임마다 저장한 뒤 <b>Animate</b> 를 눌러요. 동작을 비우면 「화면」 칸에서 뽑아요.</p>`;
  }
  renderChat();
  renderCost();
}

function renderCost() {
  const e = B.estimate; if (!e) { $("#fCost").innerHTML = ""; return; }
  const c = OPT.credits, mv = FL().mode === "mv";
  const rows = mv
    ? [["🎵 뮤직비디오 · Omni 1.2 Ingredients", `약 ${e.mv}`, `${e.seconds}초 × 초당 ${c.omni_per_sec[e.res]} (Omni Flash 1.2 단가로 추정)`]]
    : [["🍌 장면 이미지 · Nano Banana 3", "화면에서 확인", `${e.image.count}장 · 공식 단가 표에 없음`],
       ["🎬 Veo 3.1 Lite 만", e.veo, `클립당 ${c.veo_lite_clip} · 8초까지 · 하루 무료 ${c.daily_free}이면 ${e.days_free_veo}일`],
       ["🎬 Omni 1.2 Flash 만", e.omni, `${e.seconds}초 × 초당 ${c.omni_per_sec[e.res]} (${e.res})`],
       ["🎬 기본 (Veo Lite → 모자라면 Omni)", `${e.veo}~${e.omni}`, "Veo Lite 로 다 되면 낮은 쪽"]];
  $("#fCost").innerHTML = `<h4>💳 예상 구글 Flow 크레딧 <small>${e.scenes}장면 · ${e.seconds}초 · ${e.res} · 프롬프트당 결과 1개 기준</small></h4>
    <table class="stbl"><tbody>${rows.map(([a, b, d]) => `<tr><td>${a}</td><td class="t"><b>${b}</b></td><td><small>${esc(d)}</small></td></tr>`).join("")}</tbody></table>
    <p class="hint">크레딧: 모든 계정 하루 ${c.daily_free} (안 쓰면 사라짐) · 한 달 추가 Plus ${c.monthly.Plus} · Pro ${c.monthly.Pro} · Ultra ${c.monthly.Ultra}. 결과를 2개씩 받으면 2배. 단가 출처: ${esc(OPT.credit_source)} — Flow 화면의 표시가 우선이에요.</p>`;
}

function fNote() {
  const m = OPT.video_models.find((x) => x.id === $("#fModel").value);
  $("#fNote").textContent = m ? `${m.label} — ${m.note} · 클립 ${m.min}~${m.max}초 · ${OPT.browser} 로 구글 Flow 를 다뤄요` : "";
}

let flowTimer = 0;
function saveFlowSoon() {
  clearTimeout(flowTimer);
  flowTimer = setTimeout(async () => {
    try { B = await post("/api/board/save", { slug: B.slug, flow: { prompt: $("#fPrompt").value, res: $("#fRes").value, pins: $("#fPins").value.split(/\s+/).filter(Boolean) } }); }
    catch (err) { toast(err.message); }
  }, 900);
}

async function saveFrames() {
  const scenes = [...document.querySelectorAll("#frames li[data-n]")].map((li) => ({ n: +li.dataset.n, action: li.querySelector("[data-k=action]").value }));
  if (scenes.length) B = await post("/api/board/save", { slug: B.slug, scenes });
}

async function runFlow(step, e) {
  ripple(e);
  if (dirty) await save();
  if (!flowOk()) return toast("처음 한 번은 「구글 Flow 크레딧 사용을 허락합니다」에 체크해 주세요 — 이 보드에서 기억해요");
  localStorage.setItem(okKey(), "1");
  clearTimeout(flowTimer);
  B = await post("/api/board/save", { slug: B.slug, flow: { prompt: $("#fPrompt").value, res: $("#fRes").value, pins: $("#fPins").value.split(/\s+/).filter(Boolean) } }).catch((err) => { toast(err.message); return B; });
  const body = { slug: B.slug, confirm: true };
  if (step === "flow") body.model = $("#fModel").value;
  if (step === "mv") { await saveFrames(); body.consent = $("#mvConsent").checked; }
  try { await post(`/api/board/${step}`, body); toast(step === "mv" ? "🎵 뮤직비디오 작업을 시작했어요 — 아래 진행 상황" : "🎬 영상 제작을 시작했어요 — 구글 Flow · 아래 진행 상황"); loadJobs(); }
  catch (err) {
    if (err.status === 409 && window.confirm(`${err.message}\n그래도 새로 시작할까요?`)) { await post(`/api/board/${step}`, { ...body, force: true }); loadJobs(); }
    else toast(err.message);
  }
}

// 💬 Flow 뮤직 채팅
let chatJobs = new Map();
function renderChat() {
  const chat = FL().chat || [];
  const answered = new Set(chat.filter((m) => m.reply_to).map((m) => m.reply_to));
  $("#chatLog").innerHTML = chat.map((m) => {
    const files = (m.files || []).map((f) => isVid(f) ? `<video src="${f}" controls playsinline preload="metadata"></video>`
      : `<figure><img src="${f}" alt="">${m.role === "flow" ? `<div class="to">${Object.entries(OPT.photo_kinds).map(([k, l]) => `<button class="btn mini" data-to="${k}" data-file="${esc(f)}" title="이 그림을 ${l} 칸에">→ ${l.replace(" 사진", "")}</button>`).join("")}</div>` : ""}</figure>`).join("");
    const j = chatJobs.get(m.job);
    const wait = m.role === "user" && !answered.has(m.id) ? `<small class="wait">${j && (j.status === "failed" || j.stale) ? "멈췄어요 — 진행 상황을 봐 주세요" : "구글 Flow 에서 만드는 중…"}</small>` : "";
    return `<div class="msg ${m.role}"><div class="bubble">${esc(m.text)}${files ? `<div class="files">${files}</div>` : ""}${wait}</div><small>${esc((m.at || "").slice(5, 16).replace("T", " "))}</small></div>`;
  }).join("") || `<p class="hint">아직 대화가 없어요 — 얼굴 사진 · 일상 사진을 넣고(또는 「얼굴 사진 만들어 줘」라고 적고) 보내 보세요.</p>`;
  $("#chatLog").scrollTop = $("#chatLog").scrollHeight;
}

async function sendChat(e) {
  ripple(e);
  const text = $("#chatText").value.trim();
  if (!text) return toast("프롬프트를 적어 주세요");
  if (!flowOk()) return toast("「구글 Flow 크레딧 사용을 허락합니다」에 체크해 주세요 (위 🎬 칸)");
  const photos = [...document.querySelectorAll("#chatPhotos [data-att]:checked")].map((c) => c.dataset.att);
  try {
    await post("/api/board/chat", { slug: B.slug, text, kind: $("#chatKind").value, photos, consent: $("#chatConsent").checked });
    $("#chatText").value = ""; toast("보냈어요 — 구글 Flow 에서 만들면 여기에 답이 달려요");
    await openBoard(B.slug, false); loadJobs();
  } catch (err) { toast(err.message); }
}

function chips(el, target) {
  el.innerHTML = OPT.chat_examples.map((x) => `<button type="button" class="chip" data-chip="${esc(x)}">${esc(x)}</button>`).join("");
  el.onclick = (e) => {
    const b = e.target.closest("[data-chip]"); if (!b) return;
    const ta = $(target); ta.value = (ta.value.trim() ? ta.value.trim() + "\n" : "") + b.dataset.chip; ta.focus();
    ta.dispatchEvent(new Event("input", { bubbles: true }));
  };
}

// 장면 그림 · 영상
function thumb(s) {
  if (s.video && s.video.file) return `<video src="${fileUrl(s.video.file, s.video.at)}" controls muted playsinline preload="metadata"></video><span class="tag">영상 · ${esc((s.video.via || "").replace("flow:", ""))}</span>`;
  if (s.image && s.image.file) return `<img src="${fileUrl(s.image.file, s.image.at)}" alt="장면 ${s.n} 이미지"><span class="tag">Nano Banana 3</span>`;
  if (s.blockout) return `<img src="${fileUrl(s.blockout, B.updated)}" alt="장면 ${s.n} 덩어리 그림" class="ghost"><span class="tag">덩어리</span>`;
  return `<div class="empty">아직 없음</div>`;
}

function renderGrid() {
  const ratio = (B.aspect || "16:9").replace(":", " / ");
  $("#grid4").innerHTML = B.scenes.map((s) => `<figure class="sc" style="--ar:${ratio}">
      <div class="pic">${thumb(s)}</div>
      <figcaption><b>${s.n}</b> · ${s.start}–${s.end}초 · ${esc(s.camera)}<br><small>${esc(s.visual).slice(0, 90)}</small><br>
        <label class="btn mini up">⬆ 이미지<input type="file" hidden accept="image/png,image/jpeg,image/webp" data-stage="image" data-n="${s.n}"></label>
        <label class="btn mini up">⬆ 영상<input type="file" hidden accept="video/mp4,video/quicktime,video/webm" data-stage="video" data-n="${s.n}"></label>
      </figcaption></figure>`).join("");
}

function renderFinal() {
  $("#final").innerHTML = B.final ? `<h3>완성 영상</h3><video class="fin" src="${fileUrl(B.final, B.updated)}" controls playsinline></video>
    <p><a class="btn" href="${B.final}" download>⬇ final.mp4 받기</a></p>` : "";
}

async function putFile(url, f) {
  const r = await fetch(url, { method: "PUT", headers: UP, body: f });
  const d = await r.json().catch(() => ({})); if (!r.ok) throw new Error(d.error || r.statusText);
  return d;
}

async function upload(inp) {
  const f = inp.files[0]; if (!f) return;
  try {
    if (inp.dataset.photo) {
      await putFile(`/api/board/file?slug=${B.slug}&stage=photo&kind=${inp.dataset.photo}&name=${encodeURIComponent(f.name)}`, f);
      toast(`${OPT.photo_kinds[inp.dataset.photo]}을 넣었어요`);
    } else {
      await putFile(`/api/board/file?slug=${B.slug}&stage=${inp.dataset.stage}&scene=${inp.dataset.n}&name=${encodeURIComponent(f.name)}`, f);
      toast(`장면 ${inp.dataset.n}에 넣었어요`);
    }
    await openBoard(B.slug, false);
  } catch (err) { toast(err.message); }
}

async function loadList() {
  const { boards } = await api("/api/boards");
  $("#pick").innerHTML = `<option value="">+ 새 보드</option>` + boards.map((b) => `<option value="${b.slug}">${esc(b.title || b.slug)} · ${b.scenes}장면 · ${b.mode === "mv" ? "🎵 " : ""}${b.stage}</option>`).join("");
  if (B) $("#pick").value = B.slug;
}

async function openBoard(slug, move = true) {
  B = await api(`/api/board?slug=${encodeURIComponent(slug)}`);
  if (B.shotlist && (!S || S.slug !== B.shotlist) && !sDirty) await openShots(B.shotlist).catch(() => {});
  dirty = false; render();
  if (move) tab(qs.get("tab") && qs.get("slug") === slug ? qs.get("tab") : STEP_TAB[B.stage] || 2);
  $("#pick").value = slug;
}

let lastJobs = "";
async function loadJobs() {
  try {
    const { jobs } = await api("/api/jobs");
    const mine = jobs.filter((j) => /^(board|shotlist)/.test(j.kind || "") && ((B && j.slug === B.slug) || (S && j.shotlist === S.slug) || j.id === scriptJob)).slice(0, 8);
    chatJobs = new Map(jobs.filter((j) => j.kind === "board-flowchat").map((j) => [j.id, j]));
    // ✍️ 대본 쓰기가 보드를 만들면 그 보드를 연다
    const sj = jobs.find((j) => j.id === scriptJob);
    if (sj) {
      $("#wJob").textContent = `✍️ 대본 쓰기 · ${LABEL[sj.status] || sj.status}${sj.stale ? " (에이전트 멈춤)" : ""} ${(sj.log || []).slice(-1)[0] || ""}`;
      if (sj.status === "done" || sj.status === "failed" || sj.stale) {
        scriptJob = "";
        if (sj.slug) { await loadList(); await openBoard(sj.slug, false); tab(1); toast("Claude가 대본과 장면표를 만들었어요"); }
      }
    }
    const html = mine.map((j) => {
      const st = j.stale ? "stale" : j.status;
      const log = (j.log || []).slice(-1)[0] || "";
      return `<div class="job ${st}"><span class="pulse"></span><div><div class="t">${esc(j.kind.replace(/^board-|^shotlist-/, ""))} · ${LABEL[j.status] || j.status}${j.stale ? " (에이전트 멈춤)" : ""}</div>
        <div class="s">${esc(log)}</div></div><small class="s">${esc((j.updated || j.created || "").slice(5, 16))}</small></div>`;
    }).join("") || `<p class="hint">아직 작업이 없어요.</p>`;
    if (html !== lastJobs) {
      const wasActive = /class="job (queued|scripting|visuals|rendering)/.test(lastJobs);
      lastJobs = html; $("#jobs").innerHTML = html;
      if (wasActive && B && !dirty) openBoard(B.slug, false); // 작업이 진행되면 그림 · 표 · 채팅을 새로
    }
  } catch { /* 서버가 잠깐 꺼져도 다음에 */ }
}

async function init() {
  OPT = await api("/api/board/options");
  $("#bName").textContent = OPT.browser;
  $("#mvModel").textContent = OPT.mv_model;
  chips($("#fChips"), "#fPrompt"); chips($("#chatChips"), "#chatText");
  document.querySelectorAll("#tabs [role=tab]").forEach((b) => (b.onclick = () => {
    if (!B && !["0", "1"].includes(b.dataset.tab)) return toast("먼저 대본 · 장면표를 만들어 주세요");
    tab(b.dataset.tab);
  }));
  document.querySelectorAll("[data-go]").forEach((b) => (b.onclick = async () => { if (dirty) await save(); tab(b.dataset.go); }));
  $("#btnGo3").onclick = async () => { await save({ stage: B.stage === "edit" || B.stage === "table" ? "motion" : B.stage }); tab(3); };
  $("#btnSave").onclick = () => save().catch((e) => toast(e.message));
  $("#btnScript").onclick = async (e) => {
    ripple(e);
    try {
      await ensureShots(); if (sDirty) await saveShots();
      if (!S.story) return toast("먼저 ⓪ 탭의 「줄거리」를 적어 주세요");
      const j = await post("/api/board/script", { shotlist: S.slug, seconds: +$("#wSec").value || 60, aspect: $("#wAspect").value, mode: $("#wMode").value, note: $("#wNote").value });
      scriptJob = j.id; toast("Claude가 줄거리와 샷리스트로 대본을 쓰는 중 — 끝나면 장면표가 열려요"); loadJobs();
    } catch (err) { toast(err.message); }
  };
  $("#btnNew").onclick = async (e) => {
    ripple(e);
    const text = $("#text").value.trim();
    if (!text) return toast("장면을 적어 주세요");
    try {
      B = await post("/api/board/new", { text, title: $("#title").value, seconds: +$("#seconds").value || null, aspect: $("#aspect").value, style: $("#style").value, shotlist: S ? S.slug : null });
      dirty = false; render(); await loadList(); syncUrl("1");
      toast(`${B.scenes.length}장면 장면표를 만들었어요`);
    } catch (err) { toast(err.message); }
  };
  $("#btnRefine").onclick = async () => {
    try { await post("/api/board/refine", { slug: B.slug }); toast("Claude가 장면표를 다듬는 중 — 끝나면 표가 바뀌어요"); loadJobs(); }
    catch (err) { toast(err.message); }
  };
  $("#btnMotion").onclick = (e) => runMotion(false, e);
  $("#btnMotionDraft").onclick = (e) => runMotion(true, e);
  $("#btnBlock").onclick = async () => { await post("/api/board/blockout", { slug: B.slug }); toast("덩어리 그림을 만드는 중"); setTimeout(() => openBoard(B.slug, false), 2500); };
  $("#btnFlow").onclick = (e) => runFlow("flow", e);
  $("#btnMv").onclick = (e) => runFlow("mv", e);
  $("#chatSend").onclick = (e) => sendChat(e);
  $("#chatText").addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) sendChat({ currentTarget: $("#chatSend"), clientX: 0, clientY: 0 }); });
  document.querySelectorAll(".tab[data-panel='4'] .modes [data-mode]").forEach((b) => (b.onclick = async () => {
    B = await post("/api/board/save", { slug: B.slug, flow: { mode: b.dataset.mode } }); renderFlow(); $("#table1").innerHTML = tableHTML(B);
  }));
  ["#fPrompt", "#fPins"].forEach((id) => $(id).addEventListener("input", saveFlowSoon));
  $("#fRes").onchange = saveFlowSoon;
  $("#fModel").onchange = () => { fNote(); post("/api/board/save", { slug: B.slug, video_model: $("#fModel").value }).then((b) => (B = b)); };
  document.addEventListener("change", (e) => {
    if (e.target.matches(".flowOk")) { const on = e.target.checked; document.querySelectorAll(".flowOk").forEach((c) => (c.checked = on)); if (B) on ? localStorage.setItem(okKey(), "1") : localStorage.removeItem(okKey()); }
    if (e.target.matches("#frames [data-k=action]")) saveFrames().catch((err) => toast(err.message));
    if (e.target.matches(".sc input[type=file], .ph input[type=file]")) upload(e.target);
  });
  $("#chatLog").addEventListener("click", async (e) => {
    const b = e.target.closest("[data-to]"); if (!b) return;
    try { await post("/api/board/photo_from", { slug: B.slug, file: b.dataset.file, kind: b.dataset.to }); toast(`${OPT.photo_kinds[b.dataset.to]} 칸에 넣었어요`); await openBoard(B.slug, false); }
    catch (err) { toast(err.message); }
  });
  $("#btnJoin").onclick = async () => {
    try { await post("/api/board/join", { slug: B.slug }); toast("이어 붙이는 중"); loadJobs(); setTimeout(() => openBoard(B.slug, false), 6000); }
    catch (err) { toast(err.message); }
  };
  $("#pick").onchange = () => { if ($("#pick").value) openBoard($("#pick").value); else { B = null; render(); tab(0); $("#text").value = ""; } };
  await initShots();
  await loadList();
  // 보드를 고르지 않고 들어오면 가장 최근 보드를 이어서 연다 (?new=1 이면 새로 · 보드가 없으면 ⓪ 줄거리부터)
  const latest = !qs.get("new") && ($("#pick").options[1] || {}).value;
  if (qs.get("slug")) await openBoard(qs.get("slug")).catch(() => tab(0));
  else if (latest && !qs.get("tab")) { await openBoard(latest, false).catch(() => {}); tab(STEP_TAB[B?.stage] || 2); }
  else { if (latest) await openBoard(latest, false).catch(() => {}); tab(qs.get("tab") || 0); }
  loadJobs(); setInterval(loadJobs, 5000);
}
init();
