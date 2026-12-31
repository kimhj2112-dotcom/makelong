// 작업 과정 설명 — 단계마다 '무엇을 · 어떻게 · 왜' 를 보여 주고, 에이전트가 진행하며 쓴 설명(job.guide)을 그 아래에 쌓는다
// index.html(만드는 중)과 video.html(다 만든 뒤)이 같이 쓴다
const MZ_BASE = `${location.protocol}//${location.hostname}:8765`; // MotionZip 은 같은 PC 의 8765 포트
const mzLinks = (m) => (m.picks || []).map((p) => `<a class="chip ok" href="${esc(`${MZ_BASE}/p/${encodeURIComponent(p.id)}`)}" target="_blank" rel="noopener">🎨 ${esc(p.title)}</a>`).join("");
const HOW_FLOW = [...STEPS.slice(1, -1), "voice", "rendering", "done"];
function howText(j) {
  const script = j.mode === "script", v = j.variant || {}, L = j.variant_labels || {};
  const m = j.motionzip, auto = m?.auto, names = (m?.picks || []).map((p) => `「${p.title}」`).join(" ");
  const mz = m && !auto ? ` 고르신 MotionZip 「${j.motionzip.title}」의 색 · 글자 움직임 · 전환 · 배경 효과를 이 영상의 스타일로 옮깁니다.` : "";
  const refs = j.refs_mode === "none" ? "참조 영상 없이 웹에서 모은 자료로 구성을 새로 짭니다."
    : j.refs_mode === "pick" ? "고르신 유튜브 영상에서 구성(첫 장면, 챕터 순서, 쓰인 그래픽)을 배웁니다." : "주제로 조회수가 높은 롱폼을 찾아 구성이 맞는 1~2개를 고릅니다.";
  return {
    topic: script ? ((m && !auto) || j.template || j.materials ? `대본은 그대로 두고, 함께 주신 참고 링크와 자료를 먼저 살펴봅니다.${mz}` : "내 대본으로 만들기라서 주제를 고르지 않습니다.")
      : `${j.topic && !j.topic_auto ? "적어 주신 주제로 누가 왜 볼 영상인지 방향을 정합니다." : "요즘 관심이 오르는 주제 가운데 확인할 자료가 있고 지난 영상과 겹치지 않는 것을 고릅니다."} ${refs}${mz}`,
    analyzing: script ? "내 대본으로 만들기라서 건너뜁니다." : j.refs_mode === "none" ? "참조 영상을 쓰지 않기로 해서 건너뜁니다."
      : "제미나이가 참조 영상을 처음부터 끝까지 보고 챕터 흐름과 그래픽을 정리한 뒤 초안을 씁니다. 문장은 가져오지 않고 구성만 배웁니다.",
    scripting: script ? "문장과 순서는 그대로 두고, 맞춤법과 너무 긴 문장만 손보면서 장면 단위로 나눕니다."
      : `초안에서 주제와 안 맞는 부분을 빼고 ${L.angle ? `「${L.angle}」 형식` : "고른 이야기 형식"}으로 다시 씁니다. 길이는 1분에 약 370자로 계산해 ${j.minutes || 5}분에 맞춥니다.`,
    reviewing: "수치 · 날짜 · 인용 · 이름을 하나씩 원문에서 확인합니다. " + (script ? "명백히 틀린 것만 고치고, 확인하지 못한 것은 메모로 남깁니다." : "확인하지 못한 문장은 빼고, 어떤 출처로 확인했는지 기록을 남깁니다."),
    polishing: script ? "쓰신 문장을 지키기 위해 다시 쓰지 않고 건너뜁니다." : "첫 문장 후보를 여러 개 써서 가장 센 것을 고르고, 소리 내어 읽기 좋은 리듬으로 고칩니다. 번역투와 AI 말투도 걷어냅니다.",
    graphics: `대본을 50~130자씩 장면으로 나누고 장면마다 그래픽 하나를 붙입니다. 숫자는 올라가는 숫자나 막대로, 비교는 맞비교로, 과정은 흐름도로 바꿉니다.${auto ? (names ? ` MotionZip에서 대본에 맞는 것을 골랐습니다: ${names}. 그 색과 움직임을 옮깁니다.` : " 먼저 MotionZip 목록을 모두 읽고 대본에 맞는 기준 하나와 장면별 모션을 고릅니다. 최근 영상에 쓴 것은 피합니다.") : m ? ` 「${m.title}」 분위기에 맞춥니다.` : L.motion ? ` 스타일은 「${L.motion}」입니다.` : ""}`,
    footage: `장면 내용을 영어 검색어로 바꿔 Pexels 무료 영상을 받습니다${L.route ? ` (「${L.route}」 비율)` : ""}. 장면마다 스틸을 뽑아 눈으로 보고, 안 맞는 영상이나 겹친 글자를 고칩니다. 노래도 이때 만듭니다.`,
    voice: `${L.voice ? `「${L.voice}」 목소리로 ` : ""}대본을 읽어 장면별 음성을 만듭니다. 낱말마다 말하는 시각을 받아 자막 시간을 맞춥니다.`,
    rendering: "장면을 두 개씩 1920×1080 영상으로 그려 이어 붙입니다. 말할 때는 배경음악을 낮추고 소리 크기를 유튜브 기준에 맞춥니다.",
    done: "완성 영상 · 자막 파일 · 썸네일 · 챕터가 저장됩니다. 업로드는 직접 확인하고 올리시면 됩니다.",
  };
}
// 준비 작업과 렌더 작업은 따로 기록된다 → 같은 영상이면 하나로 잇는다
function howJoin(j, all) {
  if (j.kind !== "render") return j;
  const p = all.find((x) => x.kind === "prepare" && x.slug && x.slug === j.slug);
  return p ? { ...p, ...j, mode: p.mode, topic: p.topic, guide: [...(p.guide || []), ...(j.guide || [])], steps: [...(p.steps || []), ...(j.steps || [])] } : j;
}
const howOpen = new Map(); // 펼침 상태 — 다시 그려도 그대로
document.addEventListener("toggle", (e) => { const k = e.target.dataset?.how; if (k) howOpen.set(k, e.target.open); }, true);
const howAttr = (k, def) => `data-how="${esc(k)}" ${howOpen.get(k) ?? def ? "open" : ""}`;
const howSpan = (ms) => ms < 6e4 ? `${Math.max(1, Math.round(ms / 1e3))}초` : ms < 36e5 ? `${Math.round(ms / 6e4)}분` : `${Math.floor(ms / 36e5)}시간 ${Math.round(ms % 36e5 / 6e4)}분`;

