// 메인: 버튼 한 번 → 주제 · 대본 · 그래픽 · 영상 · 노래 · 렌더까지
const KINDS = [["angle", "이야기 형식"], ["motion", "모션그래픽"], ["music", "배경음악"], ["voice", "목소리"], ["route", "영상 재료"]];
const pinned = {};
let next = null, before = null;
// 롱폼 글자 수 — 내 대본이면 그 길이, 아니면 고른 길이(1분에 약 370자)
const voicePick = VoicePick($("#voicePick"), { unit: "롱폼 1편", chars: () => (mode === "script" ? scriptText().length : 0) || (choice.minutes || 5) * 370,
  onChange: (v) => { $("#eleven").checked = !!v; $("#eleven").disabled = !!v; } });

// ── 만들기 ──
const picked = () => [...document.querySelectorAll("#refs input:checked")].map((i) => i.value);

// ── 주제로 / 내 대본으로 ──
let mode = "topic";
const scriptText = () => $("#script").value.trim();
function setMode(m) {
  mode = m;
  document.querySelectorAll(".modes [data-mode]").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.mode === m)));
  const s = m === "script";
  $("#scriptBox").hidden = !s;
  ["#pkRefsGroup", "#metaBox"].forEach((id) => { $(id).hidden = s; });
  $("#topic").placeholder = s ? "영상 제목 (비우면 대본을 보고 정해요)" : "주제 (비우면 요즘 뜨는 주제로 자동 선정)";
  $("#topic").setAttribute("aria-label", s ? "영상 제목" : "주제");
  $("#tplHint").innerHTML = s ? "내 대본 모드에서는 대본의 문장·순서·길이는 그대로 두고, 고른 항목은 <b>장면 나누기·챕터·화면·음악·목소리</b>에만 적용해요."
    : "고른 항목은 위 <b>스타일</b>보다 템플릿을 따라요 (예: 길이·장면 속도를 고르면 길이도 템플릿에 가장 가까운 분으로 바뀜).";
  if (s) $("#script").focus();
  renderPicks();
}
document.querySelector(".modes").addEventListener("click", (e) => { const b = e.target.closest("[data-mode]"); if (b) setMode(b.dataset.mode); });
function countScript() {
  const n = scriptText().length, sec = Math.round(n / 370 * 60);
  $("#scriptCount").textContent = n ? `${n.toLocaleString()}자 · 약 ${clock(sec)} 분량${n < 100 ? " · 100자 이상 넣어 주세요" : ""}` : "";
  if (mode === "script" && catalog) renderPicks();
}
$("#script").value = localStorage.getItem("scriptDraft") || ""; // 창을 닫아도 붙여넣은 대본이 남게
$("#script").addEventListener("input", () => { localStorage.setItem("scriptDraft", $("#script").value); countScript(); });
countScript();

async function make(force = false) {
  const btn = $("#btnMake");
  const script = mode === "script" ? scriptText() : null;
  if (script !== null && script.length < 100) { $("#script").focus(); return toast("대본을 100자 이상 넣어 주세요"); }
  const need = missing();
  if (need.length) { $("#variant").scrollIntoView({ behavior: REDUCED ? "auto" : "smooth", block: "start" }); return toast(`먼저 ${need.join(" · ")}을(를) 골라 주세요`); }
  const template = tplValue();
  if (template === false) { $("#tplBox").open = true; $("#tplUrl").focus(); return toast("템플릿 링크가 올바르지 않아요 (https:// 주소)"); }
  if (uploading) return toast("파일을 올리는 중이에요. 다 올라가면 다시 눌러 주세요");
  const materials = matValue();
  if (materials === false) { $("#matBox").open = true; $("#matLinks").focus(); return toast("링크는 한 줄에 하나씩 https:// 주소로 넣어 주세요"); }
  const presenter = castValue();
  if (presenter === false) return;
  btn.disabled = true;
  try {
    const meta = script === null ? $("#meta").value.trim() : "";
    const j = await post("api/make", { meta, ...(script !== null && { script }), topic: $("#topic").value.trim(), refs: choice.refs === "pick" ? picked() : [], refs_mode: script !== null ? "none" : choice.refs,
      minutes: choice.minutes || 5, eleven: $("#eleven").checked, eleven_voice: voicePick.value(),
      review: $("#review").checked, force, template, motionzip: mz && (mz.auto ? { auto: true } : { url: mz.url }), materials, presenter, variant: next ? Object.fromEntries(KINDS.map(([k]) => [k, pinned[k] || next[k]])) : {} });
    if (script !== null && j.mode !== "script") toast("서버가 예전 버전이라 대본이 빠졌어요. 서버 창을 닫고 start.bat 을 다시 실행해 주세요");
    else if (script !== null) { toast(`v${j.variant.version} 시작 · 내 대본 · ${j.variant_labels.motion}`); $("#script").value = ""; localStorage.removeItem("scriptDraft"); countScript(); }
    else toast(`v${j.variant.version} 시작${j.template ? ` · 템플릿(${j.template.kind_label})` : ""} · ${j.variant_labels.angle} · ${j.variant_labels.motion}`);
    if (mz && !j.motionzip) toast("서버가 예전 버전이라 MotionZip 링크는 빠졌어요. 서버를 다시 켜 주세요");
    if (template && !j.template) toast("서버가 예전 버전이라 템플릿은 빠졌어요. 서버 창을 닫고 start.bat 을 다시 실행해 주세요");
    if ((materials && !j.materials) || (presenter && !j.presenter)) toast("서버가 예전 버전이라 참고 자료·강사가 빠졌어요. 서버 창을 닫고 start.bat 을 다시 실행해 주세요");
    else if (materials || presenter) resetInputs();
    if (meta && !j.meta) toast("서버가 예전 버전이라 메타AI 답은 빠졌어요. 서버 창을 닫고 start.bat 을 다시 실행해 주세요"); else $("#meta").value = "";
    $("#refs").innerHTML = ""; $("#refBox").open = false;
    if (voicePick.value() && !j.variant.eleven) toast("서버가 예전 버전이라 고른 목소리는 빠졌어요. 서버를 다시 켜 주세요");
    voicePick.clear();
    for (const k in pinned) delete pinned[k];
    mz = null;
    Object.assign(choice, { minutes: null, refs: null }); // 다음 영상은 다시 고른다
    loadVariant();
  } catch (e) {
    if (e.status === 409 && confirm("이미 만들고 있는 영상이 있어요. 하나 더 시작할까요?")) return make(true);
    toast(e.status === 404 ? "서버가 예전 버전이에요. 서버 창을 닫고 start.bat 을 다시 실행해 주세요" : e.message);
  } finally { refreshReady(); loadJobs(); }
}
$("#btnMake").addEventListener("click", (e) => { ripple(e); make(); });
$("#topic").addEventListener("keydown", (e) => { if (e.key === "Enter" && !missing().length) make(); });

