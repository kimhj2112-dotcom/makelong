// 샷리스트 (장면 보드 ⓪ 탭) — 대본 전에 줄거리 · 인물(얼굴·얼굴 없는 정면·뒷모습) → 소품 → 배경 참고 샷 · 🍌 Nano Banana 3 그림 (구글 Flow)
let S = null;          // 지금 샷리스트 (shotlist.json)
let SOPT = null;       // /api/shotlist/options
let sDirty = false;
let sTimer = 0;
let sFillJob = "";
const KIND_ORDER = ["character", "prop", "place"];

function shotsUrl(f, at) { return f ? `${f}?v=${encodeURIComponent(at || "")}` : ""; }

function shotCard(it, sh) {
  const k = SOPT.kinds[it.kind];
  const pic = sh.file ? `<img src="${shotsUrl(sh.file, sh.at)}" alt="${esc(it.name || k.label)} ${esc(sh.label)}">`
    : `<div class="empty"><span aria-hidden="true">${k.icon}</span><small>참고 그림 없음</small></div>`;
  return `<figure class="ss" data-key="${esc(sh.key)}">
      <div class="pic ${it.kind}">${pic}</div>
      <figcaption>
        <input class="lbl" data-f="label" value="${esc(sh.label)}" maxlength="40" aria-label="샷 이름">
        <textarea data-f="prompt" rows="4" maxlength="1200" data-custom="${sh.custom ? 1 : 0}" aria-label="${esc(sh.label)} 프롬프트">${esc(sh.prompt || "")}</textarea>
        <div class="ss-act">
          <button class="btn mini" data-copy title="이 샷 프롬프트 복사">📋</button>
          <label class="btn mini up" title="만든 참고 그림 넣기">⬆ 그림<input type="file" hidden accept="image/png,image/jpeg,image/webp" data-item="${it.id}" data-shot="${esc(sh.key)}"></label>
          ${sh.custom ? `<button class="btn mini" data-auto title="직접 고친 프롬프트를 버리고 이름·생김새로 다시 만들기">↺ 자동</button>` : ""}
          <button class="btn mini" data-rmshot title="이 샷 빼기" aria-label="이 샷 빼기">✕</button>
        </div>
      </figcaption></figure>`;
}

function itemCard(it) {
  const k = SOPT.kinds[it.kind];
  const ph = { character: "예: 20대 여성, 어깨까지 오는 검은 단발, 베이지 트렌치코트, 흰 운동화, 왼쪽 눈 밑 작은 점",
    place: "예: 밤의 좁은 골목 카페 앞, 젖은 돌바닥에 노란 가로등 빛, 빨간 차양", prop: "예: 투명 비닐 우산, 손잡이는 짙은 나무, 살 하나가 휘어 있음" }[it.kind];
  return `<article class="si" data-id="${it.id}" data-kind="${it.kind}">
      <header><span class="ic" aria-hidden="true">${k.icon}</span><small class="sid">${it.id}</small>
        <input data-f="name" value="${esc(it.name)}" maxlength="60" placeholder="${k.label} 이름" aria-label="${k.label} 이름">
        <button class="btn mini" data-rmitem title="이 ${k.label} 지우기" aria-label="이 ${k.label} 지우기">🗑</button></header>
      <textarea data-f="desc" rows="2" maxlength="600" placeholder="${ph}" aria-label="${k.label} 생김새">${esc(it.desc || "")}</textarea>
      <div class="ss-grid">${it.shots.map((sh) => shotCard(it, sh)).join("")}
        <button class="ss-plus" data-addshot title="샷 하나 더 (예: 옆모습, 밤 버전)">＋ 샷 추가</button></div>
    </article>`;
}

function renderShots() {
  ["#sTitle", "#sStory", "#sStyle"].forEach((id) => { $(id).value = S ? (S[id.slice(2).toLowerCase()] || "") : ""; });
  if (!S) { $("#sItems").innerHTML = `<p class="hint">위 아이콘을 눌러 시작하세요.</p>`; $("#sState").textContent = ""; return; }
  $("#sItems").innerHTML = KIND_ORDER.map((kind) => {
    const its = S.items.filter((x) => x.kind === kind);
    if (!its.length) return "";
    const k = SOPT.kinds[kind];
    return `<section class="s-group"><h3>${k.icon} ${k.label} <small>${its.length}</small></h3>${its.map(itemCard).join("")}</section>`;
  }).join("") || `<p class="hint">아직 비었어요 — 👤 인물 · 🧸 소품 · 🏞 배경 아이콘을 눌러 추가하거나, 줄거리를 적고 ✨ Claude로 채우기.</p>`;
  sState();
  const empty = S.items.filter((it) => it.name || it.desc).reduce((a, it) => a + it.shots.filter((s) => !s.file).length, 0);
  $("#sCost").textContent = empty ? `🍌 그림이 없는 샷 ${empty}개 → Nano Banana 3 로 ${empty}장 (구글 Flow 공식 단가 표에 이미지 크레딧이 없어요 — Flow 화면 표시를 확인 · 하루 무료 50 크레딧과 별도 한도)` : "";
}

