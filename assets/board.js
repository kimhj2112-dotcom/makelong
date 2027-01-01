// 장면 보드 (makelong) — 줄거리 → 샷리스트 → ✍️ 대본 → 장면표 → 화면 고치기 → 덩어리 모션 → 🎬 구글 Flow 영상 제작
let B = null;          // 지금 보드 (board.json)
let OPT = null;        // /api/board/options
let dirty = false;     // ② 에서 고친 뒤 저장 안 함
let scriptJob = "";    // ✍️ 대본 쓰기 작업
let autoJob = "";      // ✨ 새 보드 자동 준비 작업 (대본 → 샷리스트 · 장면표 → 덩어리 모션)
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
  if (n === "4") checkGate();
}

// 🔒 영상 제작은 줄거리 · 샷리스트(그림까지) · 장면표가 다 찬 뒤에만 — 서버도 같은 기준으로 막는다
const locked = () => !!(B && (B.missing || []).length);
function renderGate() {
  const m = (B && B.missing) || [], lock = m.length > 0;
  $("#gateTag").textContent = lock ? `🔒 ${m.length}가지 남음` : "무료 크레딧 앱";
  $("#fGate").hidden = !lock;
  if (lock) {
    const link = !B.shotlist && S ? `<button class="btn primary" data-gate="link">지금 연 샷리스트 「${esc(S.title || S.slug)}」 잇기</button>` : "";
    $("#fGate").innerHTML = `<h3>🔒 줄거리와 샷리스트를 다 채우면 영상 제작이 열려요 <small>${m.length}가지 남음</small></h3>
      <ul>${m.map((x) => `<li>${esc(x.text)}</li>`).join("")}</ul>
      <div class="actions">${link}${[...new Set(m.map((x) => x.tab))].map((t) => `<button class="btn" data-gate="${t}">${t === 0 ? "⓪ 줄거리 · 샷리스트 채우러 가기" : "② 장면표 화면 칸 채우러 가기"}</button>`).join("")}</div>
      <p class="hint">그림은 ⓪ 탭의 「🍌 Nano Banana 3로 그림」으로 빈 샷만 만들거나 ⬆ 로 직접 넣어요. 필요 없는 샷은 ✕ 로 빼면 돼요.</p>`;
  }
  const why = "줄거리와 샷리스트를 다 채우면 눌러져요";
  const motion = !!B && (B.scenes.some((s) => s.blockout) || !!(B.animatic && B.animatic.file));
  ["#btnFlow", "#btnMv"].forEach((id) => { $(id).disabled = lock || !motion; $(id).title = lock ? why : motion ? "" : "먼저 ③ 덩어리 모션을 만들어 주세요"; });
  const app = $("#btnApp"); if (app) { app.disabled = lock; app.title = lock ? why : ""; }
  const day = $("#btnDaily"); if (day && lock && !day.classList.contains("on")) { day.disabled = true; day.title = why; }  // 켜 둔 것은 끌 수 있게 둔다
  const vid = $("#chatKind option[value=video]"); vid.disabled = lock; if (lock && $("#chatKind").value === "video") $("#chatKind").value = "image";
}
async function checkGate() {  // 샷리스트를 고치고 돌아왔을 때 다시 센다
  if (!B) return;
  const slug = B.slug;
  try { if (sDirty) await saveShots(); const b = await api(`/api/board?slug=${encodeURIComponent(slug)}`); if (B && B.slug === slug) { const was = locked(); B.missing = b.missing; if (was && !locked()) renderFlow(); else renderGate(); } } catch { /* 다음에 */ }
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
  $("#autoBox").hidden = !!B;
  if (!B) { $("#table1").innerHTML = ""; $("#act1").hidden = true; renderGate(); return; }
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
  if (APP() !== "flow") document.querySelectorAll("[data-flow-only]").forEach((el) => (el.hidden = true));
  else document.querySelectorAll("[data-flow-only]:not([data-show])").forEach((el) => (el.hidden = false));
  renderApps();
  $("#fRes").innerHTML = OPT.resolutions.map((r) => `<option>${r}</option>`).join(""); $("#fRes").value = f.res;
  if (document.activeElement !== $("#fPrompt")) $("#fPrompt").value = f.prompt || "";
  if (document.activeElement !== $("#fPins")) $("#fPins").value = (f.pins || []).join("\n");
  $("#fModel").innerHTML = OPT.video_models.map((m) => `<option value="${m.id}">${esc(m.label)}${m.id === OPT.default_video_model ? " — 기본" : ""}</option>`).join("");
  $("#fModel").value = B.video_model || OPT.default_video_model; fNote();
  document.querySelectorAll(".flowOk").forEach((c) => (c.checked = localStorage.getItem(okKey()) === "1"));
  $("#photos").innerHTML = ["face", "body", "daily"].map((k) => photoSlot(k, false)).join("");
  $("#chatPhotos").innerHTML = ["face", "daily", "body"].map((k) => photoSlot(k, true)).join("")
    + `<label class="ok consent"><input type="checkbox" id="chatConsent"> 사진 속 인물이 본인이거나 사용 허락을 받았어요</label>`;
  if (!$("#frames").contains(document.activeElement)) {
    $("#frames").innerHTML = `<ol class="frames">${B.scenes.map((s) => `<li data-n="${s.n}"><b>프레임 ${s.n}</b> <small>${s.start}–${s.end}초 · ${esc(s.text).slice(0, 40)}</small>
      <input data-k="action" value="${esc(s.action || "")}" placeholder="동작(댄스) — 예: 왼팔 웨이브 → 반 바퀴 턴 → 오른손 포인트" aria-label="프레임 ${s.n} 동작"></li>`).join("")}</ol>
      <p class="hint">프레임(장면)마다 동작을 적으면 Flow 에서 프레임마다 저장한 뒤 <b>Animate</b> 를 눌러요. 동작을 비우면 「화면」 칸에서 뽑아요.</p>`;
  }
  renderChat();
  renderDaily();
  renderCost();
  renderGate();
}