// ── 롱폼 템플릿 링크 (선택) ── 링크의 형식(구성·속도·자막·색감…)을 참고해 만든다 (makeshort 와 같은 방식)
const TPL_KINDS = [
  [/(^|\.)youtube\.com$|(^|\.)youtu\.be$/, "유튜브 영상"], [/(^|\.)vimeo\.com$/, "비메오"], [/(^|\.)tiktok\.com$/, "틱톡"], [/(^|\.)instagram\.com$/, "인스타그램"],
  [/(^|\.)facebook\.com$|(^|\.)fb\.watch$/, "페이스북"], [/(^|\.)canva\.com$/, "캔바 템플릿"], [/(^|\.)capcut\.com$/, "캡컷 템플릿"],
];
function tplKind(url) {
  try {
    const u = new URL(url.trim());
    if (u.protocol !== "https:" || !u.hostname.includes(".")) return null;
    return (TPL_KINDS.find(([re]) => re.test(u.hostname.toLowerCase())) || [, "기타 링크"])[1];
  } catch { return null; }
}
// 링크가 없으면 null, 잘못됐으면 false
function tplValue() {
  const url = $("#tplUrl").value.trim();
  if (!url) return null;
  if (!tplKind(url)) return false;
  const aspects = [...document.querySelectorAll("#tplAspects input:checked")].map((i) => i.value);
  return { url, aspects, strength: $("#tplStrength input:checked")?.value || "close", note: $("#tplNote").value.trim() };
}
function tplRefresh() {
  const url = $("#tplUrl").value.trim(), k = url ? tplKind(url) : null, chip = $("#tplKind");
  chip.textContent = !url ? "링크 없음" : k || "https 주소가 아니에요";
  chip.className = `chip ${!url ? "" : k ? "ok" : "bad"}`;
  $("#tplOn").hidden = !k;
}
$("#tplUrl").addEventListener("input", tplRefresh);
$("#tplAspects").addEventListener("change", (e) => {
  if (!document.querySelector("#tplAspects input:checked")) { e.target.checked = true; toast("하나 이상은 골라 주세요"); }
});

// ── 참고 자료 · 강사 사진 (선택) ── 고르는 즉시 서버에 올려 두고, 만들기를 누르면 목록만 함께 보낸다
const newBatch = () => [...crypto.getRandomValues(new Uint8Array(10))].map((b) => b.toString(36).padStart(2, "0")).join("");
let batch = newBatch(), uploading = 0, seq = 0;
const mats = []; // {id, name, size, kind, file(서버 이름), role, note, state: up|ok|err}
const cast = { front: null, face: null, back: null };
const ROLE_OPTS = [["auto", "자동 판단"], ["use", "영상에 직접 사용"], ["style", "스타일·템플릿 참고"], ["content", "내용 자료"]];
const KIND = (n) => /\.(jpe?g|png|webp|gif|bmp)$/i.test(n) ? "image" : /\.(mp4|mov|webm|mkv|m4v|avi)$/i.test(n) ? "video"
  : /\.(mp3|wav|m4a|aac|ogg|flac)$/i.test(n) ? "audio" : /\.(pdf|txt|md|docx|pptx|xlsx|csv|json|hwpx|hwp|srt)$/i.test(n) ? "doc" : null;
const ICON = { image: "🖼️", video: "🎬", audio: "🎵", doc: "📄" };
const size = (n) => n >= 1 << 30 ? `${(n / (1 << 30)).toFixed(1)}GB` : n >= 1 << 20 ? `${(n / (1 << 20)).toFixed(1)}MB` : `${Math.max(1, n >> 10)}KB`;

function sendFile(file, onProgress) {
  return new Promise((resolve, reject) => {
    const x = new XMLHttpRequest();
    x.open("POST", `api/upload?batch=${batch}&name=${encodeURIComponent(file.name)}`);
    x.setRequestHeader("Content-Type", "application/octet-stream");
    x.setRequestHeader("X-Makelong-Upload", "1");
    x.upload.onprogress = (e) => { if (e.lengthComputable) onProgress(e.loaded / e.total); };
    x.onload = () => {
      let d = {};
      try { d = JSON.parse(x.responseText); } catch { /* 빈 답 */ }
      if (x.status < 300) resolve(d);
      else reject(new Error(x.status === 404 ? "서버가 예전 버전이에요. start.bat 을 다시 실행해 주세요" : d.error || `올리지 못했어요 (${x.status})`));
    };
    x.onerror = () => reject(new Error("올리는 중 연결이 끊겼어요"));
    x.send(file);
  });
}
async function track(p) { uploading++; try { return await p; } finally { uploading--; refreshChips(); } }

