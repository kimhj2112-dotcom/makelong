// 공용 도우미
const $ = (s, el = document) => el.querySelector(s);
const esc = (s = "") => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;
const STEPS = ["queued", "analyzing", "scripting", "reviewing", "polishing", "graphics", "footage", "ready"];
const RENDER_STEPS = ["queued", "voice", "rendering", "done"];
const LABEL = { queued: "시작하는 중", analyzing: "제미나이가 영상 분석", scripting: "메타 AI가 주제에 맞게 수정", reviewing: "Claude 검수", polishing: "글쓰기 스킬로 다듬기",
  graphics: "모션그래픽 준비", footage: "Pexels 영상 수집", ready: "준비 완료", voice: "내레이션", rendering: "영상 만드는 중", done: "완성", failed: "멈춤" };
const isActive = (j) => !j.stale && !["ready", "done", "failed"].includes(j.status);
const clock = (x) => `${Math.floor(x / 60)}:${String(Math.floor(x % 60)).padStart(2, "0")}`;

// 준비 완료·완성 알림 (탭을 보고 있지 않아도 뜬다)
function notify(title, body, href) {
  toast(title);
  if (!("Notification" in window) || Notification.permission !== "granted") return;
  const n = new Notification(title, { body });
  n.onclick = () => { focus(); if (href) location.href = href; };
}

async function startRender(slug) {
  if ("Notification" in window && Notification.permission === "default") Notification.requestPermission();
  try { await post("api/render", { slug }); toast("영상을 만들기 시작했어요"); return true; }
  catch (e) { toast(e.message); return false; }
}

function toast(msg) {
  const t = $("#toast"); t.textContent = msg; t.classList.add("show");
  clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove("show"), 2600);
}

async function api(path, opts) {
  const r = await fetch(path, opts);
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw Object.assign(new Error(data.error || r.statusText), { data, status: r.status });
  return data;
}

const post = (path, body) => api(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

function ripple(e) {
  if (REDUCED) return;
  const b = e.currentTarget, r = b.getBoundingClientRect(), s = Math.max(r.width, r.height);
  const span = document.createElement("span");
  span.className = "ripple";
  Object.assign(span.style, { width: s + "px", height: s + "px", left: e.clientX - r.left - s / 2 + "px", top: e.clientY - r.top - s / 2 + "px" });
  b.appendChild(span); setTimeout(() => span.remove(), 650);
}

function observe() {
  const els = document.querySelectorAll(".reveal:not(.in)");
  if (REDUCED || !("IntersectionObserver" in window)) { els.forEach((el) => el.classList.add("in")); return; }
  const io = new IntersectionObserver((es) => es.forEach((e) => e.isIntersecting && (e.target.classList.add("in"), io.unobserve(e.target))), { threshold: .12 });
  els.forEach((el) => io.observe(el));
}

async function copyText(text) {
  try { await navigator.clipboard.writeText(text); toast("복사했어요"); }
  catch { const ta = document.createElement("textarea"); ta.value = text; document.body.appendChild(ta); ta.select(); document.execCommand("copy"); ta.remove(); toast("복사했어요"); }
}