// 🆓 날마다 무료 크레딧으로 만들기 — 고른 앱의 하루 무료 몫씩, 이 PC 의 서버가 정한 시각에 날마다 이어서
const APP = () => (B && B.estimate && B.estimate.app) || B?.video_app || "flow";
const appOkKey = (a) => a === "flow" ? okKey() : `makelong.appOk.${B.slug}.${a}`;
function appOk(a) { return a === "flow" ? flowOk() : !!$("#appOk")?.checked; }

function renderDaily() {
  const e = B.estimate; if (!e || !e.daily) { $("#fDaily").innerHTML = ""; return; }
  const app = APP(), A = e.apps?.[app] || {}, flow = app === "flow";
  const m = flow ? FL().mode : "film";
  const p = flow ? e.daily[m] : A.plan;
  if (!p) { $("#fDaily").innerHTML = ""; return; }
  const unit = flow ? "크레딧" : A.unit, d = e.daily_set || {};
  const on = !!d.on && d.mode === m && (d.app || "flow") === app;
  const other = d.on && (d.app || "flow") !== app ? OPT.video_apps[d.app || "flow"]?.name : "";
  const rng = p.scenes.length ? `장면 ${p.scenes[0]}${p.scenes.length > 1 ? "–" + p.scenes.at(-1) : ""} (${p.credits} ${unit})` : "없음";
  const what = flow ? (m === "mv" ? "구글 Flow · 뮤직비디오 (Omni 1.2 Ingredients)" : "구글 Flow · 일반 영상 (Veo 3.1 Lite 만)") : `${A.name} · ${A.model}`;
  const hour = d.hour ?? 9;
  const state = !p.todo ? "✅ 모든 장면에 영상이 있어요"
    : on && locked() ? "⏸ 켜져 있지만 기다리는 중 · 줄거리와 샷리스트가 다 차면 이어서 시작해요"
    : on ? `🟢 켜짐 · 날마다 ${hour}시에 무료 크레딧이 채워지면 이 PC 가 이어서 만들어요${d.last ? ` · 마지막 ${esc(d.last)}` : ""} · 다음 몫 ${rng}`
    : `다음 몫 ${rng}${p.scenes.length ? "" : ` — 한 장면 값이 하루 무료(${p.budget})보다 커요`}`;
  $("#fDaily").innerHTML = `<div class="final-go">
      <button class="icon-btn big ${on ? "on" : ""}" id="btnDaily" ${p.todo ? "" : "disabled"}><span class="ic" aria-hidden="true">🆓</span><b>${on ? "무료 크레딧으로 자동 제작 중 — 끄기" : "무료 크레딧이 채워지면 자동 제작"}</b>
        <small>${esc(what)} · 하루 ${p.budget} ${unit} · 남은 ${p.todo}/${p.total}장면 · 약 ${p.days}일 · 0원</small></button>
      <label class="f-opts"><span><small>날마다 시작 시각</small><br><select id="dHour" aria-label="날마다 시작 시각">${Array.from({ length: 24 }, (_, h) => `<option value="${h}" ${h === hour ? "selected" : ""}>${h}시</option>`).join("")}</select></span></label>
      <p class="hint">${state}. 켜면 오늘 몫을 바로 시작하고, 다음 날부터는 정한 시각(무료 크레딧이 다시 채워진 뒤)에 서버가 다음 장면을 이어 만들어요 (이 PC 와 서버가 켜져 있어야 해요). 다 되면 이어 붙여 final.mp4 를 만들고 저절로 꺼져요. 크레딧이 모자라면 충전하지 않고 그날은 멈춰요.${other ? ` <b>지금은 ${esc(other)} 로 켜져 있어요 — 켜면 이 앱으로 바뀌어요.</b>` : ""}</p></div>`;
  $("#dHour").onchange = async () => { if (on) { await post("/api/board/daily", { slug: B.slug, on: true, mode: m, app, hour: +$("#dHour").value, confirm: true, consent: m === "mv" ? $("#mvConsent").checked : undefined }).catch((err) => toast(err.message)); openBoard(B.slug, false); } };
  $("#btnDaily").onclick = async (ev) => {
    ripple(ev);
    if (on) { await post("/api/board/daily", { slug: B.slug, on: false }); toast("무료 크레딧 자동 제작을 껐어요"); return openBoard(B.slug, false); }
    if (!appOk(app)) return toast(`「${flow ? "구글 Flow" : A.name} 크레딧 사용을 허락합니다」에 체크해 주세요`);
    if (m === "mv" && !$("#mvConsent").checked) return toast("뮤직비디오는 「사진 속 인물이 본인이거나 사용 허락을 받았어요」에 체크해 주세요");
    if (dirty) await save();
    if (m === "mv") await saveFrames();
    try {
      const r = await post("/api/board/daily", { slug: B.slug, on: true, mode: m, app, hour: +$("#dHour").value, confirm: true, consent: m === "mv" ? $("#mvConsent").checked : undefined });
      toast(r.job ? `🆓 오늘 몫(${rng})을 시작했어요 — 내일부터 날마다 이어서` : `🆓 켰어요 — ${r.note || "내일부터 이어서"}`);
      await openBoard(B.slug, false); loadJobs();
    } catch (err) { toast(err.message); }
  };
}