function addFiles(list) {
  for (const f of list) {
    const kind = KIND(f.name);
    if (!kind) { toast(`받지 않는 형식이에요: ${f.name}`); continue; }
    if (f.size > 2 * 2 ** 30) { toast(`2GB가 넘어요: ${f.name}`); continue; }
    const m = { id: ++seq, name: f.name, size: f.size, kind, role: "auto", note: "", state: "up" };
    mats.push(m);
    const thumb = kind === "image" ? `style="background-image:url('${URL.createObjectURL(f)}')"` : "";
    $("#matList").insertAdjacentHTML("beforeend", `<li data-id="${m.id}"><span class="ic" ${thumb}>${thumb ? "" : ICON[kind]}</span>
      <div class="nm">${esc(f.name)}<small>${size(f.size)} · 올리는 중</small></div><button type="button" class="x" aria-label="${esc(f.name)} 빼기">×</button>
      <div class="row"><select data-k="role" aria-label="쓰임">${ROLE_OPTS.map(([v, t]) => `<option value="${v}">${t}</option>`).join("")}</select>
      <input data-k="note" maxlength="300" placeholder="이 자료 메모 (선택) — 예: 3장 슬라이드 색감만" aria-label="${esc(f.name)} 메모"></div>
      <div class="bar"><i></i></div></li>`);
    const li = $(`#matList li[data-id="${m.id}"]`);
    track(sendFile(f, (r) => { $(".bar i", li).style.width = `${Math.round(r * 100)}%`; }))
      .then((d) => { m.file = d.file; m.state = "ok"; $(".nm small", li).textContent = `${size(f.size)} · 올림`; $(".bar", li).remove(); })
      .catch((e) => { m.state = "err"; li.classList.add("err"); $(".nm small", li).textContent = e.message; });
  }
  refreshChips();
}
$("#matFiles").addEventListener("change", (e) => { addFiles(e.target.files); e.target.value = ""; });
$("#matDrop").addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); $("#matFiles").click(); } });
function dropZone(el, onFiles) {
  el.addEventListener("dragover", (e) => { e.preventDefault(); el.classList.add("over"); });
  el.addEventListener("dragleave", () => el.classList.remove("over"));
  el.addEventListener("drop", (e) => { e.preventDefault(); el.classList.remove("over"); if (e.dataTransfer.files.length) onFiles(e.dataTransfer.files); });
}
dropZone($("#matDrop"), addFiles);
$("#matList").addEventListener("change", (e) => { const li = e.target.closest("li"), m = mats.find((x) => x.id === +li?.dataset.id); if (m && e.target.dataset.k) m[e.target.dataset.k] = e.target.value; });
$("#matList").addEventListener("input", (e) => { const li = e.target.closest("li"), m = mats.find((x) => x.id === +li?.dataset.id); if (m && e.target.dataset.k === "note") m.note = e.target.value; });
$("#matList").addEventListener("click", (e) => {
  const b = e.target.closest(".x");
  if (!b) return;
  const li = b.closest("li"), k = mats.findIndex((x) => x.id === +li.dataset.id);
  if (k >= 0) mats.splice(k, 1);
  li.remove(); refreshChips();
});
for (const id of ["matLinks", "matBrief"]) { // 창을 닫아도 적어 둔 내용이 남게
  $(`#${id}`).value = localStorage.getItem(id) || "";
  $(`#${id}`).addEventListener("input", () => { localStorage.setItem(id, $(`#${id}`).value); refreshChips(); });
}
// 자료가 없으면 null, 링크가 잘못됐으면 false
function matValue() {
  const lines = $("#matLinks").value.split(/\s*\n\s*/).map((x) => x.trim()).filter(Boolean);
  if (lines.some((u) => !tplKind(u))) return false;
  const files = mats.filter((m) => m.state === "ok").map(({ file, role, note }) => ({ file, role, note: note.trim() }));
  const brief = $("#matBrief").value.trim();
  return files.length || lines.length || brief ? { batch, files, links: lines, brief } : null;
}