function howHtml(j, at, { open = true, ended = false } = {}) {
  const text = howText(j), key = j.slug || j.id, steps = j.steps || [];
  const took = (s) => { // 그 단계에 머문 시간 (다음 상태로 넘어간 것만)
    let ms = 0, has = false;
    steps.forEach(([k, t], i) => { if (k === s && steps[i + 1]) { ms += new Date(steps[i + 1][1]) - new Date(t); has = true; } });
    return has ? howSpan(ms) : "";
  };
  const rows = HOW_FLOW.map((s, i) => {
    const state = ended || i < at ? "ok" : i === at ? "now" : "yet";
    // 시작 전에 적은 것은 첫 단계에, 준비가 끝난 뒤 적은 것은 마지막 준비 단계에
    const notes = (j.guide || []).filter((g) => (g.step === "queued" ? "topic" : g.step === "ready" ? "footage" : g.step) === s);
    const list = `<ul>${notes.map((g) => `<li><time>${esc((g.at || "").slice(11, 16))}</time><p>${esc(g.text)}</p></li>`).join("")}</ul>`;
    return `<li class="${state}"><div class="h"><b>${esc(LABEL[s])}</b><small>${state === "now" ? "지금 하는 중" : state === "ok" ? took(s) : ""}</small></div>
      <p class="what">${esc(text[s])}</p>${!notes.length ? "" : state === "now" ? list : `<details ${howAttr(`${key}/${s}`, false)}><summary>진행하며 남긴 설명 ${notes.length}개</summary>${list}</details>`}</li>`;
  }).join("");
  return `<details class="how" ${howAttr(key, open)}><summary>📖 작업 과정 설명 <small>무엇을 · 어떻게 · 왜 하는지</small></summary><ol>${rows}</ol></details>`;
}
