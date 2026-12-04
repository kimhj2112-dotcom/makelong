// 메인: 버튼 한 번 → 주제 · 대본 · 그래픽 · 영상 · 노래 · 렌더까지
const KINDS = [["angle", "이야기 형식"], ["motion", "모션그래픽"], ["music", "배경음악"], ["voice", "목소리"], ["route", "영상 재료"]];
const pinned = {};
let next = null, before = null;

// ── 만들기 ──
const picked = () => [...document.querySelectorAll("#refs input:checked")].map((i) => i.value);

async function make(force = false) {
  const btn = $("#btnMake"); btn.disabled = true;
  try {
    const j = await post("api/make", { topic: $("#topic").value.trim(), refs: picked(), minutes: +$("#minutes").value, eleven: $("#eleven").checked,
      review: $("#review").checked, force, variant: next ? Object.fromEntries(KINDS.map(([k]) => [k, next[k]])) : {} });
    toast(`v${j.variant.version} 시작 · ${j.variant_labels.angle} · ${j.variant_labels.motion}`);
    $("#refs").innerHTML = ""; $("#refBox").open = false;
    for (const k in pinned) delete pinned[k];
    loadVariant();
  } catch (e) {
    if (e.status === 409 && confirm("이미 만들고 있는 영상이 있어요. 하나 더 시작할까요?")) return make(true);
    toast(e.status === 404 ? "서버가 예전 버전이에요. 서버 창을 닫고 start.bat 을 다시 실행해 주세요" : e.message);
  } finally { btn.disabled = false; loadJobs(); }
}
$("#btnMake").addEventListener("click", (e) => { ripple(e); make(); });
$("#topic").addEventListener("keydown", (e) => { if (e.key === "Enter") make(); });

// ── 생성 버전 ──
async function loadVariant() {
  const d = await api(`api/variants?${new URLSearchParams(pinned)}`);
  next = d.next;
  $("#vNum").textContent = `v${next.version}`;
  $("#vGrid").innerHTML = KINDS.map(([k, label], i) => `<label class="v-item ${pinned[k] ? "pinned" : ""}" style="--i:${i}"><small>${label}${pinned[k] ? " · 고정" : ""}</small>
    <select data-k="${k}">${Object.entries(d.catalog[k]).map(([id, o]) => `<option value="${id}" ${id === next[k] ? "selected" : ""}>${esc(o.label)}</option>`).join("")}</select></label>`).join("");
}
$("#vGrid").addEventListener("change", (e) => { pinned[e.target.dataset.k] = e.target.value; loadVariant(); });
$("#btnRoll").addEventListener("click", loadVariant);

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
  } catch (err) { toast(err.message); }
  finally { btn.disabled = false; btn.textContent = "참조 영상 찾기"; }
});
$("#refs").addEventListener("change", (e) => { if (picked().length > 3) { e.target.checked = false; toast("참조 영상은 3개까지 고를 수 있어요"); } });
$("#addForm").addEventListener("submit", (e) => {
  e.preventDefault();
  const url = $("#addUrl").value.trim(), id = url.match(/(?:v=|youtu\.be\/|live\/|shorts\/)([\w-]{11})/)?.[1];
  if (!id) return toast("유튜브 영상 주소를 넣어 주세요");
  $("#refs").insertAdjacentHTML("beforeend", refCard({ url: `https://www.youtube.com/watch?v=${id}`, title: url, thumb: `https://i.ytimg.com/vi/${id}/mqdefault.jpg` }, picked().length < 3));
  $("#addUrl").value = "";
});

// ── 진행 상황 ── 준비와 렌더를 하나의 막대로 보여 준다
const FLOW = [...STEPS.slice(0, -1), "voice", "rendering", "done"];
function jobHtml(j) {
  const at = j.kind === "render" && j.status === "queued" ? FLOW.indexOf("voice") : j.status === "ready" ? FLOW.indexOf("footage") + 1 : FLOW.indexOf(j.status);
  const wait = j.status === "ready" && !j.auto, bad = j.stale || j.status === "failed";
  const sub = j.stale ? (j.kind === "render" ? "서버가 꺼지면서 멈췄어요" : "에이전트가 멈췄어요. Paseo 앱에서 확인해 주세요")
    : wait ? "준비 완료. 장면을 확인하고 영상 생성을 눌러 주세요" : j.status === "ready" ? "준비 완료. 곧 영상을 만들어요" : LABEL[j.status];
  const note = j.progress || (j.log || []).at(-1) || "";
  const btn = j.slug && (wait || (j.kind === "render" && bad))
    ? `<span class="go" style="margin:0"><a class="btn" href="video.html?slug=${encodeURIComponent(j.slug)}">살펴보기</a><button class="btn primary" data-render="${esc(j.slug)}">영상 생성</button></span>` : "";
  return `<div class="job ${bad ? "failed" : wait ? "done" : "active"}"><span class="pulse"></span><div><div class="t">${esc(j.topic || "주제 자동 선정 중")}</div>
    <div class="s">${esc(sub)}${note ? ` · ${esc(note)}` : ""}</div><div class="steps-bar">${FLOW.slice(1).map((_, i) => `<i class="${i < at ? "on" : ""}"></i>`).join("")}</div></div>${btn}</div>`;
}

async function loadJobs() {
  clearTimeout(loadJobs.t);
  let wait = 15000;
  try {
    const { jobs } = await api("api/jobs");
    const latest = new Map(); // 같은 영상은 가장 최근 작업만
    for (const j of jobs) { const k = j.slug || j.id; if (!latest.has(k)) latest.set(k, j); }
    const show = [...latest.values()].filter((j) => j.status !== "done" && (isActive(j) || j.status === "ready" || Date.now() - new Date(j.updated || j.created) < 864e5));
    $("#jobs").innerHTML = show.map(jobHtml).join("");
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
loadVariant().catch(() => {});
loadJobs();