// 강사 사진 칸 — 정면 · 얼굴 · 뒷모습
document.querySelectorAll("#castSlots .slot").forEach((el) => {
  const slot = el.dataset.slot, input = $("input", el), pic = $(".pic", el);
  const take = (f) => {
    if (!f || KIND(f.name) !== "image") return toast("사진 파일을 넣어 주세요");
    cast[slot] = null; el.classList.add("on");
    pic.style.backgroundImage = `url('${URL.createObjectURL(f)}')`; pic.textContent = "";
    $("small", el).textContent = "올리는 중…";
    track(sendFile(f, (r) => { $("small", el).textContent = `올리는 중 ${Math.round(r * 100)}%`; }))
      .then((d) => { cast[slot] = d.file; $("small", el).textContent = "올림 · 바꾸려면 다시 누르기"; refreshChips(); })
      .catch((e) => { el.classList.remove("on"); pic.style.backgroundImage = ""; $("small", el).textContent = e.message; });
  };
  input.addEventListener("change", () => { take(input.files[0]); input.value = ""; });
  dropZone(el, (fs) => take(fs[0]));
});
// ── AI 강사 후보 ── 여러 AI 에게 20대 여성 가상 인물을 받아 고른다 (선택 · 체인지)
const SRC_LABEL = { meta: "메타AI", gemini: "제미나이", chatgpt: "ChatGPT", adot: "에이닷올" };
const PERSONA = { anchor: "아나운서", idol: "걸그룹", athlete: "스포츠 선수", racing: "레이싱 모델", medical: "의료인" };
let castMode = localStorage.getItem("castMode") || "ai", castSet = localStorage.getItem("castSet") || "", castData = null, castSig = "", savedData = null, savedSig = "";
// 고른 강사는 "목록:번호" — 지난 목록(보관함)의 강사도 고를 수 있다
let castPick = localStorage.getItem("castPick") || "";
if (castPick && !castPick.includes(":")) castPick = castSet ? `${castSet}:${castPick}` : ""; // 예전 저장 형식
const keyOf = (c) => `${c.set}:${c.id}`;
function setPick(k) { castPick = k; k ? localStorage.setItem("castPick", k) : localStorage.removeItem("castPick"); }
function setCastMode(m) {
  castMode = m; localStorage.setItem("castMode", m);
  document.querySelectorAll(".cast-modes [data-cm]").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.cm === m)));
  $("#castAiBox").hidden = m !== "ai"; $("#castPhotoBox").hidden = m !== "photo";
  refreshChips();
}
document.querySelector(".cast-modes").addEventListener("click", (e) => { const b = e.target.closest("[data-cm]"); if (b) setCastMode(b.dataset.cm); });
const ANIM_SRC = { meta: "메타AI", gemini: "제미나이" };
const animBusy = (c) => c.anim?.status === "making";
const makingAny = (c) => c.status === "queued" || c.status === "making" || animBusy(c);
function candHtml(c, saved) {
  const busy = c.status === "queued" || c.status === "making", sel = keyOf(c) === castPick && c.status === "ok", an = c.anim || {};
  const moving = c.status === "ok" && an.status === "ok", q = `set=${c.set}&id=${c.id}`;
  const img = moving ? `<video src="api/cast/anim?${q}&v=${an.v}" autoplay loop muted playsinline aria-label="${esc(PERSONA[c.persona])} 강사 움직이는 영상"></video>`
    : c.status === "ok" ? `<img src="api/cast/img?${q}&v=${c.v}" alt="${esc(PERSONA[c.persona])} 강사 (${esc(SRC_LABEL[c.source])})" loading="lazy">`
    : `<div class="st">${busy ? (c.status === "making" ? `${esc(SRC_LABEL[c.source])}가 그리는 중…` : "차례를 기다리는 중") : "못 만들었어요"}</div>`;
  const anim = c.status !== "ok" ? "" : `<div class="anim">
      <select data-anim-src aria-label="움직일 AI" ${animBusy(c) ? "disabled" : ""}>
        <option value="gemini" ${an.source !== "meta" ? "selected" : ""}>제미나이 (5초 약 0.35달러)</option>
        <option value="meta" ${an.source === "meta" ? "selected" : ""}>메타AI (ego)</option></select>
      <button type="button" class="btn" data-animate ${animBusy(c) ? "disabled" : ""}>${animBusy(c) ? "움직이는 중…" : moving ? "🎬 다시 움직이기" : "🎬 움직이기"}</button>
      ${an.status === "failed" ? `<div class="err">${esc(an.error)}</div>` : moving && !an.cut ? `<div class="err">배경을 떼지 못해 영상에는 정지 사진으로 나와요</div>` : ""}</div>`;
  const second = saved
    ? `<button type="button" class="btn" data-delete ${makingAny(c) ? "disabled" : ""}>🗑 지우기</button>`
    : `<button type="button" class="btn" data-change ${busy ? "disabled" : ""}>🔄 체인지</button>`;
  return `<div class="cand ${sel ? "sel" : ""} ${busy || animBusy(c) ? "making" : ""}" data-set="${c.set}" data-id="${c.id}">
    <div class="pic">${img}<span class="badge">${esc(SRC_LABEL[c.source])}</span>${sel ? `<span class="ok">선택됨</span>` : ""}${moving ? `<span class="mv">움직임 · ${esc(ANIM_SRC[an.source] || "")}</span>` : animBusy(c) ? `<span class="mv">${esc(ANIM_SRC[an.source] || "")} 움직이는 중</span>` : ""}</div>
    ${saved ? `<div class="who">${esc(PERSONA[c.persona])}${c.created ? ` · ${esc(c.created.slice(5, 10).replace("-", "/"))}` : ""}</div>`
      : `<select data-persona aria-label="직업" ${busy ? "disabled" : ""}>${Object.entries(PERSONA).map(([k, t]) => `<option value="${k}" ${k === c.persona ? "selected" : ""}>${t}</option>`).join("")}</select>`}
    <div class="btns"><button type="button" class="btn ${sel ? "primary" : ""}" data-pick ${c.status === "ok" ? "" : "disabled"}>${sel ? "✓ 선택됨" : "선택"}</button>${second}</div>
    ${anim}
    ${c.error && !saved ? `<div class="err">${esc(c.error)}</div>` : ""}</div>`;
}
const current = () => (castData?.candidates || []).filter((c) => !c.replaced && !c.deleted).map((c) => ({ ...c, set: castData.set }));
const savedList = () => (savedData?.candidates || []).filter((c) => !current().some((x) => keyOf(x) === keyOf(c)));
function renderCands() {
  const list = current(), sv = savedList();
  const sig = JSON.stringify([castPick, list.map((c) => [c.id, c.status, c.v, c.persona, c.error, c.anim])]);
  if (sig !== castSig) { castSig = sig; $("#cands").innerHTML = list.map((c) => candHtml(c, false)).join(""); }
  const sig2 = JSON.stringify([castPick, sv.map((c) => [keyOf(c), c.v, c.anim])]);
  if (sig2 !== savedSig) { // 고르는 중인 칸이 다시 그려져 닫히지 않게 바뀐 것만
    savedSig = sig2;
    $("#castSaved").hidden = !sv.length;
    $("#savedCount").textContent = sv.length ? `${sv.length}명` : "";
    $("#savedCands").innerHTML = sv.map((c) => candHtml(c, true)).join("");
  }
  refreshChips();
}
async function loadCast() {
  clearTimeout(loadCast.t);
  if (castSet) {
    try { castData = await api(`api/cast?set=${castSet}`); }
    catch (e) { if (e.status === 404) { castSet = ""; localStorage.removeItem("castSet"); castData = null; } }
  }
  try { savedData = await api("api/cast/all"); } catch { /* 예전 서버 */ }
  renderCands();
  if ([...current(), ...savedList()].some(makingAny)) loadCast.t = setTimeout(loadCast, 3000);
}
$("#btnCastGen").addEventListener("click", async (e) => {
  const plan = Object.fromEntries([...document.querySelectorAll("#castPlan select")].map((s) => [s.dataset.src, +s.value]));
  if (!Object.values(plan).some(Boolean)) return toast("하나 이상의 AI 에서 후보를 골라 주세요");
  if (current().some((c) => c.status === "queued" || c.status === "making") && !confirm("아직 만드는 후보가 있어요. 새로 만들까요?")) return;
  e.target.disabled = true;
  try {
    castData = await post("api/cast/start", { plan });
    castSet = castData.set; localStorage.setItem("castSet", castSet);
    loadCast(); // 지금 목록은 보관함으로 내려간다 (고른 강사는 그대로)
    toast(`후보 ${castData.candidates.length}명을 만들기 시작했어요 · 지난 강사는 아래 보관함에 있어요`);
  } catch (err) { toast(err.status === 404 ? "서버가 예전 버전이에요. start.bat 을 다시 실행해 주세요" : err.message); }
  finally { e.target.disabled = false; }
});
async function onCand(e) {
  const card = e.target.closest(".cand");
  if (!card) return;
  const set = card.dataset.set, id = card.dataset.id, key = `${set}:${id}`;
  const c = [...current(), ...savedList()].find((x) => keyOf(x) === key) || {};
  if (e.target.closest("[data-pick]")) {
    setPick(castPick === key ? "" : key);
    renderCands();
    if (castPick) toast("이 강사가 영상의 설명자로 나와요");
  } else if (e.target.closest("[data-animate]")) {
    const source = $("[data-anim-src]", card).value;
    if (source === "gemini" && !confirm("제미나이로 5초짜리 움직이는 영상을 만들어요.\n유료예요 (720p 약 0.35달러 · 1~3분). 진행할까요?")) return;
    try {
      await post("api/cast/animate", { set, id, source });
      loadCast();
      toast(`${ANIM_SRC[source]}로 움직이는 영상을 만들기 시작했어요`);
    } catch (err) { toast(err.message === "없는 주소입니다" ? "서버가 예전 버전이에요. start.bat 을 다시 실행해 주세요" : err.message); }
  } else if (e.target.closest("[data-change]")) {
    if (animBusy(c)) return toast("움직이는 영상을 만드는 중이에요");
    try {
      await post("api/cast/change", { set, id, persona: $("[data-persona]", card).value });
      loadCast();
      if (c.status === "ok") toast("새 인물을 만드는 중이에요 · 지금 강사는 아래 보관함에 남아요");
    } catch (err) { toast(err.message); }
  } else if (e.target.closest("[data-delete]")) {
    if (!confirm(`이 강사(${PERSONA[c.persona] || ""})를 보관함에서 지울까요?\n그림과 움직이는 영상 파일도 지워져요.`)) return;
    try {
      await post("api/cast/delete", { set, id });
      if (castPick === key) setPick("");
      loadCast();
    } catch (err) { toast(err.message); }
  }
}
$("#cands").addEventListener("click", onCand);
$("#savedCands").addEventListener("click", onCand);
const pickedCast = () => [...current(), ...savedList()].find((x) => keyOf(x) === castPick && x.status === "ok");