function sState(msg) {
  if (!S) return;
  const c = (k) => S.items.filter((x) => x.kind === k).length;
  const refs = S.items.reduce((a, it) => a + it.shots.filter((s) => s.file).length, 0);
  const shots = S.items.reduce((a, it) => a + it.shots.length, 0);
  $("#sState").textContent = msg || `인물 ${c("character")} · 소품 ${c("prop")} · 배경 ${c("place")} · 샷 ${shots}개 (참고 그림 ${refs})${sDirty ? " · 저장 전" : " · 저장됨"}`;
}

function collectShots() {
  return [...document.querySelectorAll("#sItems .si")].map((el) => ({
    id: el.dataset.id, kind: el.dataset.kind,
    name: el.querySelector("[data-f=name]").value, desc: el.querySelector("[data-f=desc]").value,
    shots: [...el.querySelectorAll(".ss")].map((f) => {
      const ta = f.querySelector("[data-f=prompt]");
      return { key: f.dataset.key, label: f.querySelector("[data-f=label]").value, custom: ta.dataset.custom === "1", prompt: ta.value };
    }),
  }));
}

async function ensureShots() {
  if (S) return S;
  S = await post("/api/shotlist/new", { title: $("#sTitle").value, story: $("#sStory").value, style: $("#sStyle").value });
  await loadShotList(); syncUrl();
  return S;
}

async function saveShots(quiet = true) {
  if (!S) return;
  clearTimeout(sTimer);
  try {
    S = await post("/api/shotlist/save", { slug: S.slug, rev: S.rev, title: $("#sTitle").value, story: $("#sStory").value,
      style: $("#sStyle").value, items: collectShots() });
    sDirty = false;
    // 자동 프롬프트는 이름·생김새를 따라 바뀐다 — 지금 쓰는 칸은 건드리지 않는다
    S.items.forEach((it) => it.shots.forEach((sh) => {
      const ta = document.querySelector(`.si[data-id="${it.id}"] .ss[data-key="${sh.key}"] [data-f=prompt]`);
      if (ta && !sh.custom && ta !== document.activeElement) ta.value = sh.prompt;
    }));
    sState(); loadShotList();
    if (!quiet) toast("샷리스트를 저장했어요");
  } catch (err) {
    if (err.status === 409) { toast(err.message); await openShots(S.slug); } else toast(err.message);
  }
}

// ✕ 샷 빼기 · 🗑 항목 지우기 — 그새 Claude 가 그림을 넣어 rev 가 바뀌었으면 새로 불러온 뒤 지운다 (충돌로 클릭이 취소되지 않게)
async function dropShots(sel) {
  try {
    if (sDirty) await saveShots();
    const now = await api(`/api/shotlist?slug=${encodeURIComponent(S.slug)}`);
    if (now.rev !== S.rev) await openShots(S.slug);
    const el = document.querySelector(sel);
    if (el) { el.remove(); await saveShots(); }
    renderShots(); renderShotLink();
    await checkGate();  // ④ 영상 제작 잠금도 바로 다시 센다
  } catch (err) { toast(err.message); }
}

function soon() { sDirty = true; sState(); clearTimeout(sTimer); sTimer = setTimeout(() => saveShots(), 1200); }

async function loadShotList() {
  const { shotlists } = await api("/api/shotlists");
  $("#sPick").innerHTML = `<option value="">+ 새 샷리스트</option>` + shotlists.map((x) =>
    `<option value="${x.slug}">${esc(x.title || x.slug)} · 👤${x.character} 🧸${x.prop} 🏞${x.place}</option>`).join("");
  if (S) $("#sPick").value = S.slug;
}