// 앱 고르기 — 잔액 · 하루 무료 · 이 보드 크레딧 · 며칠
const APKEY = "ml-app-price";  // {app: {fee: 월 요금(원), credits: 한 달 크레딧}} — 이 PC 브라우저에 기억
const appPrice = (a) => (JSON.parse(localStorage.getItem(APKEY) || "{}")[a] || {});
function perCredit(a) {
  if (a === "flow") { const S = priceSet(); return { plan: S.fee / OPT.credits.monthly[S.plan], label: `${S.plan} 구독 단가` }; }
  const p = appPrice(a); return +p.fee > 0 && +p.credits > 0 ? { plan: p.fee / p.credits, label: "입력한 요금제 단가" } : null;
}
const when = (at) => at ? String(at).slice(5, 16).replace("T", " ") : "";

function renderApps() {
  const e = B.estimate; if (!e || !e.apps) { $("#fApps").innerHTML = ""; $("#appGo").innerHTML = ""; return; }
  const cur = APP(), bal = B.balances || {};
  $("#fApps").innerHTML = Object.keys(OPT.video_apps).map((id) => {
    const A = e.apps[id], b = bal[id], ready = A.ready && A.daily_free;
    const cost = A.total == null ? "단가 확인 필요" : `이 보드 ${A.total.toLocaleString()} ${A.unit}${A.rest !== A.total ? ` (남은 ${A.rest.toLocaleString()})` : ""}`;
    const days = A.plan ? (A.plan.todo ? `무료로 약 ${A.plan.days}일` : "✅ 다 만듦") : "";
    const how = A.id === "flow" ? "공식" : A.measured ? "잰 값" : "추정";
    return `<button type="button" role="radio" class="app ${id === cur ? "on" : ""}" data-app="${id}" aria-checked="${id === cur}" ${ready ? "" : "disabled"} title="${esc(A.note)}">
      <span class="app-name">${esc(A.name)} <small>${esc(A.model)}</small></span>
      <strong>${b ? `${Number(b.value).toLocaleString()} <small>${esc(A.unit)} 남음</small>` : `<small>잔액 기록 없음</small>`}</strong>
      <span class="app-note">${A.daily_free ? `하루 무료 ${A.daily_free}` : "무료 분량 확인 안 됨"}${b ? ` · ${esc(when(b.at))} ${esc(b.from)}` : ""}</span>
      <span class="app-note">${cost}${A.clip_cost ? ` · 클립당 ${A.clip_cost} (${how})` : ""}${days ? ` · ${days}` : ""}</span></button>`;
  }).join("");
  $("#fApps").onclick = async (ev) => {
    const btn = ev.target.closest("[data-app]"); if (!btn || btn.disabled || btn.dataset.app === cur) return;
    try { B = await post("/api/board/save", { slug: B.slug, video_app: btn.dataset.app }); renderFlow(); toast(`${OPT.video_apps[btn.dataset.app].name} 로 만들어요`); }
    catch (err) { toast(err.message); }
  };
  renderAppGo();
}