// 사진이 없으면 null, 빠진 게 있으면 false (알려 주고)
function castValue() {
  const opts = () => ({ name: $("#castName").value.trim(), style: $("#castStyle").value, amount: $("#castAmount").value, ai: $("#castAi").checked });
  if (castMode === "ai") {
    const c = pickedCast();
    return c ? { ai_cast: { set: c.set, id: c.id }, ...opts() } : null;
  }
  if (!cast.front && !cast.face && !cast.back) return null;
  const fail = (msg) => { $("#castBox").open = true; toast(msg); return false; };
  if (!cast.front && !cast.face) return fail("강사는 정면이나 얼굴 사진이 꼭 있어야 해요");
  if (!$("#castConsent").checked) { $("#castConsent").focus(); return fail("본인이거나 사용 허락을 받은 인물인지 확인해 주세요"); }
  return { batch, ...cast, ...opts(), consent: true };
}
function refreshChips() {
  const n = mats.filter((m) => m.state !== "err").length + ($("#matLinks").value.trim() ? $("#matLinks").value.trim().split(/\n+/).length : 0);
  $("#matOn").hidden = !(n || $("#matBrief").value.trim());
  $("#matOn").textContent = n ? `${n}개` : "요청";
  const aiPick = castMode === "ai" && !!pickedCast();
  $("#castOn").hidden = !(aiPick || (castMode === "photo" && (cast.front || cast.face || cast.back)));
  $("#castOn").textContent = aiPick ? "AI 강사 선택됨" : "켜짐";
}
function resetInputs() {
  batch = newBatch(); mats.length = 0; $("#matList").innerHTML = "";
  for (const id of ["matLinks", "matBrief"]) { $(`#${id}`).value = ""; localStorage.removeItem(id); }
  for (const k in cast) cast[k] = null;
  document.querySelectorAll("#castSlots .slot").forEach((el) => { el.classList.remove("on"); $(".pic", el).style.backgroundImage = ""; });
  [["front", "머리부터 허리 아래까지"], ["face", "얼굴이 크게 · 밝게"], ["back", "선택 · 칠판 장면용"]].forEach(([k, t]) => { $(`#castSlots [data-slot="${k}"] small`).textContent = t; });
  $("#castConsent").checked = false;
  refreshChips();
}
refreshChips();
setCastMode(castMode);
loadCast();

// ── 메타AI (선택) ── 인스타그램·페이스북·쓰레드 게시물을 메타AI에게 찾게 한다
// 리눅스는 Claude in Chrome(평소 쓰는 크롬), 윈도우는 ego 브라우저로 서버가 묻는다. 실패하면 질문 복사 + 메타AI 열기로.
function copyMetaQuestion(topic) {
  const today = new Date().toLocaleDateString("sv");
  const box = document.createElement("textarea"); // 휴대폰(http)에서는 clipboard API 가 없어 이 방식을 쓴다
  box.value = `${today} 기준으로 웹검색해서, 인스타그램 · 페이스북 · 쓰레드에서 ${topic ? `'${topic}'에 대해 사람들이 올린 게시물` : "지금 한국에서 관심이 오르는 주제의 게시물"}을 최대 10개 찾아줘. 게시물마다 플랫폼, 작성자, 링크, 글에 적힌 사실·주장·반응 요약.`;
  box.style.cssText = "position:fixed;opacity:0";
  document.body.append(box); box.select();
  const ok = document.execCommand("copy");
  box.remove();
  if (!ok) return toast("질문을 복사하지 못했어요. 다시 눌러 주세요");
  window.open("https://www.meta.ai/", "_blank", "noopener");
}
$("#btnMeta").addEventListener("click", async () => {
  const btn = $("#btnMeta"), topic = $("#topic").value.trim();
  if (!topic) return copyMetaQuestion("");
  btn.disabled = true; btn.textContent = "메타AI가 찾는 중… (1~5분)";
  try {
    const d = await post("api/meta", { topic });
    const box = $("#meta");
    box.value = (box.value.trim() ? box.value.trim() + "\n\n" : "") + d.text;
    toast("메타AI가 찾은 게시물을 넣었어요");
  } catch (e) {
    toast(`자동 검색 실패: ${e.message} — 질문을 복사했으니 메타AI에 붙여넣어 주세요`);
    copyMetaQuestion(topic);
  } finally {
    btn.disabled = false; btn.textContent = "메타AI에게 묻기";
  }
});