async function openShots(slug) {
  S = await api(`/api/shotlist?slug=${encodeURIComponent(slug)}`);
  $("#sPins").value = localStorage.getItem(`makelong.shotPins.${slug}`) || "";
  sDirty = false; renderShots(); $("#sPick").value = slug; renderShotLink();
}

function shotsMd() {
  const out = [`# 샷리스트 — ${S.title || S.slug}`];
  if (S.story) out.push(`줄거리: ${S.story}`);
  KIND_ORDER.forEach((kind) => S.items.filter((x) => x.kind === kind).forEach((it) => {
    out.push(`\n## ${SOPT.kinds[kind].icon} ${it.name || SOPT.kinds[kind].label}${it.desc ? ` — ${it.desc}` : ""}`);
    it.shots.forEach((sh) => out.push(`- ${sh.label}: ${sh.prompt}`));
  }));
  return out.join("\n");
}

function renderShotLink() {
  const el = $("#shotLink"); if (!el) return;
  const slug = (B && B.shotlist) || (S && S.slug);
  if (!slug) { el.innerHTML = `<button class="icon-btn sm" data-goshots title="대본 전에 인물 · 소품 · 배경 샷리스트부터"><span class="ic" aria-hidden="true">📸</span><b>샷리스트 먼저 만들기</b><small>인물 얼굴·얼굴 없는 정면·뒷모습 · 소품 · 배경</small></button>`; return; }
  const t = S && S.slug === slug ? S.title : slug;
  const n = S && S.slug === slug ? ` · 인물 ${S.items.filter((x) => x.kind === "character").length} · 소품 ${S.items.filter((x) => x.kind === "prop").length} · 배경 ${S.items.filter((x) => x.kind === "place").length}` : "";
  el.innerHTML = `<button class="icon-btn sm" data-goshots title="샷리스트 보기 · 고치기"><span class="ic" aria-hidden="true">📸</span><b>샷리스트 「${esc(t)}」</b><small>${B && B.shotlist ? "이 보드에 이어짐" : "새 장면표에 이어져요"}${n}</small></button>`;
}

async function watchFill() {
  if (!sFillJob) return;
  try {
    const { jobs } = await api("/api/jobs");
    const j = jobs.find((x) => x.id === sFillJob);
    if (!j) return;
    const log = (j.log || []).slice(-1)[0] || "";
    const what = j.kind === "shotlist-images" ? "🍌 Nano Banana 3 그림" : "✨ Claude로 채우기";
    $("#sJob").textContent = `${what} · ${LABEL[j.status] || j.status}${j.stale ? " (에이전트 멈춤)" : ""} ${log}`;
    if (j.status === "done" || j.status === "failed" || j.stale) {
      sFillJob = "";
      if (S && !sDirty) await openShots(S.slug);
      if (j.status === "done") toast(j.kind === "shotlist-images" ? "Nano Banana 3 참고 그림을 넣었어요" : "Claude가 샷리스트를 채웠어요");
    }
  } catch { /* 다음에 */ }
}

