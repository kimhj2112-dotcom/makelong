// 메인: 주제 → 참조 영상 5개 → 생성 버전 → 준비 → (알림) → 영상 생성
const KINDS = [["angle", "이야기 형식"], ["motion", "모션그래픽"], ["music", "배경음악"], ["voice", "목소리"], ["route", "영상 재료"]];
const pinned = {};
let next = null, before = null;

const refCard = (r, checked) => `<label class="ref">
  <input type="checkbox" value="${esc(r.url)}" ${checked ? "checked" : ""} aria-label="${esc(r.title)} 참조">
  <div class="pic"><img src="${esc(r.thumb)}" alt="" loading="lazy">${r.length ? `<span class="dur">${esc(r.length)}</span>` : ""}</div>
  <div class="txt"><b>${r.views ? `조회수 ${r.views.toLocaleString()}회` : "직접 넣은 링크"}</b><div class="ttl">${esc(r.title)}</div>
  <div class="meta"><span>${esc(r.channel || "")}</span><a href="${esc(r.url)}" target="_blank" rel="noopener">유튜브에서 보기</a></div></div></label>`;

$("#topicForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const btn = $("#btnRefs");
  btn.disabled = true; btn.textContent = "제미나이가 찾는 중…";
  try {
    const r = await post("api/refs", { topic: $("#topic").value.trim() });
    $("#refs").innerHTML = r.refs.map((x, i) => refCard(x, i === 0)).join("");
    $("#refNote").textContent = `조회수 순 · 3개까지${r.note ? ` · ${r.note}` : ""}`;
    $("#refStep").hidden = $("#optStep").hidden = false;
    await loadVariant();
    $("#refStep").scrollIntoView({ behavior: REDUCED ? "auto" : "smooth" });
  } catch (err) { toast(err.message); }
  finally { btn.disabled = false; btn.textContent = "참조 영상 찾기"; }
});

const picked = () => [...document.querySelectorAll("#refs input:checked")].map((i) => i.value);
$("#refs").addEventListener("change", (e) => { if (picked().length > 3) { e.target.checked = false; toast("참조 영상은 3개까지 고를 수 있어요"); } });

$("#addForm").addEventListener("submit", (e) => {
  e.preventDefault();
  const url = $("#addUrl").value.trim(), id = url.match(/(?:v=|youtu\.be\/|live\/|shorts\/)([\w-]{11})/)?.[1];
  if (!id) return toast("유튜브 영상 주소를 넣어 주세요");
  $("#refs").insertAdjacentHTML("beforeend", refCard({ url: `https://www.youtube.com/watch?v=${id}`, title: url, thumb: `https://i.ytimg.com/vi/${id}/mqdefault.jpg` }, picked().length < 3));
  $("#addUrl").value = "";
});

async function loadVariant() {
  const d = await api(`api/variants?${new URLSearchParams(pinned)}`);
  next = d.next;
  $("#vNum").textContent = `v${next.version}`;
  $("#vGrid").innerHTML = KINDS.map(([k, label], i) => `<label class="v-item ${pinned[k] ? "pinned" : ""}" style="--i:${i}"><small>${label}${pinned[k] ? " · 고정" : ""}</small>
    <select data-k="${k}">${Object.entries(d.catalog[k]).map(([id, o]) => `<option value="${id}" ${id === next[k] ? "selected" : ""}>${esc(o.label)}</option>`).join("")}</select></label>`).join("");
}
$("#vGrid").addEventListener("change", (e) => { pinned[e.target.dataset.k] = e.target.value; loadVariant(); });
$("#btnRoll").addEventListener("click", loadVariant);

async function prepare(force = false) {
  const refs = picked();
  if (!refs.length) return toast("참조 영상을 하나 이상 골라 주세요");
  if ("Notification" in window && Notification.permission === "default") Notification.requestPermission();
  const btn = $("#btnPrepare"); btn.disabled = true;
  try {
    await post("api/prepare", { topic: $("#topic").value.trim(), refs, minutes: +$("#minutes").value, eleven: $("#eleven").checked, force,
      variant: Object.fromEntries(KINDS.map(([k]) => [k, next[k]])) });
    $("#refStep").hidden = $("#optStep").hidden = true;
    scrollTo({ top: 0 });
    toast("준비를 시작했어요. 끝나면 알려 드릴게요");
  } catch (e) {
    if (e.status === 409 && confirm("이미 준비 중인 영상이 있어요. 하나 더 시작할까요?")) return prepare(true);
    toast(e.message);
  } finally { btn.disabled = false; loadJobs(); }
}
$("#btnPrepare").addEventListener("click", () => prepare());

function jobHtml(j) {
  const steps = j.kind === "render" ? RENDER_STEPS : STEPS, at = steps.indexOf(j.status);
  const cls = j.stale || j.status === "failed" ? "failed" : j.status === "ready" ? "done" : "active";
  const note = j.progress || (j.log || []).at(-1) || "";
  const sub = j.stale ? (j.kind === "render" ? "서버가 꺼지면서 멈췄어요. 다시 영상 생성을 눌러 주세요" : "에이전트가 멈췄어요. Paseo 앱에서 확인해 주세요") : LABEL[j.status];
  const btn = j.slug && (j.status === "ready" || (j.kind === "render" && cls === "failed"))
    ? `<span class="go" style="margin:0"><a class="btn" href="video.html?slug=${encodeURIComponent(j.slug)}">살펴보기</a><button class="btn primary" data-render="${esc(j.slug)}">영상 생성</button></span>` : "";
  return `<div class="job ${cls}"><span class="pulse"></span><div><div class="t">${esc(j.topic || "")}</div>
    <div class="s">${esc(sub)}${note ? ` · ${esc(note)}` : ""}</div><div class="steps-bar">${steps.slice(1).map((_, i) => `<i class="${i < at ? "on" : ""}"></i>`).join("")}</div></div>${btn}</div>`;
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
    if (jobs.some(isActive)) wait = 4000;
    const now = new Map(jobs.map((j) => [j.id, j.status]));
    if (before) for (const j of jobs) if (before.has(j.id) && before.get(j.id) !== j.status) {
      const href = `video.html?slug=${encodeURIComponent(j.slug || "")}`;
      if (j.status === "ready") { notify("영상 준비가 끝났어요", `${j.topic} · 영상 생성을 눌러 주세요`, href); loadVideos(); }
      if (j.status === "done") { notify("영상이 완성됐어요", j.topic, href); loadVideos(); }
    }
    before = now;
  } catch { $("#jobs").innerHTML = `<div class="empty">서버에 연결하지 못했어요. start.bat 을 실행해 주세요.</div>`; }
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
    || `<div class="empty">아직 만든 영상이 없어요. 위에 주제를 적고 참조 영상을 찾아 보세요.</div>`;
}
loadVideos().catch(() => {});
loadJobs();