// ── 스타일 고르기 ── 예시를 보고 고른 뒤에 만들기 버튼이 켜진다 (길이 · 참조 영상 · 모션그래픽은 필수)
const choice = { minutes: null, refs: null }; // 모션그래픽 · 나머지는 pinned 에 (고르지 않은 것은 next 의 추천값)
let catalog = null;
const LENGTHS = [
  [3, "핵심만 빠르게", "뉴스 한 꼭지 · 오늘의 이슈 요약"],
  [5, "한 주제 깔끔 정리", "‘전기차 배터리, 왜 불이 날까?’"],
  [8, "챕터 3개 · 원인→사례→전망", "‘구독 경제의 함정’ 3챕터"],
  [12, "깊이 있는 다큐", "한 산업의 흥망 · 인물 이야기"],
  [15, "강의 · 완전 정복", "‘엑셀 함수 15가지’ 같은 실습 강의"],
];
const REFS = [
  ["auto", "🤖 자동으로 찾기", "주제로 조회수 높은 롱폼 1~2개를 골라 <b>구성</b>만 배워요", "예: ‘집값’ → 조회수 상위 경제 롱폼"],
  ["pick", "👆 직접 고르기", "후보를 찾아 보거나 링크를 넣어 3개까지 골라요", "좋아하는 채널의 영상 구성을 따르고 싶을 때"],
  ["none", "✏️ 참조 없이", "다른 영상을 보지 않고 웹 자료로 새로 구성해요", "남과 다른 구성을 원할 때 · 더 빨라요"],
];
// ── MotionZip 에서 고르기 ── MotionZip 창을 열고, 거기서 「이걸로 선택」을 누르면 링크가 여기로 돌아온다
let mz = null; // {url, title, cat, prompt, image} 또는 {auto: true, count}
const mzCard = () => radio("motionzip", "pick", !!mz && !mz.auto, mz && !mz.auto
  ? `<div class="mz">${mz.image ? `<img src="${esc(`${MZ_BASE}/${mz.image}`)}" alt="">` : `<div class="ph" aria-hidden="true">🎞️</div>`}<div><b>MotionZip · ${esc(mz.title)}</b><i>${esc(mz.cat)}</i><span class="pr">${esc(mz.prompt)}</span><small>다시 누르면 다른 것을 고를 수 있어요</small></div></div>`
  : `<div class="mz"><div class="ph" aria-hidden="true">🎞️</div><div><b>MotionZip에서 고르기</b><span>MotionZip이 열려요. 마음에 드는 모션그래픽에서 <strong>이걸로 선택</strong>을 누르면 그 링크를 참조해 만들어요.</span><i>색 · 글자 움직임 · 장면 전환 · 배경 효과를 맞춰요</i></div></div>`, "wide mz-card")
  + radio("motionzip", "auto", !!mz?.auto, `<div class="mz"><div class="ph" aria-hidden="true">🤖</div><div><b>MotionZip 자동 선정</b><span>대본을 쓴 뒤 MotionZip ${mz?.auto ? `${mz.count}개를` : "목록을"} 모두 읽고, 내용에 맞는 모션을 장면마다 알아서 골라요.</span><i>고른 것과 이유는 작업 과정 설명에 나와요</i></div></div>`, "wide mz-card");
async function autoMotionZip() {
  try {
    mz = await api("api/motionzip?auto=1");
    delete pinned.motion;
    renderPicks();
    $('#pkMotion [data-v="auto"]').focus();
  } catch (e) { toast(e.status === 404 ? "서버가 예전 버전이에요. 서버를 다시 켜 주세요" : e.message); }
}
function openMotionZip() {
  const w = window.open(`${MZ_BASE}/?pick=makelong&back=${encodeURIComponent(location.origin + location.pathname)}`, "motionzip");
  if (w) w.focus(); else toast("팝업이 막혔어요. 이 사이트의 팝업을 허용해 주세요");
}
async function setMotionZip(url) {
  try {
    mz = await api(`api/motionzip?url=${encodeURIComponent(url)}`);
    delete pinned.motion;
    $("#mzUrl").value = "";
    renderPicks();
    $("#pkMotion").scrollIntoView({ behavior: REDUCED ? "auto" : "smooth", block: "nearest" });
    toast(`이 모션그래픽을 참조해서 만들어요: ${mz.title}`);
  } catch (e) { toast(e.status === 404 ? "서버가 예전 버전이에요. 서버를 다시 켜 주세요" : e.message); }
}
window.addEventListener("message", (e) => {
  if (e.origin !== MZ_BASE || e.data?.type !== "motionzip-pick" || typeof e.data.url !== "string") return;
  e.source?.postMessage({ type: "motionzip-ok" }, e.origin); // 받았으니 그 창은 닫아도 된다
  setMotionZip(e.data.url);
});
$("#mzForm").addEventListener("submit", (e) => { e.preventDefault(); const u = $("#mzUrl").value.trim(); if (u) setMotionZip(u); else openMotionZip(); });
const MG_SAMPLE = ["AI가 바꾼", "일자리 3가지"];
const radio = (k, id, on, html, extra = "") => `<button type="button" class="pk ${on ? "on" : ""} ${extra}" role="radio" aria-checked="${on}" data-k="${k}" data-v="${esc(String(id))}">${html}</button>`;
const rec = (k, id) => !pinned[k] && next && next[k] === id ? `<span class="rec-tag">추천</span>` : "";

function renderPicks() {
  if (!catalog || !next) return;
  // 길이 — 내 대본이면 대본이 정한다
  if (mode === "script") {
    const n = scriptText().length;
    $("#pkMinutes").innerHTML = radio("minutes", "auto", true, `<b>📜 대본 길이 그대로</b><small>${n ? `${n.toLocaleString()}자 · 약 ${clock(Math.round(n / 370 * 60))}` : "대본을 넣으면 길이를 알려 드려요"}</small><i>문장을 늘리거나 줄이지 않아요</i>`, "wide");
  } else {
    $("#pkMinutes").innerHTML = LENGTHS.map(([m, what, ex]) => radio("minutes", m, choice.minutes === m,
      `<b>${m}분</b><small>약 ${(m * 370).toLocaleString()}자 · 장면 ${m * 5}개쯤</small><span>${what}</span><i>예: ${ex}</i>`)).join("");
  }
  $("#pkRefs").innerHTML = REFS.map(([id, t, d, ex]) => radio("refs", id, choice.refs === id, `<b>${t}</b><span>${d}</span><i>${ex}</i>`)).join("");
  $("#refBox").hidden = choice.refs !== "pick";
  const mv = pinned.motion;
  $("#pkMotion").innerHTML = mzCard() + Object.entries(catalog.motion).map(([id, o]) => radio("motion", id, mv === id,
    `<div class="mg mg-${id}" style="--a:${o.palette[0]};--b:${o.palette[1]}" aria-hidden="true"><span>${MG_SAMPLE[0]}</span><strong>${MG_SAMPLE[1]}</strong><em></em></div>
     <b>${esc(o.label)}${rec("motion", id)}</b><span>${esc(o.desc)}</span><i>어울림: ${esc(o.example || "")}</i>`, "mg-card")).join("");
  const cur = (k) => pinned[k] || next[k];
  $("#pkAngle").innerHTML = Object.entries(catalog.angle).map(([id, o]) => radio("angle", id, cur("angle") === id,
    `<b>${esc(o.label)}${rec("angle", id)}</b><i>“${esc(o.example || "")}”</i><span>${esc(o.guide)}</span>`)).join("");
  $("#pkMusic").innerHTML = Object.entries(catalog.music).map(([id, o]) => radio("music", id, cur("music") === id,
    `<b>${esc(o.label)}${rec("music", id)}</b><span>${esc(o.desc)}</span><i>어울림: ${esc(o.example || "")}</i>`)).join("");
  $("#pkVoice").innerHTML = Object.entries(catalog.voice).map(([id, o]) => radio("voice", id, cur("voice") === id,
    `<b>${esc(o.label)}${rec("voice", id)}</b><i>“${esc(o.example || "")}”</i>`)).join("");
  $("#pkRoute").innerHTML = Object.entries(catalog.route).map(([id, o]) => radio("route", id, cur("route") === id,
    `<b>${esc(o.label)}${rec("route", id)}</b><div class="ratio" aria-label="그래픽 ${o.graphic}% · 실사 ${100 - o.graphic}%"><s style="width:${o.graphic}%"></s></div>
     <small>그래픽 ${o.graphic}% · 실사 ${100 - o.graphic}%</small><i>어울림: ${esc(o.example || "")}</i>`)).join("");
  refreshReady();
}

