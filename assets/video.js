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

// ── 유튜브에 올리기 ── 채널은 이 브라우저에 한 번만 저장한다
const savedChannel = () => { try { return JSON.parse(localStorage.getItem("ytChannel")); } catch { return null; } };
function showUpload(v, final) {
  const box = $("#upload"), ch = savedChannel();
  box.hidden = !final;
  if (!final) return;
  box.innerHTML = `<h4>유튜브에 올리기</h4>
    <form class="linkrow"><input type="text" inputmode="url" required placeholder="내 유튜브 채널 링크 (예: youtube.com/@채널이름)" aria-label="내 유튜브 채널 링크" value="${esc(ch?.url || "")}">
      <button class="btn">저장</button></form>
    ${ch ? `<div class="go"><a class="btn primary" href="https://studio.youtube.com/channel/${esc(ch.id)}/videos/upload?d=ud" target="_blank" rel="noopener">${esc(ch.name)} 채널에 올리기</a>
      <button type="button" class="btn" data-copy="title">제목 복사</button><button type="button" class="btn" data-copy="desc">설명 복사</button></div>
      <p class="hint">열린 업로드 화면에 내려받은 mp4를 끌어다 놓고, 제목과 설명을 붙여 넣으세요.</p>` : ""}`;
  const text = { title: v.title, desc: [v.description, (v.render?.chapters || []).join("\n"), (v.hashtags || []).join(" ")].filter(Boolean).join("\n\n") };
  box.querySelectorAll("[data-copy]").forEach((b) => { b.onclick = () => copyText(text[b.dataset.copy]); });
  $("form", box).onsubmit = async (e) => {
    e.preventDefault();
    const url = $("input", box).value.trim(), btn = $("form button", box);
    btn.disabled = true;
    try {
      localStorage.setItem("ytChannel", JSON.stringify({ url, ...await post("api/channel", { url }) }));
      showUpload(v, final); toast("채널을 저장했어요");
    } catch (err) {
      btn.disabled = false;
      toast(err.status === 404 ? "서버가 예전 버전이에요. 서버 창을 닫고 start.bat 을 다시 실행해 주세요" : err.message);
    }
  };
}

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
  showUpload(v, d.final);
  $("#sceneCount").textContent = `${v.scenes.length}개`;
  $("#board").innerHTML = v.scenes.map((s, i) => {
    const name = `s${String(i + 1).padStart(3, "0")}.jpg`;
    return `<button class="shot" data-t="${tl[i]?.start ?? ""}">${d.stills.includes(name) ? `<img src="${base}stills/${name}${bust}" alt="${i + 1}번 장면" loading="lazy">` : `<div class="none"></div>`}
      ${s.section ? `<h3>${esc(s.section)}</h3>` : ""}<p>${esc(s.narration)}</p></button>`;
  }).join("");
  const link = (u, t) => /^https?:\/\//.test(u || "") ? `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(t || u)}</a>` : esc(t || u || "");
  const row = (k, x) => x ? `<dt>${k}</dt><dd class="sources">${x}</dd>` : "";
  const clips = v.scenes.flatMap((s) => s.footage?.clips || []);
  const all = (await api("api/jobs").catch(() => ({ jobs: [] }))).jobs;
  const job = all.find((x) => x.slug === slug && x.kind === "render") || all.find((x) => x.slug === slug && x.kind === "prepare");
  const joined = job && howJoin(job, all);
  $("#info").innerHTML = `<h4>제작 기록</h4>${joined?.guide?.length ? howHtml(joined, d.final ? HOW_FLOW.length : HOW_FLOW.indexOf("voice"), { open: false, ended: d.final }) : ""}<dl class="kv">
    ${row("MotionZip 참조", v.motionzip ? `${(v.motionzip.picks || []).map((p) => `${link(`${MZ_BASE}/p/${encodeURIComponent(p.id)}`, p.title)} → ${esc(p.why || "")}<br>`).join("") || `${link(v.motionzip.url, v.motionzip.title)}<br>`}${esc(v.motionzip.summary || "")}` : "")}
    ${row("한 줄 기획", esc(v.plan?.summary || ""))}
    ${row("쓴 참고 자료", (v.plan?.materials || []).map((m) => `${link(m.name)} → ${esc(m.used || "")}`).join("<br>"))}
    ${row("강사", v.presenter?.poses ? `${esc(v.presenter.name || "")}<div class="poses">${Object.entries(v.presenter.poses).map(([k, f]) => /^presenter\/[\w-]+\.png$/.test(f) ? `<figure><img src="${base}${esc(f)}${bust}" alt="${esc(k)} 포즈" loading="lazy"><figcaption>${esc(k)}</figcaption></figure>` : "").join("")}</div>
      장면 ${v.scenes.filter((s) => s.presenter).length}개에 등장` : "")}
    ${row("기획서", d.plan ? `<details><summary>research/plan.md 펼치기</summary><pre class="chap">${esc(d.plan)}</pre></details>` : "")}
    ${row("참조 영상", (v.refs || []).map((x) => `${link(x.url)}${x.learned ? `<br>${esc(x.learned)}` : ""}`).join("<br>"))}
    ${row("바꾼 그래픽", (v.ref_graphics || []).map((g) => `${esc(g.original)} → ${esc(g.ours)}`).join("<br>"))}
    ${row("챕터", r.chapters ? `<pre class="chap">${esc(r.chapters.join("\n"))}</pre>` : "")}
    ${row("설명", esc(v.description || ""))}${row("해시태그", esc((v.hashtags || []).join(" ")))}
    ${row("출처", (v.sources || []).map((x) => link(x.url, x.title)).join("<br>"))}
    ${row("Pexels 영상", clips.map((c) => link(c.source, c.by || c.id)).join(", "))}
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
        if (j.status === "done") toast("영상이 완성됐어요");
        await load();
        if (j.status === "failed") $("#prog").textContent = `멈췄어요: ${(j.log || []).at(-1) || ""}`;
      }
      last = j.status;
    }
  } catch { poll.t = setTimeout(poll, 8000); }
}
load().then(poll);