async function initShots() {
  SOPT = await api("/api/shotlist/options");
  document.querySelectorAll("[data-add]").forEach((b) => (b.onclick = async (e) => {
    ripple(e);
    try {
      await ensureShots();
      if (sDirty) await saveShots();
      const r = await post("/api/shotlist/add", { slug: S.slug, kind: b.dataset.add });
      S = r; renderShots(); loadShotList(); renderShotLink();
      const el = document.querySelector(`.si[data-id="${r.added}"] [data-f=name]`);
      if (el) { el.scrollIntoView({ block: "center", behavior: REDUCED ? "auto" : "smooth" }); el.focus(); }
    } catch (err) { toast(err.message); }
  }));
  $("#sFill").onclick = async (e) => {
    ripple(e);
    if (!$("#sStory").value.trim()) return toast("먼저 「줄거리」 칸에 한두 줄 적어 주세요");
    try {
      await ensureShots(); await saveShots();
      const j = await post("/api/shotlist/fill", { slug: S.slug });
      sFillJob = j.id; toast("Claude가 줄거리를 읽고 인물 · 소품 · 배경을 채우는 중"); watchFill();
    } catch (err) { toast(err.message); }
  };
  const pinKey = () => `makelong.shotPins.${S ? S.slug : ""}`;
  $("#sPins").addEventListener("input", () => S && localStorage.setItem(pinKey(), $("#sPins").value));
  $("#sOk").checked = localStorage.getItem("makelong.flowOk.shots") === "1";
  $("#sOk").onchange = () => ($("#sOk").checked ? localStorage.setItem("makelong.flowOk.shots", "1") : localStorage.removeItem("makelong.flowOk.shots"));
  $("#sImages").onclick = async (e) => {
    ripple(e);
    if (!$("#sOk").checked) return toast("「구글 Flow 크레딧 사용을 허락합니다」에 체크해 주세요");
    try {
      await ensureShots(); await saveShots();
      if (!S.items.length) return toast("먼저 👤 인물 · 🧸 소품 · 🏞 배경을 넣어 주세요");
      localStorage.setItem(pinKey(), $("#sPins").value);
      const j = await post("/api/shotlist/images", { slug: S.slug, confirm: true, pins: $("#sPins").value.split(/\s+/).filter(Boolean) });
      sFillJob = j.id; toast("구글 Flow · Nano Banana 3 로 빈 샷의 그림을 만드는 중"); watchFill();
    } catch (err) { toast(err.message); }
  };
  $("#sSave").onclick = async () => { await ensureShots(); saveShots(false); };
  $("#sCopy").onclick = () => (S && S.items.length ? copyText(shotsMd()) : toast("아직 샷이 없어요"));
  $("#sGo").onclick = async () => { if (sDirty) await saveShots(); renderShotLink(); tab(1); };
  $("#sPick").onchange = () => { if ($("#sPick").value) openShots($("#sPick").value).then(syncUrl); else { S = null; renderShots(); renderShotLink(); syncUrl(); } };
  ["#sTitle", "#sStory", "#sStyle"].forEach((id) => $(id).addEventListener("input", () => S && soon()));
  const box = $("#sItems");
  box.addEventListener("input", (e) => {
    if (e.target.matches("[data-f=prompt]")) e.target.dataset.custom = e.target.value.trim() ? "1" : "0";
    soon();
  });
  box.addEventListener("click", async (e) => {
    const t = e.target.closest("button"); if (!t) return;
    const card = t.closest(".si"), fig = t.closest(".ss");
    if (t.matches("[data-copy]")) return copyText(fig.querySelector("[data-f=prompt]").value);
    if (t.matches("[data-auto]")) { fig.querySelector("[data-f=prompt]").dataset.custom = "0"; await saveShots(); return renderShots(); }
    if (t.matches("[data-rmshot]")) return dropShots(`.si[data-id="${card.dataset.id}"] .ss[data-key="${fig.dataset.key}"]`);
    if (t.matches("[data-rmitem]")) {
      const name = card.querySelector("[data-f=name]").value || card.dataset.id;
      if (!window.confirm(`「${name}」과(와) 그 샷을 샷리스트에서 지울까요?`)) return;
      return dropShots(`.si[data-id="${card.dataset.id}"]`);
    }
    if (t.matches("[data-addshot]")) {
      const used = new Set([...card.querySelectorAll(".ss")].map((f) => f.dataset.key));
      let k = 1; while (used.has(`x${k}`)) k++;
      const it = { id: card.dataset.id, kind: card.dataset.kind, name: "" };
      t.insertAdjacentHTML("beforebegin", shotCard(it, { key: `x${k}`, label: "옆모습", prompt: "(저장하면 샷 이름으로 프롬프트가 만들어져요)", custom: false }));
      t.previousElementSibling.querySelector("[data-f=label]").select();
      return soon();
    }
  });
  box.addEventListener("change", async (e) => {
    const inp = e.target; if (!inp.matches("input[type=file]")) return;
    const f = inp.files[0]; if (!f) return;
    try {
      if (sDirty) await saveShots();
      const r = await fetch(`/api/shotlist/file?slug=${S.slug}&item=${inp.dataset.item}&shot=${encodeURIComponent(inp.dataset.shot)}&name=${encodeURIComponent(f.name)}`, { method: "PUT", headers: { "X-Makelong-Upload": "1" }, body: f });
      const d = await r.json(); if (!r.ok) throw new Error(d.error || r.statusText);
      toast("참고 그림을 넣었어요"); await openShots(S.slug);
    } catch (err) { toast(err.message); }
  });
  document.addEventListener("click", (e) => { if (e.target.closest("[data-goshots]")) tab(0); });
  await loadShotList();
  if (qs.get("shots")) await openShots(qs.get("shots")).catch(() => {});
  else renderShots();
  renderShotLink();
  setInterval(watchFill, 5000);
}