function missing() {
  const need = [];
  if (mode !== "script" && !choice.minutes) need.push("제작 길이");
  if (mode !== "script" && !choice.refs) need.push("참조 영상");
  else if (mode !== "script" && choice.refs === "pick" && !picked().length) need.push("참조할 영상(하나 이상)");
  if (!pinned.motion && !mz) need.push("모션그래픽");
  if (mode === "script" && scriptText().length < 100) need.push("대본(100자 이상)");
  return need;
}
function refreshReady() {
  voicePick.refresh();
  const need = missing(), btn = $("#btnMake");
  btn.disabled = need.length > 0;
  $("#pickHint").textContent = need.length ? `${need.join(" · ")}을(를) 고르면 만들 수 있어요` : "준비됐어요. 눌러서 시작하세요";
  const total = mode === "script" ? 1 : 3;
  $("#pickState").textContent = `필수 ${total - need.filter((x) => !x.startsWith("참조할") && !x.startsWith("대본")).length}/${total}`;
  $("#pickState").className = `chip ${need.length ? "" : "ok"}`;
}

async function loadVariant() {
  const d = await api(`api/variants?${new URLSearchParams(pinned)}`);
  next = d.next; catalog = d.catalog;
  $("#vNum").textContent = `v${next.version}`;
  renderPicks();
}
$("#variant").addEventListener("click", (e) => {
  const b = e.target.closest(".pk[data-k]");
  if (!b) return;
  const { k, v } = b.dataset;
  if (k === "motionzip") return v === "auto" ? autoMotionZip() : openMotionZip();
  if (k === "motion") mz = null; // 둘 중 하나만
  if (k === "minutes") { if (v !== "auto") choice.minutes = +v; }
  else if (k === "refs") {
    choice.refs = v;
    if (v === "pick") { $("#refBox").hidden = false; $("#refBox").open = true; }
  } else pinned[k] = v;
  renderPicks();
  $(`#variant .pk[data-k="${k}"][data-v="${CSS.escape(v)}"]`)?.focus(); // 다시 그려도 포커스 유지
  if (k === "refs" && v === "pick") $("#refBox").scrollIntoView({ behavior: REDUCED ? "auto" : "smooth", block: "nearest" });
});
// 라디오 그룹 화살표 키
$("#variant").addEventListener("keydown", (e) => {
  const b = e.target.closest(".pk[data-k]");
  if (!b || !["ArrowRight", "ArrowLeft", "ArrowDown", "ArrowUp"].includes(e.key)) return;
  const all = [...b.parentElement.querySelectorAll(".pk")], i = all.indexOf(b), d = /Right|Down/.test(e.key) ? 1 : -1;
  e.preventDefault();
  all[(i + d + all.length) % all.length].focus();
});
$("#btnRoll").addEventListener("click", (e) => {
  e.preventDefault(); e.stopPropagation(); // summary 를 접지 않게
  for (const k of ["angle", "music", "voice", "route"]) delete pinned[k];
  loadVariant();
});

// ── 참조 영상 (선택) ──
const refCard = (r, checked) => `<label class="ref">
  <input type="checkbox" value="${esc(r.url)}" ${checked ? "checked" : ""} aria-label="${esc(r.title)} 참조">
  <div class="pic"><img src="${esc(r.thumb)}" alt="" loading="lazy">${r.length ? `<span class="dur">${esc(r.length)}</span>` : ""}</div>
  <div class="txt"><b>${r.views ? `조회수 ${r.views.toLocaleString()}회` : "직접 넣은 링크"}</b><div class="ttl">${esc(r.title)}</div>
  <div class="meta"><span>${esc(r.channel || "")}</span><a href="${esc(r.url)}" target="_blank" rel="noopener">유튜브에서 보기</a></div></div></label>`;
$("#btnRefs").addEventListener("click", async () => {
  const topic = $("#topic").value.trim(), btn = $("#btnRefs");
  if (!topic) { $("#topic").focus(); return toast("먼저 주제를 적어 주세요"); }
  btn.disabled = true; btn.textContent = "제미나이가 찾는 중…";
  try {
    const r = await post("api/refs", { topic });
    $("#refs").innerHTML = r.refs.map((x, i) => refCard(x, i === 0)).join("");
    $("#refNote").textContent = `조회수 순 · 3개까지 고를 수 있어요${r.note ? ` · ${r.note}` : ""}`;
    refreshReady();
  } catch (err) { toast(err.message); }
  finally { btn.disabled = false; btn.textContent = "참조 영상 찾기"; }
});
$("#refs").addEventListener("change", (e) => { if (picked().length > 3) { e.target.checked = false; toast("참조 영상은 3개까지 고를 수 있어요"); } refreshReady(); });
$("#addForm").addEventListener("submit", (e) => {
  e.preventDefault();
  const url = $("#addUrl").value.trim(), id = url.match(/(?:v=|youtu\.be\/|live\/|shorts\/)([\w-]{11})/)?.[1];
  if (!id) return toast("유튜브 영상 주소를 넣어 주세요");
  $("#refs").insertAdjacentHTML("beforeend", refCard({ url: `https://www.youtube.com/watch?v=${id}`, title: url, thumb: `https://i.ytimg.com/vi/${id}/mqdefault.jpg` }, picked().length < 3));
  $("#addUrl").value = "";
  refreshReady();
});