// 고른 앱으로 지금 만들기 — 가진 크레딧으로 · 모자라면 원화로 얼마인지
function renderAppGo() {
  const e = B.estimate, app = APP(), A = e.apps[app], b = (B.balances || {})[app];
  const rest = A.rest ?? 0, have = b ? Number(b.value) : null, unit = A.unit;
  const need = have == null ? null : Math.max(0, rest - have);
  const pc = perCredit(app);
  const money = (n) => pc ? `약 <b>${won(n * pc.plan)}</b> <small>(${pc.label} 1${unit} ${pc.plan.toFixed(1)}원)</small>` : `<small>요금제 단가를 넣으면 원화로 보여 드려요</small>`;
  const price = !rest ? "✅ 남은 장면이 없어요"
    : have == null ? `남은 장면 ${rest.toLocaleString()} ${unit} · 잔액 기록이 없어요 — 시작하면 앱 화면에서 읽어 기록해요 · 유료로 치면 ${money(rest)}`
    : need ? `남은 장면 ${rest.toLocaleString()} ${unit} · 잔액 ${have.toLocaleString()} → <b>${need.toLocaleString()} ${unit} 모자라요</b> · 가진 만큼 만들고 멈춰요 · 모자란 몫을 사면 ${money(need)} · 또는 하루 무료로 약 ${A.plan?.days ?? "?"}일 (0원)`
    : `남은 장면 ${rest.toLocaleString()} ${unit} · 잔액 ${have.toLocaleString()} 안에서 <b>다 돼요 (추가 0원)</b> · 이미 낸 요금제 몫으로 치면 ${money(rest)}`;
  if (app === "flow") { $("#appGo").innerHTML = `<p class="hint">💰 지금 전부 만들기: ${price} — 아래 🎬 영상 제작 · 💳 예상 비용에서 자세히.</p>`; return; }
  const p = appPrice(app);
  $("#appGo").innerHTML = `<div class="final-go">
      <button class="icon-btn big" id="btnApp"><span class="ic" aria-hidden="true">🎬</span><b>지금 만들기 · ${esc(A.name)}</b><small>${esc(A.model)} · 장면 이미지(있으면) → 영상 · 가진 크레딧으로 · 다 되면 final.mp4</small></button>
      <div class="f-opts">
        <label class="ok"><input type="checkbox" id="appOk" ${localStorage.getItem(appOkKey(app)) === "1" ? "checked" : ""}> ${esc(A.name)} 크레딧 사용을 허락합니다 <small>(구매 · 충전 · 구독은 안 함)</small></label>
        <label><small>클립당 ${esc(unit)} (${A.measured ? "잰 값" : "추정"})</small><input type="number" min="1" step="1" id="appClip" value="${A.clip_cost}"></label>
        <label><small>요금제 월 요금 (원)</small><input type="number" min="0" step="100" data-ap="fee" value="${p.fee ?? ""}" placeholder="앱 요금표 보고"></label>
        <label><small>한 달 ${esc(unit)}</small><input type="number" min="0" step="1" data-ap="credits" value="${p.credits ?? ""}" placeholder="예: 3000"></label>
      </div>
      <p class="hint">💰 ${price}</p>
      <p class="hint">${esc(A.note)} · <a href="${esc(A.url)}" target="_blank" rel="noopener">${esc(A.name)} 열기 ↗</a>${A.buy_url ? ` · <a href="${esc(A.buy_url)}" target="_blank" rel="noopener">요금표 ↗</a> <small>(결제는 직접 — 프로그램은 구매 · 충전 · 구독을 누르지 않아요)</small>` : ""}</p></div>`;
  $("#appOk").onchange = () => $("#appOk").checked ? localStorage.setItem(appOkKey(app), "1") : localStorage.removeItem(appOkKey(app));
  $("#appClip").onchange = async () => {
    const v = +$("#appClip").value; if (!(v > 0)) return;
    try { B = await post("/api/board/save", { slug: B.slug, apps: { [app]: { clip_cost: v } } }); renderFlow(); } catch (err) { toast(err.message); }
  };
  $("#appGo").querySelectorAll("[data-ap]").forEach((el) => el.onchange = () => {
    const all = JSON.parse(localStorage.getItem(APKEY) || "{}");
    all[app] = { ...(all[app] || {}), [el.dataset.ap]: el.value }; localStorage.setItem(APKEY, JSON.stringify(all)); renderAppGo(); renderGate();
  });
  $("#btnApp").onclick = async (ev) => {
    ripple(ev);
    if (!$("#appOk").checked) return toast(`「${A.name} 크레딧 사용을 허락합니다」에 체크해 주세요`);
    if (dirty) await save();
    const body = { slug: B.slug, app, confirm: true };
    try { await post("/api/board/app", body); toast(`🎬 ${A.name} 로 영상 제작을 시작했어요 — 아래 진행 상황`); loadJobs(); }
    catch (err) {
      if (err.status === 409 && window.confirm(`${err.message}\n그래도 새로 시작할까요?`)) { await post("/api/board/app", { ...body, force: true }); loadJobs(); }
      else toast(err.message);
    }
  };
}

