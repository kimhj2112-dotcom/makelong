// 상세: 준비된 장면 확인 → 영상 생성 → 재생
const slug = new URLSearchParams(location.search).get("slug") || "";
const base = `videos/${encodeURIComponent(slug)}/`;
let last = null;
// 2026-12-04 공식 페이지에서 확인한 것 위주. 수익 창출 전에는 각 앱의 약관을 다시 본다
const MUSIC_APPS = [
  ["Google Flow Music", "https://www.flowmusic.app/", "보컬 있는 노래를 AI로 제작, 다운로드 무제한. 상업 이용 조건은 확인 필요"],
  ["유튜브 오디오 라이브러리", "https://studio.youtube.com/", "만들어진 곡을 골라 mp3로 받기. 수익 창출 영상에 사용 가능"],
  ["BandLab", "https://www.bandlab.com", "직접 작곡하고 녹음하는 무료 온라인 스튜디오"],
];

async function load() {
  let d;
  try { d = await api(`api/video?slug=${encodeURIComponent(slug)}`); }
  catch (e) { $("#head").innerHTML = `<div class="empty">${esc(e.message)}</div>`; return; }
  const v = d.video, r = v.render || {}, tl = r.timeline || [], bust = `?t=${Date.now()}`;
  document.title = `${v.title} · makelong`;
  $("#head").innerHTML = `<h1>${esc(v.title)}</h1><div class="meta">${Object.values(d.labels).map((x) => `<span class="chip">${esc(x)}</span>`).join("")}
    ${r.duration || v.estimate ? `<span class="chip">${d.final ? "" : "예상 "}${clock(r.duration || v.estimate)}</span>` : ""}</div>`;
  $("#player").innerHTML = d.final ? `<video id="vid" controls preload="metadata" src="${base}final.mp4${bust}" poster="${base}thumb.jpg"></video>` : "";
  $("#actions").innerHTML = `<button class="btn-make" id="btnRender" ${d.problems.length ? "disabled" : ""}>${d.final ? "다시 만들기" : "영상 생성"}</button>
    ${d.final ? `<a class="btn" href="${base}final.mp4" download="${esc(slug)}.mp4">mp4 내려받기</a><a class="btn" href="${base}captions.srt" download>자막 내려받기</a>` : ""}
    <span class="hint" id="prog"></span>${d.problems.length ? `<div class="bad">${d.problems.slice(0, 4).map(esc).join("<br>")}</div>` : ""}`;
  $("#btnRender").onclick = async (e) => { e.target.disabled = true; if (await startRender(slug)) poll(); else e.target.disabled = false; };
  $("#sceneCount").textContent = `${v.scenes.length}개`;
  $("#board").innerHTML = v.scenes.map((s, i) => {
    const name = `s${String(i + 1).padStart(3, "0")}.jpg`;
    return `<button class="shot" data-t="${tl[i]?.start ?? ""}">${d.stills.includes(name) ? `<img src="${base}stills/${name}${bust}" alt="${i + 1}번 장면" loading="lazy">` : `<div class="none"></div>`}
      ${s.section ? `<h3>${esc(s.section)}</h3>` : ""}<p>${esc(s.narration)}</p></button>`;
  }).join("");
  const link = (u, t) => /^https?:\/\//.test(u || "") ? `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(t || u)}</a>` : esc(t || u || "");
  const row = (k, x) => x ? `<dt>${k}</dt><dd class="sources">${x}</dd>` : "";
  const clips = v.scenes.flatMap((s) => s.footage?.clips || []);
  $("#info").innerHTML = `<h4>제작 기록</h4><dl class="kv">
    ${row("참조 영상", (v.refs || []).map((x) => `${link(x.url)}${x.learned ? `<br>${esc(x.learned)}` : ""}`).join("<br>"))}
    ${row("바꾼 그래픽", (v.ref_graphics || []).map((g) => `${esc(g.original)} → ${esc(g.ours)}`).join("<br>"))}
    ${row("챕터", r.chapters ? `<pre class="chap">${esc(r.chapters.join("\n"))}</pre>` : "")}
    ${row("설명", esc(v.description || ""))}${row("해시태그", esc((v.hashtags || []).join(" ")))}
    ${row("출처", (v.sources || []).map((x) => link(x.url, x.title)).join("<br>"))}
    ${row("Pexels 영상", clips.map((c) => link(c.source, c.id)).join(", "))}
    ${row("노래", v.song ? `${esc(v.song.title)}${(v.song.files || []).map((f) => `<br>드라이브 music 폴더: ${esc(f)}`).join("")}${[v.song.gemini, ...(v.song.urls || [])].filter(Boolean).map((u) => `<br>${link(u)}`).join("")}` : "")}
    ${row("다른 무료 음악 앱", MUSIC_APPS.map(([n, u, d]) => `${link(u, n)} · ${esc(d)}`).join("<br>"))}
    ${row("메모", (v.notes || []).map(esc).join("<br>"))}</dl>`;
  const vid = $("#vid");
  if (vid) vid.ontimeupdate = () => document.querySelectorAll(".shot").forEach((b, i) => b.classList.toggle("now", !!tl[i] && vid.currentTime >= tl[i].start && vid.currentTime < tl[i].end));
}
$("#board").addEventListener("click", (e) => {
  const b = e.target.closest(".shot"), vid = $("#vid");
  if (b && vid && b.dataset.t !== "") { vid.currentTime = +b.dataset.t; vid.play(); vid.scrollIntoView({ block: "center" }); }
});

async function poll() {
  clearTimeout(poll.t);
  try {
    const j = (await api("api/jobs")).jobs.find((x) => x.slug === slug);
    const prog = $("#prog");
    if (j && prog) {
      if (isActive(j)) { $("#btnRender").disabled = true; prog.textContent = j.progress || LABEL[j.status]; poll.t = setTimeout(poll, 3000); }
      else if (last && last !== j.status) {
        if (j.status === "done") notify("영상이 완성됐어요", j.topic);
        await load();
        if (j.status === "failed") $("#prog").textContent = `멈췄어요: ${(j.log || []).at(-1) || ""}`;
      }
      last = j.status;
    }
  } catch { poll.t = setTimeout(poll, 8000); }
}
load().then(poll);