// ── 진행 상황 ── 준비와 렌더를 하나의 막대로 보여 준다
const FLOW = [...STEPS.slice(0, -1), "voice", "rendering", "done"];
function jobHtml(j, all) {
  const at = j.kind === "render" && j.status === "queued" ? FLOW.indexOf("voice") : j.status === "ready" ? FLOW.indexOf("footage") + 1 : FLOW.indexOf(j.status);
  const wait = j.status === "ready" && !j.auto, bad = j.stale || j.status === "failed";
  const sub = j.stale ? (j.kind === "render" ? "서버가 꺼지면서 멈췄어요" : "에이전트가 멈췄어요. Paseo 앱에서 확인해 주세요")
    : wait ? "준비 완료. 장면을 확인하고 영상 생성을 눌러 주세요" : j.status === "ready" ? "준비 완료. 곧 영상을 만들어요" : LABEL[j.status];
  const note = j.progress || (j.log || []).at(-1) || "";
  const btn = j.slug && (wait || (j.kind === "render" && bad))
    ? `<span class="go" style="margin:0"><a class="btn" href="video.html?slug=${encodeURIComponent(j.slug)}">살펴보기</a><button class="btn primary" data-render="${esc(j.slug)}">영상 생성</button></span>` : cancelBtn(j);
  return `<div class="job ${bad ? "failed" : wait ? "done" : "active"}"><span class="pulse"></span><div><div class="t">${esc(j.topic || (j.mode === "script" ? "내 대본으로 만드는 중" : "주제 자동 선정 중"))}${j.template ? `<a class="chip ok" href="${esc(j.template.url)}" target="_blank" rel="noopener">🎞️ 템플릿 · ${esc(j.template.kind_label)}</a>` : ""}${j.motionzip?.auto ? mzLinks(j.motionzip) || `<span class="chip ok">🤖 MotionZip 자동 선정</span>` : j.motionzip ? `<a class="chip ok" href="${esc(j.motionzip.url)}" target="_blank" rel="noopener">🎨 MotionZip · ${esc(j.motionzip.title)}</a>` : ""}${j.materials ? `<span class="chip ok">📎 자료 ${j.materials.files + j.materials.links}${j.materials.brief ? " · 요청" : ""}</span>` : ""}${j.presenter ? `<span class="chip ok">🎓 ${j.presenter.virtual ? "AI 강사" : "강사"}${j.presenter.name ? ` · ${esc(j.presenter.name)}` : ""}</span>` : ""}</div>
    <div class="s">${esc(sub)}${note ? ` · ${esc(note)}` : ""}</div><div class="steps-bar">${FLOW.slice(1).map((_, i) => `<i class="${i < at ? "on" : ""}"></i>`).join("")}</div></div>${btn}${howHtml(howJoin(j, all), Math.max(0, at - 1))}</div>`;
}

async function loadJobs() {
  clearTimeout(loadJobs.t);
  let wait = 15000;
  try {
    const jobs = (await api("api/jobs")).jobs.filter((j) => !/^(board|shotlist)/.test(j.kind || "")); // 장면 보드 작업은 board.html 에서
    const latest = new Map(); // 같은 영상은 가장 최근 작업만
    for (const j of jobs) { const k = j.slug || j.id; if (!latest.has(k)) latest.set(k, j); }
    const show = [...latest.values()].filter((j) => j.status !== "done" && (isActive(j) || j.status === "ready" || Date.now() - new Date(j.updated || j.created) < 864e5));
    const html = show.map((j) => jobHtml(j, jobs)).join("");
    if (html !== loadJobs.html) $("#jobs").innerHTML = loadJobs.html = html; // 바뀐 것이 있을 때만 다시 그린다 (읽는 중에 흔들리지 않게)
    const busy = jobs.some(isActive);
    if (busy) wait = 4000;
    $("#btnMake").classList.toggle("busy", busy);
    $("#makeHint").textContent = busy ? "만드는 중이에요. 이 창을 닫아도 계속됩니다." : "완성까지 30분쯤 걸려요.";
    if (before && jobs.some((j) => j.status === "done" && before.get(j.id) && before.get(j.id) !== "done")) { toast("영상이 완성됐어요!"); loadVideos(); }
    before = new Map(jobs.map((j) => [j.id, j.status]));
  } catch { $("#makeHint").textContent = "서버에 연결하지 못했어요. start.bat 을 실행해 주세요."; }
  loadJobs.t = setTimeout(loadJobs, wait);
}
$("#jobs").addEventListener("click", async (e) => {
  const b = e.target.closest("[data-render]");
  if (b) { b.disabled = true; await startRender(b.dataset.render); loadJobs(); }
  const c = e.target.closest("[data-cancel]");
  if (c && await cancelJob(c.dataset.cancel, c)) loadJobs();
});

async function loadVideos() {
  const { videos } = await api("api/videos");
  $("#count").textContent = videos.length ? `${videos.length}편` : "";
  $("#grid").innerHTML = videos.map((v) => `<a class="card" href="video.html?slug=${encodeURIComponent(v.slug)}">
    <div class="thumb">${v.thumb ? `<img src="${esc(v.thumb)}" alt="" loading="lazy">` : ""}${v.duration ? `<span class="dur">${clock(v.duration)}</span>` : ""}</div>
    <div class="body"><h3>${esc(v.title)}</h3><div class="meta"><span class="chip ${v.video ? "ok" : ""}">${v.video ? "완성" : "영상 생성 전"}</span><span>${esc(v.date)}</span></div></div></a>`).join("")
    || `<div class="empty">아직 완성된 롱폼이 없어요. 위의 <b>롱폼 만들기</b>를 눌러 보세요.</div>`;
  const top = videos.find((v) => v.video);
  if (top) $("#heroScreen").innerHTML = REDUCED ? `<img src="${esc(top.thumb)}" alt="${esc(top.title)}">`
    : `<video src="${esc(top.video)}" poster="${esc(top.thumb)}" muted autoplay loop playsinline aria-label="${esc(top.title)}"></video>`;
}
loadVideos().catch(() => {});
loadVariant().catch(() => {}).then(() => { // MotionZip 창이 이 창을 못 찾으면 주소 뒤에 붙여 돌아온다
  const m = location.hash.match(/^#mz=(.+)/);
  if (!m) return;
  history.replaceState(null, "", location.pathname);
  try { setMotionZip(decodeURIComponent(m[1])); } catch { /* 깨진 주소 */ }
});
loadJobs();