// 원화 환산 설정 — 이 PC 브라우저에 기억 (요금제 · 월 요금 · 환율 · 남은 크레딧)
const PKEY = "ml-flow-price";
function priceSet() {
  const P = OPT.prices, d = JSON.parse(localStorage.getItem(PKEY) || "{}");
  const plan = P.plan_krw[d.plan] != null ? d.plan : P.plan;
  return { plan, fee: +d.fee > 0 ? +d.fee : P.plan_krw[plan], fx: +d.fx > 0 ? +d.fx : P.usd_krw, bal: d.bal === "" || d.bal == null ? null : +d.bal };
}
let costTab = "cost";
const won = (n) => `${Math.round(n).toLocaleString("ko-KR")}원`;

function renderCost() {
  const e = B.estimate; if (!e) { $("#fCost").innerHTML = ""; return; }
  const c = OPT.credits, P = OPT.prices, S = priceSet(), mv = FL().mode === "mv";
  const perPlan = S.fee / c.monthly[S.plan];                 // 구독료 ÷ 한 달 크레딧
  const perTop = (P.topup[0][1] / P.topup[0][0]) * S.fx;     // 충전 1크레딧
  const money = (n) => typeof n === "number" ? `<small>${S.plan} 구독 ${won(n * perPlan)} · 충전 ${won(n * perTop)}</small>` : "";
  const rows = mv
    ? [["🎵 뮤직비디오 · Omni 1.2 Ingredients", `약 ${e.mv}`, e.mv, `${e.seconds}초 × 초당 ${c.omni_per_sec[e.res]} (Omni Flash 1.2 단가로 추정)`]]
    : [["🍌 장면 이미지 · Nano Banana 3", "0 (확인됨)", null, `${e.image.count}장 · 샷리스트 28장 만들 때 크레딧이 줄지 않았어요`],
       ["🎬 Veo 3.1 Lite 만", e.veo, e.veo, `클립당 ${c.veo_lite_clip} · 8초까지 · 하루 무료 ${c.daily_free}이면 ${e.days_free_veo}일`],
       ["🎬 Omni 1.2 Flash 만", e.omni, e.omni, `${e.seconds}초 × 초당 ${c.omni_per_sec[e.res]} (${e.res})`],
       ["🎬 기본 (Veo Lite → 모자라면 Omni)", `${e.veo}~${e.omni}`, null, "Veo Lite 로 다 되면 낮은 쪽"]];
  const most = mv ? e.mv : e.omni, least = mv ? e.mv : e.veo;
  const tabs = `<div class="ctabs" role="tablist">${[["cost", "💳 예상 비용"], ["topup", "➕ 크레딧 충전"]].map(([k, l]) => `<button role="tab" data-ct="${k}" aria-selected="${costTab === k}">${l}</button>`).join("")}</div>`;
  const set = `<div class="cset">
      <label><small>내 요금제</small><select data-p="plan">${Object.keys(P.plan_krw).map((k) => `<option ${k === S.plan ? "selected" : ""}>${k}</option>`).join("")}</select></label>
      <label><small>월 요금 (원)</small><input type="number" min="0" step="100" data-p="fee" value="${S.fee}"></label>
      <label><small>환율 (원/$)</small><input type="number" min="1" step="1" data-p="fx" value="${S.fx}"></label>
      <label><small>남은 크레딧 (Flow 화면)</small><input type="number" min="0" step="1" data-p="bal" value="${S.bal ?? ""}" placeholder="예: 250"></label></div>`;
  let body;
  if (costTab === "cost") {
    body = `<table class="stbl"><tbody>${rows.map(([a, b, n, d]) => `<tr><td>${a}</td><td class="t"><b>${b}</b><br>${money(n)}</td><td><small>${esc(d)}</small></td></tr>`).join("")}</tbody></table>
      <p class="hint">원화: <b>${S.plan} 구독 단가</b> = 월 ${won(S.fee)} ÷ ${c.monthly[S.plan]} 크레딧 = 1크레딧 약 ${perPlan.toFixed(1)}원 (이미 내는 구독료 안에서 쓰는 몫) · <b>충전</b> = $${P.topup[0][1]}/${P.topup[0][0].toLocaleString()} 크레딧 × ${S.fx.toLocaleString()}원 = 1크레딧 약 ${perTop.toFixed(1)}원. 하루 무료 ${c.daily_free} 크레딧만 쓰면 0원.</p>`;
  } else {
    const bal = S.bal ?? (c.monthly[S.plan] + c.daily_free);
    const need = Math.max(0, most - bal), needLo = Math.max(0, least - bal);
    const can = P.topup_plans.includes(S.plan);
    const pk = (n) => { const out = []; let left = n; for (const [cr, usd] of [...P.topup].sort((a, b) => b[0] - a[0])) { const k = Math.floor(left / cr); if (k) { out.push([cr, usd, k]); left -= k * cr; } } if (left > 0) { const [cr, usd] = P.topup.reduce((a, b) => a[0] < b[0] ? a : b); const f = out.find((x) => x[0] === cr); f ? f[2]++ : out.push([cr, usd, 1]); } return out; };
    const plan = need ? pk(need) : [];
    const sum = plan.reduce((t, [, usd, k]) => t + usd * k, 0);
    body = `<table class="stbl"><thead><tr><td>충전 묶음</td><td class="t">달러</td><td>원화 (환율 ${S.fx.toLocaleString()}원)</td></tr></thead><tbody>
      ${P.topup.map(([cr, usd]) => `<tr><td>${cr.toLocaleString()} 크레딧</td><td class="t"><b>$${usd}</b></td><td>약 <b>${won(usd * S.fx)}</b> <small>· 1크레딧 ${(usd * S.fx / cr).toFixed(1)}원 · 이 보드 ${Math.floor(cr / Math.max(1, most))}편 분량</small></td></tr>`).join("")}
      </tbody></table>
      <p class="hint">이 보드: ${least === most ? most : `${least}~${most}`} 크레딧 · 남은 크레딧 ${bal.toLocaleString()}${S.bal == null ? ` (입력 안 함 — ${S.plan} 한 달 ${c.monthly[S.plan]} + 오늘 무료 ${c.daily_free}로 계산)` : ""} →
        ${need ? `<b>${needLo ? needLo + "~" : "최대 "}${need} 크레딧 모자라요</b> · 가장 싼 충전: ${plan.map(([cr, usd, k]) => `${cr.toLocaleString()} × ${k}`).join(" + ")} = $${sum} ≈ <b>${won(sum * S.fx)}</b> · 또는 하루 무료 ${c.daily_free} 크레딧으로 ${Math.ceil(need / c.daily_free)}일 나눠 만들기 (0원)` : "<b>지금 크레딧으로 충분해요 — 충전 필요 없음</b>"}</p>
      <p class="hint ${can ? "" : "warn"}">${can ? `${S.plan} 요금제는 충전할 수 있어요.` : `⚠️ Google One 안내로는 <b>${S.plan} 요금제는 충전 구매가 안 돼요</b> (${P.topup_plans.join(" · ")} 만). Flow 도움말은 Plus 도 된다고 적혀 있어 서로 달라요 — 충전 화면에서 확인하세요. 무료 크레딧으로 며칠 나눠 만들거나 요금제를 바꾸는 방법이 있어요.`}
        충전 크레딧은 ${esc(P.topup_valid)} 유효 · 하루 자동 충전 5회까지.</p>
      <p><a class="btn" href="${esc(P.buy_url)}" target="_blank" rel="noopener">Google One 「AI 크레딧 받기」 열기 ↗</a> <small>— 결제는 직접 하세요. 프로그램은 충전 · 구독 · 업그레이드를 누르지 않아요.</small></p>`;
  }
  $("#fCost").innerHTML = `<h4>💳 예상 구글 Flow 크레딧 · 원화 <small>${e.scenes}장면 · ${e.seconds}초 · ${e.res} · 프롬프트당 결과 1개 기준</small></h4>${tabs}${set}${body}
    <p class="hint">크레딧: 모든 계정 하루 ${c.daily_free} (안 쓰면 사라짐) · 한 달 추가 Plus ${c.monthly.Plus} · Pro ${c.monthly.Pro} · Ultra ${c.monthly.Ultra}. 결과를 2개씩 받으면 2배. 출처: ${esc(OPT.credit_source)} · ${esc(P.source)} — Flow · 결제 화면의 표시가 우선이에요.</p>`;
  $("#fCost").querySelectorAll("[data-ct]").forEach((b) => b.onclick = () => {
    costTab = b.dataset.ct; renderCost();
    if (costTab === "topup") window.open(P.buy_url, "_blank", "noopener"); // 충전 탭 = Google One 충전 화면도 새 탭으로
  });
  $("#fCost").querySelectorAll("[data-p]").forEach((el) => el.onchange = () => {
    const d = JSON.parse(localStorage.getItem(PKEY) || "{}");
    d[el.dataset.p] = el.value;
    if (el.dataset.p === "plan") delete d.fee;               // 요금제를 바꾸면 그 요금제 기본 요금으로
    localStorage.setItem(PKEY, JSON.stringify(d)); renderCost();
  });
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
    const wait = m.role === "user" && !answered.has(m.id) ? `<small class="wait">${m.canceled || j?.status === "canceled" ? "⏹ 취소했어요" : j && (j.status === "failed" || j.stale) ? "멈췄어요 — 진행 상황을 봐 주세요" : "구글 Flow 에서 만드는 중…"}</small>` : "";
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
  if (sendChat.busy) return; // 보내는 중에 또 누르면 무시 (두 번 올라가지 않게)
  sendChat.busy = true; $("#chatSend").disabled = true;
  try {
    await post("/api/board/chat", { slug: B.slug, text, kind: $("#chatKind").value, photos, consent: $("#chatConsent").checked });
    $("#chatText").value = ""; toast("보냈어요 — 구글 Flow 에서 만들면 여기에 답이 달려요");
    await openBoard(B.slug, false); loadJobs();
  } catch (err) { toast(err.message); }
  finally { sendChat.busy = false; $("#chatSend").disabled = false; }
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
    <p><a class="btn" href="${B.final}" download>⬇ ${B.final.split("/").pop()} 받기</a></p>` : "";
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
    const mine = jobs.filter((j) => /^(board|shotlist)/.test(j.kind || "") && ((B && j.slug === B.slug) || (S && j.shotlist === S.slug) || j.id === scriptJob || j.id === autoJob)).slice(0, 8);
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
    const aj = jobs.find((j) => j.id === autoJob);
    if (aj) {
      $("#aJob").textContent = `✨ 자동 준비 · ${LABEL[aj.status] || aj.status}${aj.stale ? " (에이전트 멈춤)" : ""} ${(aj.log || []).slice(-1)[0] || ""}`;
      if (aj.status === "done" || aj.status === "failed" || aj.stale) {
        autoJob = ""; localStorage.removeItem("ml-auto-job");
        if (aj.slug) { await loadList(); await openBoard(aj.slug, false); tab(3); toast(aj.status === "done" ? "자동 준비가 끝났어요 — 덩어리 모션을 확인하고 ④ 🎬 영상 제작으로" : "자동 준비가 중간에 멈췄어요 — 진행 상황을 봐 주세요"); }
      }
    }
    const html = mine.map((j) => {
      const st = j.stale ? "stale" : j.status;
      const log = (j.log || []).slice(-1)[0] || "";
      return `<div class="job ${st}"><span class="pulse"></span><div><div class="t">${esc(j.kind.replace(/^board-|^shotlist-/, ""))} · ${LABEL[j.status] || j.status}${j.stale ? " (에이전트 멈춤)" : ""}</div>
        <div class="s">${esc(log)}</div></div><small class="s">${esc((j.updated || j.created || "").slice(5, 16))}</small>${cancelBtn(j)}</div>`;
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
  $("#topupLink").href = OPT.prices.buy_url;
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
  $("#aImages").checked = localStorage.getItem("makelong.autoImages") === "1";
  $("#aImages").onchange = () => localStorage.setItem("makelong.autoImages", $("#aImages").checked ? "1" : "0");
  $("#btnAuto").onclick = async (e) => {
    ripple(e);
    const text = $("#aText").value.trim();
    if (text.length < 10) return toast("대본(또는 이야기)을 한두 줄 이상 붙여 넣어 주세요");
    if (autoJob) return toast("자동 준비가 이미 돌고 있어요 — 아래 진행 상황");
    try {
      const j = await post("/api/board/auto", { text, seconds: +$("#aSec").value || null, aspect: $("#aAspect").value, mode: $("#aMode").value, note: $("#aNote").value, images: $("#aImages").checked });
      autoJob = j.id; localStorage.setItem("ml-auto-job", j.id);
      toast($("#aImages").checked ? "샷리스트를 채우고 인물 → 소품 → 배경 그림을 그린 뒤 장면표 · 덩어리 모션까지 만드는 중 — 끝나면 ③ 탭이 열려요" : "Claude 가 샷리스트 · 스타일 · 장면표를 고르고 덩어리 모션까지 만드는 중 — 끝나면 ③ 탭이 열려요"); loadJobs();
    } catch (err) { toast(err.message); }
  };
  autoJob = localStorage.getItem("ml-auto-job") || "";  // 창을 닫았다 열어도 이어서 지켜본다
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
  $("#fGate").addEventListener("click", async (e) => {
    const g = e.target.closest("[data-gate]"); if (!g) return;
    if (g.dataset.gate !== "link") return tab(g.dataset.gate);
    try { B = await post("/api/board/save", { slug: B.slug, shotlist: S.slug }); render(); toast("샷리스트를 이 보드에 이었어요"); } catch (err) { toast(err.message); }
  });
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
  $("#pick").onchange = () => { if ($("#pick").value) openBoard($("#pick").value); else { B = null; render(); tab(0); $("#text").value = ""; $("#aText").focus(); } };
  await initShots();
  await loadList();
  // 보드를 고르지 않고 들어오면 가장 최근 보드를 이어서 연다 (?new=1 이면 새로 · 보드가 없으면 ⓪ 줄거리부터)
  const latest = !qs.get("new") && ($("#pick").options[1] || {}).value;
  if (qs.get("slug")) await openBoard(qs.get("slug")).catch(() => tab(0));
  else if (latest && !qs.get("tab")) { await openBoard(latest, false).catch(() => {}); tab(STEP_TAB[B?.stage] || 2); }
  else { if (latest) await openBoard(latest, false).catch(() => {}); tab(qs.get("tab") || 0); }
  if (!B) render();  // 보드가 없으면 ✨ 대본 칸부터
  $("#jobs").addEventListener("click", async (e) => {
    const b = e.target.closest("[data-cancel]");
    if (b && await cancelJob(b.dataset.cancel, b)) { lastJobs = ""; loadJobs(); }
  });
  loadJobs(); setInterval(loadJobs, 5000);
}
init();
