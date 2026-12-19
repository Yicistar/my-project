"use strict";

const CardView = window.CardView;
const { esc, tagHtml } = CardView;
const $ = (id) => document.getElementById(id);
const REDUCED_MOTION = !!(
  window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches
);

const app = {
  view: "home",
  data: null,
  savedGame: null,
  constitutions: [],
  constitutionChoice: null,
  homeModal: null,
  selected: [],
  hoverIndex: null,
  fusionMode: false,
  formulaPlan: null,
  formulaSeq: 0,
  swapMode: false,
  discardSel: [],
  busy: false,
  displayHp: null,
  lastRound: null,
  lastCovered: new Set(),
  timeline: null,
};

/* ---------- 小工具 ---------- */
let toastTimer = null;
function toast(message) {
  const el = $("toast");
  el.textContent = message;
  el.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.add("hidden"), 2400);
}

/* ---------- API ---------- */
async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  let body = null;
  try { body = await res.json(); } catch (e) { /* 非 JSON */ }
  if (!res.ok) throw new Error((body && body.detail) || `请求失败（${res.status}）`);
  return body;
}

/* ---------- 主菜单 / 开局 / 恢复 ---------- */
async function boot() {
  await loadConstitutions();
  showHome();
}

async function loadConstitutions() {
  try {
    app.constitutions = await api("/api/constitutions");
  } catch (e) {
    app.constitutions = [
      { name: "阳虚", title: "阳虚 · 怕冷", desc: "第 3、6 回合回血 +1。", downside: "每张带清热的牌额外 +1 药毒（配伍按 1 张算）；生命上限 -2。" },
      { name: "痰湿", title: "痰湿 · 重浊", desc: "每回合第一张祛湿牌打出后抽 1 张。", downside: "生命上限 -3。" },
      { name: "气虚", title: "气虚 · 乏力", desc: "每回合第一张补气牌打出后回 2 血。", downside: "初始手牌 -1。" },
    ];
  }
}

async function refreshSavedGame() {
  const savedId = localStorage.getItem("tcmgame_id");
  if (!savedId) {
    app.savedGame = null;
    return;
  }
  try {
    const res = await api(`/api/games/${savedId}`);
    app.savedGame = res.state.over ? null : res.state;
  } catch (e) {
    app.savedGame = null;
  }
}

function showHome() {
  if (app.timeline) skipTimeline();
  app.view = "home";
  app.homeModal = null;
  resetAtmosphere();
  const game = $("game");
  const home = $("home");
  if (game) game.classList.add("hidden");
  if (home) home.classList.remove("hidden");
  refreshSavedGame().then(renderHome);
}

function showGame() {
  app.view = "game";
  $("home").classList.add("hidden");
  $("game").classList.remove("hidden");
  render();
}

function renderHome() {
  const button = $("btnContinue");
  if (button) {
    if (app.savedGame) {
      button.classList.remove("hidden");
      button.textContent = `继续上局 · 第 ${app.savedGame.round} / ${app.savedGame.rounds} 回合`;
    } else {
      button.classList.add("hidden");
    }
  }
  renderSoundToggle();
  renderHomeOverlay();
}

function renderHomeOverlay() {
  const overlay = $("overlay");
  if (app.view !== "home" || !app.homeModal) {
    if (app.view === "home") {
      overlay.classList.add("hidden");
      overlay.innerHTML = "";
    }
    return;
  }
  if (app.homeModal === "help") {
    overlay.innerHTML = `
      <div class="modal">
        <h2>玩法说明</h2>
        <h3>目标</h3>
        <p>撑过 9 个回合。初始 18 点生命，生命 ≤ 0 失败。</p>
        <h3>体质</h3>
        <p>开局选阳虚 / 痰湿 / 气虚：各有 1 个被动和 1 个代价，只在本局生效。</p>
        <h3>每回合</h3>
        <p>看环境牌（2 个症状，各标 1 个功效）→ 抽 1 张 → 可「弃 1 抽 1」两次 → 2 点行动点出牌 → 回合末结算。</p>
        <h3>对证</h3>
        <p>覆盖 2 个症状：0 伤害；覆盖 1 个：2 + 证候层数；一个都没接住：3 + 证候层数。</p>
        <h3>药毒</h3>
        <p>毒牌会累积。回合末药毒 ≥ 3 触发攻心：没接住扣 2，接住扣 1，然后毒 −3。第 3、6 回合各回 1 血。</p>
        <h3>误治</h3>
        <p>环境标有「误治忌：X」。打出或配伍带该药性标签的牌，证候 +1（每回合最多 1 次，上限 2）；不是禁止，但会加重环境。</p>
        <h3>十八反</h3>
        <p>同回合服下反药对会直接死亡：甘草反海藻/甘遂/大戟/芫花；附子反半夏/瓜蒌/贝母；藜芦反人参/白芍。</p>
        <h3>配伍</h3>
        <p>每局限 1 次，占满当回合 2 点行动点。选 2~5 张，顺序无关；必须精确匹配方剂表里的完整原方或固定药对，其他组合不能配伍。完整方不丢标签；每条配方另有一条专属「方效」，配伍牌打出时自动结算；边选边提示还差哪几味。</p>
        <h3>操作</h3>
        <p>点牌选中，或按 <span class="kbd">1-7</span> 选牌；<span class="kbd">Enter</span> 出牌；<span class="kbd">F</span> 配伍；<span class="kbd">空格</span> 结束回合；<span class="kbd">Esc</span> 取消。</p>
        <div class="footer">
          <button class="btn primary" data-home-action="closeHelp">知道了</button>
        </div>
      </div>`;
    overlay.classList.remove("hidden");
    return;
  }
  if (app.homeModal === "constitution") {
    const choice = app.constitutionChoice;
    const cards = app.constitutions.map((item) => `
      <button class="constitution-card ${choice === item.name ? "on" : ""}"
        data-home-action="pickConstitution" data-name="${esc(item.name)}" type="button">
        <b>${esc(item.title)}</b>
        <span>${esc(item.desc)}</span>
        <em>代价：${esc(item.downside)}</em>
      </button>`).join("");
    overlay.innerHTML = `
      <div class="modal constitution-modal">
        <h2>选体质</h2>
        <div class="sub">体质只在本局生效；选一个再开局。</div>
        <div class="constitution-list">${cards}</div>
        <div class="footer">
          <button class="btn" data-home-action="cancelConstitution">返回</button>
          <button class="btn primary" data-home-action="startConstitution" ${choice ? "" : "disabled"}>
            ${choice ? `以${esc(choice)}开局` : "先选体质"}
          </button>
        </div>
      </div>`;
    overlay.classList.remove("hidden");
    return;
  }
  if (app.homeModal === "confirmNew" && app.savedGame) {
    overlay.innerHTML = `
      <div class="modal">
        <h2>重开一局？</h2>
        <div class="sub">当前还有一局没结束（第 ${app.savedGame.round} / ${app.savedGame.rounds} 回合），开始新游戏会丢弃它。</div>
        <div class="footer">
          <button class="btn" data-home-action="cancelNew">取消</button>
          <button class="btn primary" data-home-action="confirmNew">确定重开</button>
        </div>
      </div>`;
    overlay.classList.remove("hidden");
    return;
  }
  overlay.classList.add("hidden");
  overlay.innerHTML = "";
}

function onHomeAction(action, data = {}) {
  if (action === "closeHelp" || action === "cancelNew" || action === "cancelConstitution") {
    app.homeModal = null;
    renderHomeOverlay();
    return;
  }
  if (action === "confirmNew") {
    openConstitution();
    return;
  }
  if (action === "pickConstitution") {
    app.constitutionChoice = data.name || null;
    renderHomeOverlay();
    return;
  }
  if (action === "startConstitution") {
    if (app.constitutionChoice) newGameAndPlay(app.constitutionChoice);
  }
}

function openConstitution() {
  app.homeModal = "constitution";
  app.constitutionChoice = null;
  renderHomeOverlay();
}

function startGame() {
  if (app.savedGame) {
    app.homeModal = "confirmNew";
    renderHomeOverlay();
    return;
  }
  openConstitution();
}

async function continueGame() {
  const savedId = localStorage.getItem("tcmgame_id");
  if (!savedId) { startGame(); return; }
  try {
    const res = await api(`/api/games/${savedId}`);
    enterState(res.state, { fresh: true });
    showGame();
  } catch (e) {
    toast(e.message);
    app.savedGame = null;
    renderHome();
  }
}

async function newGameAndPlay(constitution = null) {
  app.homeModal = null;
  renderHomeOverlay();
  const ok = await createGame(constitution);
  if (ok) showGame();
}

async function createGame(constitution = null) {
  try {
    const res = await api("/api/games", {
      method: "POST",
      body: JSON.stringify({ constitution }),
    });
    localStorage.setItem("tcmgame_id", res.game_id);
    enterState(res.state, { fresh: true });
    return true;
  } catch (e) {
    toast(e.message);
    return false;
  }
}

function goHome() {
  showHome();
}

function enterState(state, { fresh = false } = {}) {
  app.data = state;
  app.displayHp = state.hp;
  app.lastRound = fresh ? state.round : app.lastRound;
  app.lastCovered = new Set(
    state.env.symptoms.filter((symptom) => symptom.covered).map((symptom) => symptom.effect)
  );
  app.selected = [];
  app.hoverIndex = null;
  app.fusionMode = false;
  app.formulaPlan = null;
  app.formulaSeq += 1;
  app.swapMode = false;
  app.discardSel = [];
}

/* ---------- 状态应用 / 血条缓动 ---------- */
function applyState(next) {
  const previous = app.displayHp == null ? next.hp : app.displayHp;
  app.data = next;
  if (app.displayHp == null) {
    app.displayHp = next.hp;
  } else if (Math.abs(previous - next.hp) > 0.5) {
    animateHp(previous, next.hp);
  } else {
    app.displayHp = next.hp;
  }
}

function animateHp(from, to) {
  if (REDUCED_MOTION || typeof requestAnimationFrame !== "function") {
    app.displayHp = to;
    updateHpBar();
    return;
  }
  const start = performance.now();
  const duration = 420;
  function step(now) {
    const k = Math.min(1, (now - start) / duration);
    const eased = 1 - Math.pow(1 - k, 3);
    app.displayHp = from + (to - from) * eased;
    updateHpBar();
    if (k < 1) requestAnimationFrame(step);
  }
  requestAnimationFrame(step);
}

function updateHpBar() {
  const s = app.data;
  if (!s) return;
  const hp = app.displayHp == null ? s.hp : app.displayHp;
  $("hpText").textContent = `${Math.max(0, Math.round(hp))} / ${s.max_hp}`;
  const fill = $("hpFill");
  fill.style.width = `${Math.max(0, Math.min(100, (hp / s.max_hp) * 100))}%`;
  fill.classList.toggle("low", hp <= 10);
}

/* ---------- 动作 ---------- */
function clearTransient(payload = {}) {
  app.selected = [];
  app.hoverIndex = null;
  app.fusionMode = false;
  app.formulaPlan = null;
  app.formulaSeq += 1;
  app.swapMode = false;
  if (payload.type !== "discard") app.discardSel = [];
}

function playActionSound(type) {
  const map = {
    play: "play",
    play_fusion: "play",
    fuse: "fuse",
    start: "select",
    mulligan: "select",
    discard: "select",
  };
  if (map[type]) Sound.play(map[type]);
}

async function act(payload, options = {}) {
  if (app.busy || app.timeline || !app.data) return;
  app.busy = true;
  const fly = options.fly != null ? captureFly(options.fly) : null;
  try {
    const res = await api(`/api/games/${app.data.game_id}/actions`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    const events = res.events || [];
    if (payload.type === "end") {
      const combat = combatEvents(events);
      clearTransient(payload);
      if (combat && combat.length) {
        app.busy = false;
        startTimeline(combat, res.state);
        return;
      }
      applyState(res.state);
      app.busy = false;
      render();
      return;
    }
    applyState(res.state);
    if (events.length) toast(events[events.length - 1].text);
    clearTransient(payload);
    playActionSound(payload.type);
    app.busy = false;
    render();
    if (fly) spawnFly(fly);
  } catch (e) {
    app.busy = false;
    toast(e.message);
    render();
  }
}

/* ---------- 飞牌 / 飘字 ---------- */
function captureFly(index) {
  if (REDUCED_MOTION) return null;
  const el = document.querySelector(`.card[data-index="${index}"]`);
  if (!el || typeof el.getBoundingClientRect !== "function") return null;
  const rect = el.getBoundingClientRect();
  if (!rect || !rect.width) return null;
  return { rect, html: el.outerHTML };
}

function spawnFly(fly) {
  if (!fly || !document.body || typeof document.createElement !== "function") return;
  const target = document.querySelector("#played");
  if (!target || typeof target.getBoundingClientRect !== "function") return;
  const to = target.getBoundingClientRect();
  const node = document.createElement("div");
  node.className = "flying-card";
  node.innerHTML = fly.html;
  node.style.left = `${fly.rect.left}px`;
  node.style.top = `${fly.rect.top}px`;
  node.style.width = `${fly.rect.width}px`;
  node.style.height = `${fly.rect.height}px`;
  document.body.appendChild(node);
  const dx = to.left + to.width / 2 - (fly.rect.left + fly.rect.width / 2);
  const dy = to.top + to.height / 2 - (fly.rect.top + fly.rect.height / 2);
  requestAnimationFrame(() => {
    node.style.transform = `translate(${dx}px, ${dy}px) scale(.45)`;
    node.style.opacity = "0";
  });
  setTimeout(() => { if (node.remove) node.remove(); }, 460);
}

function floatText(text, x, y, cls = "dmg") {
  if (!document.body || typeof document.createElement !== "function") return;
  const node = document.createElement("div");
  node.className = `float-text ${cls}`;
  node.textContent = text;
  node.style.left = `${x}px`;
  node.style.top = `${y}px`;
  document.body.appendChild(node);
  setTimeout(() => { if (node.remove) node.remove(); }, 950);
}

function centerOf(selector) {
  const el = document.querySelector(selector);
  if (!el || typeof el.getBoundingClientRect !== "function") {
    return { x: (window.innerWidth || 800) / 2, y: 200 };
  }
  const rect = el.getBoundingClientRect();
  return { x: rect.left + rect.width / 2, y: rect.top + rect.height / 2 };
}

function pulseElement(selector) {
  const el = document.querySelector(selector);
  if (!el) return;
  el.classList.remove("pulse");
  void el.offsetWidth;
  el.classList.add("pulse");
}

/* ---------- 结算时间线 ---------- */
function combatEvents(events) {
  const out = [];
  for (const event of events) {
    if (event.kind === "round") break;
    out.push(event);
  }
  return out.length ? out : null;
}

function startTimeline(events, pendingState) {
  app.timeline = { events, pendingState, index: 0, timer: null };
  app.busy = true;
  const el = $("timeline");
  el.innerHTML = '<div class="tl-head">本回合结算 · 点击跳过</div>';
  el.classList.remove("hidden");
  el.onclick = (event) => {
    event.stopPropagation();
    skipTimeline();
  };
  scheduleNextEvent();
}

function scheduleNextEvent() {
  const timeline = app.timeline;
  if (!timeline) return;
  if (timeline.index >= timeline.events.length) {
    timeline.timer = setTimeout(finishTimeline, REDUCED_MOTION ? 120 : 460);
    return;
  }
  const event = timeline.events[timeline.index];
  timeline.index += 1;
  appendTimelineRow(event);
  playEventFeedback(event);
  timeline.timer = setTimeout(scheduleNextEvent, REDUCED_MOTION ? 80 : 380);
}

function appendTimelineRow(event) {
  const el = $("timeline");
  if (typeof document.createElement !== "function") return;
  const row = document.createElement("div");
  row.className = `tl-row k-${event.kind}`;
  row.textContent = event.text;
  el.appendChild(row);
}

function playEventFeedback(event) {
  const env = centerOf("#env");
  const hp = centerOf(".hp");
  if (event.kind === "damage") {
    Sound.play("damage");
    if (event.value < 0) {
      app.displayHp = Math.max(0, (app.displayHp ?? app.data.hp) + event.value);
      updateHpBar();
      floatText(`${event.value}`, env.x, env.y, "dmg");
    }
    pulseElement("#env");
  } else if (event.kind === "toxin") {
    Sound.play("toxin");
    if (event.value < 0) {
      app.displayHp = Math.max(0, (app.displayHp ?? app.data.hp) + event.value);
      updateHpBar();
      floatText(`${event.value}`, hp.x, hp.y + 20, "toxin");
    }
    pulseElement("#chips");
  } else if (event.kind === "syndrome") {
    Sound.play("syndrome");
    floatText("证候 +1", env.x, env.y + 40, "syndrome");
    pulseElement("#chips");
  } else if (event.kind === "heal") {
    Sound.play("heal");
    if (event.value > 0) {
      app.displayHp = Math.min(app.data.max_hp, (app.displayHp ?? app.data.hp) + event.value);
      updateHpBar();
      floatText(`+${event.value}`, hp.x, hp.y, "heal");
    }
  } else if (event.kind === "win") {
    Sound.play("win");
  } else if (event.kind === "lose") {
    Sound.play("lose");
  }
}

function finishTimeline() {
  const timeline = app.timeline;
  if (!timeline) return;
  clearTimeout(timeline.timer);
  app.timeline = null;
  app.busy = false;
  applyState(timeline.pendingState);
  const el = $("timeline");
  el.classList.add("hidden");
  el.innerHTML = "";
  el.onclick = null;
  render();
}

function skipTimeline() {
  finishTimeline();
}

/* ---------- 配伍 ---------- */
async function refreshFormulaPlan() {
  const s = app.data;
  if (!s || !app.fusionMode) return;
  const token = ++app.formulaSeq;
  if (app.selected.length < 1) {
    app.formulaPlan = null;
    render();
    return;
  }
  try {
    const plan = await api(`/api/games/${s.game_id}/formula-plan`, {
      method: "POST",
      body: JSON.stringify({ indices: app.selected.slice() }),
    });
    if (token !== app.formulaSeq || !app.fusionMode) return;
    app.formulaPlan = plan;
    render();
  } catch (e) {
    if (token === app.formulaSeq) {
      app.formulaPlan = null;
      render();
      toast(e.message);
    }
  }
}

function confirmFormula() {
  const plan = app.formulaPlan;
  if (!plan || !plan.exact) {
    toast(plan && plan.error ? plan.error : "先凑齐一首方或一个药对");
    return;
  }
  const indices = app.selected.slice();
  app.formulaPlan = null;
  app.fusionMode = false;
  app.selected = [];
  app.formulaSeq += 1;
  act({ type: "formula", indices });
}

/* ---------- 交互 ---------- */
function onCardClick(index) {
  const s = app.data;
  if (!s) return;
  if (app.timeline) { skipTimeline(); return; }
  if (s.phase === "mulligan") {
    if (s.mulligans_left <= 0) { toast("本回合的换牌次数已用完"); return; }
    act({ type: "mulligan", index });
    return;
  }
  if (s.phase === "discard") {
    if (app.discardSel.includes(index)) {
      app.discardSel = app.discardSel.filter((item) => item !== index);
    } else {
      app.discardSel.push(index);
    }
    Sound.play("select");
    render();
    return;
  }
  if (s.phase !== "playing") return;
  if (s.fusion_card) { toast("配伍牌要先打出去"); return; }
  if (app.swapMode) {
    act({ type: "mulligan", index });
    return;
  }
  Sound.play("select");
  if (app.fusionMode) {
    if (app.selected.includes(index)) {
      app.selected = app.selected.filter((item) => item !== index);
    } else if (app.selected.length < 5) {
      app.selected.push(index);
    } else {
      toast("配伍最多选 5 张");
    }
    app.formulaPlan = null;
    app.formulaSeq += 1;
    render();
    refreshFormulaPlan();
    return;
  }
  app.selected = app.selected.includes(index) ? [] : [index];
  render();
}

function onAction(action) {
  const s = app.data;
  if (!s) return;
  if (app.timeline) { skipTimeline(); return; }
  switch (action) {
    case "start":
      return act({ type: "start" });
    case "play":
      if (app.selected.length === 1) {
        return act({ type: "play", index: app.selected[0] }, { fly: app.selected[0] });
      }
      break;
    case "fuse":
      app.fusionMode = true;
      app.swapMode = false;
      app.selected = [];
      app.formulaPlan = null;
      app.formulaSeq += 1;
      Sound.play("select");
      render();
      break;
    case "swap":
      app.swapMode = !app.swapMode;
      app.fusionMode = false;
      app.formulaPlan = null;
      app.selected = [];
      Sound.play("select");
      render();
      break;
    case "confirm-formula":
      return confirmFormula();
    case "cancel-fuse":
      app.fusionMode = false;
      app.selected = [];
      app.formulaPlan = null;
      app.formulaSeq += 1;
      render();
      break;
    case "play-fusion":
      return act({ type: "play_fusion" });
    case "end":
      return act({ type: "end" });
    case "confirm-discard":
      return act({ type: "discard", indices: app.discardSel.slice() });
    case "restart":
      return newGameAndPlay(app.data && app.data.constitution ? app.data.constitution.name : null);
    case "home":
      return goHome();
  }
}

/* ---------- 渲染 ---------- */
function render() {
  const s = app.data;
  if (!s || app.view !== "game") return;
  renderTop(s);
  renderEnv(s);
  renderPreview(s);
  renderPlayed(s);
  renderHand(s);
  renderActions(s);
  renderStats(s);
  renderLog(s);
  renderOverlay(s);
  applyAtmosphere(s);

  if (app.lastRound !== null && app.lastRound !== s.round) {
    const env = $("env");
    env.classList.add("enter");
    setTimeout(() => env.classList.remove("enter"), 360);
  }
  app.lastRound = s.round;
}

function setAtmosphereVar(name, value) {
  if (document.body.style && typeof document.body.style.setProperty === "function") {
    document.body.style.setProperty(name, value);
  }
}

function applyAtmosphere(s) {
  const ratio = s.hp / Math.max(1, s.max_hp);
  const body = document.body;
  body.classList.toggle("dmg-1", ratio <= 0.6);
  body.classList.toggle("dmg-2", ratio <= 0.3);
  body.classList.toggle("tox-high", s.toxin >= 2);
  body.classList.toggle("syn-1", s.syndrome >= 1);
  body.classList.toggle("syn-2", s.syndrome >= 2);
  body.classList.toggle("is-over", !!s.over);
  body.classList.toggle("is-win", !!s.over && !!s.won);
  setAtmosphereVar("--decay", (1 - ratio).toFixed(3));
  setAtmosphereVar("--tox", Math.min(1, s.toxin / 3).toFixed(3));
  setAtmosphereVar("--syn", Math.min(1, s.syndrome / 2).toFixed(3));
}

function resetAtmosphere() {
  const body = document.body;
  ["dmg-1", "dmg-2", "tox-high", "syn-1", "syn-2", "is-over", "is-win"]
    .forEach((name) => body.classList.remove(name));
  setAtmosphereVar("--decay", "0");
  setAtmosphereVar("--tox", "0");
  setAtmosphereVar("--syn", "0");
}

function renderTop(s) {
  $("roundLabel").textContent = `第 ${s.round} / ${s.rounds} 回合`;
  updateHpBar();
  const pips = Array.from(
    { length: s.ap_max },
    (_, index) => `<span class="pip ${index < s.ap ? "on" : ""}"></span>`
  ).join("");
  const constitutionChip = s.constitution
    ? `<span class="chip constitution" title="${esc(s.constitution.desc)} 代价：${esc(s.constitution.downside)}">${esc(s.constitution.name)}</span>`
    : "";
  $("chips").innerHTML = `${constitutionChip}
    <span class="chip toxin">药毒 ${s.toxin}</span>
    <span class="chip syndrome">证候 ${s.syndrome}</span>
    <span class="chip ap">行动点 ${s.ap}/${s.ap_max}<span class="pips">${pips}</span></span>`;
}

function renderEnv(s) {
  const coveredNow = new Set(
    s.env.symptoms.filter((symptom) => symptom.covered).map((symptom) => symptom.effect)
  );
  const newlyCovered = [...coveredNow].filter((effect) => !app.lastCovered.has(effect));
  app.lastCovered = coveredNow;
  const rows = s.env.symptoms.map((symptom) => `
    <div class="symptom">
      <span class="symptom-name">${esc(symptom.name)}</span>
      <span class="arrow">→</span>
      ${tagHtml(symptom.effect, true)}
      ${symptom.covered
        ? `<span class="covered-mark ${newlyCovered.includes(symptom.effect) ? "pop" : ""}"><span class="dot"></span>已覆盖</span>`
        : ""}
    </div>`).join("");
  $("env").innerHTML = `
    <div class="env-head">
      <span class="env-name">${esc(s.env.name)}${s.env.enhanced ? "（强化）" : ""}</span>
      <span class="env-stage">阶段 ${s.env.stage}</span>
    </div>
    ${s.env.taboo ? `<div class="env-taboo">误治忌：${esc(s.env.taboo)}</div>` : ""}${rows}`;
}

function renderPreview(s) {
  let text = "";
  if (app.timeline) {
    text = "结算中……点击或按空格跳过";
  } else if (s.phase === "mulligan") {
    text = `换牌窗口：点手牌弃 1 抽 1（剩 ${s.mulligans_left} 次），或直接开始出牌`;
  } else if (s.phase === "discard") {
    const need = s.hand.length - 7;
    text = `手牌超过上限：点选 ${need} 张弃掉（已选 ${app.discardSel.length}）`;
  } else if (s.fusion_card) {
    text = `待打出：${s.fusion_card.name}（毒 ${s.fusion_card.toxin}）`;
    if (s.fusion_bonus) {
      text += ` · 方效「${s.fusion_bonus.name}」：${s.fusion_bonus.text}`;
    }
  } else if (app.swapMode) {
    text = `换牌模式：点一张手牌弃 1 抽 1（本回合还剩 ${s.mulligans_left} 次）`;
  } else if (app.fusionMode) {
    if (app.selected.length < 1) {
      text = "配伍：选 2~5 张手牌，匹配方剂或药对";
    } else if (!app.formulaPlan) {
      text = "正在匹配方剂或药对……";
    } else if (app.formulaPlan.exact) {
      const exact = app.formulaPlan.exact;
      text = `配伍：${exact.name}（${exact.kind} · ${exact.source}）· 毒 ${exact.toxin} · 方效「${exact.bonus.name}」：${exact.bonus.text}`;
      if (exact.preview) {
        text += ` · 覆盖 ${exact.preview.covered}/2 · 伤害 ${exact.preview.damage} · 攻心 ${exact.preview.heart_attack}`;
      }
    } else if (app.formulaPlan.candidates && app.formulaPlan.candidates.length) {
      const cand = app.formulaPlan.candidates[0];
      text = `还差：${cand.missing.join("、") || "—"} → ${cand.kind}《${cand.name}》`;
    } else {
      text = "无对应方剂或药对";
    }
  } else {
    const index = app.selected.length ? app.selected[0] : app.hoverIndex;
    const card = index != null ? s.hand.find((item) => item.index === index) : null;
    if (card && card.forbidden_with && card.forbidden_with.length) {
      text = `十八反：${card.name} 与 ${card.forbidden_with.join("、")} 同用会直接死亡`;
    } else if (card && card.preview) {
      text = `${card.name}：覆盖 ${card.preview.covered}/2 · 伤害 ${card.preview.damage} · 攻心 ${card.preview.heart_attack}`;
    } else {
      text = `本回合覆盖 ${s.summary.covered}/2 · 环境伤害 ${s.summary.damage} · 药毒 ${s.toxin}`;
    }
  }
  $("preview").textContent = text;
}

function renderPlayed(s) {
  const chips = s.played.map((card) => tagHtml(card.name, false, card.effects[0])).join("");
  $("played").innerHTML = `<span class="played-label">本回合已出</span>${chips || '<span class="played-label">（还没出牌）</span>'}`;
}

function renderHand(s) {
  const canSwap = app.swapMode && s.phase === "playing";
  const canMulligan = (s.phase === "mulligan" && s.mulligans_left > 0) || canSwap;
  const fans = CardView.fanLayout(s.hand.length);
  $("hand").innerHTML = s.hand.map((card, index) => {
    const selected = app.selected.includes(card.index) || app.discardSel.includes(card.index);
    const taboo = s.env.taboo && (card.tags || []).includes(s.env.taboo);
    const forbidden = (card.forbidden_with || []).length > 0;
    const badge = `${canMulligan ? '<span class="discard-badge">弃</span>' : ""}${taboo ? '<span class="taboo-badge">忌</span>' : ""}${forbidden ? '<span class="forbidden-badge">反</span>' : ""}`;
    return CardView.cardHtml(card, {
      selected,
      badge,
      dim: s.over,
      data: { index: card.index },
      fan: fans[index],
    });
  }).join("");
  applyHandFocus();
}

function applyHandFocus() {
  const hand = $("hand");
  if (!hand.querySelectorAll) return;
  const cards = [...hand.querySelectorAll(".card")];
  let focus = app.hoverIndex;
  if (focus != null && !cards.some((card) => Number(card.dataset.index) === focus)) {
    app.hoverIndex = null;
    focus = null;
  }
  if (focus == null) {
    focus = app.selected.length ? app.selected[0] : (app.discardSel.length ? app.discardSel[0] : null);
  }
  const focusIndex = focus == null
    ? -1
    : cards.findIndex((card) => Number(card.dataset.index) === focus);
  CardView.applyHandFocus(hand, focusIndex);
}

function renderActions(s) {
  const locked = !!app.timeline;
  const buttons = [];
  if (s.over) {
    buttons.push({ id: "restart", label: "再来一局", primary: true });
  } else if (s.phase === "discard") {
    const need = s.hand.length - 7;
    buttons.push({
      id: "confirm-discard",
      label: `确认弃牌 ${app.discardSel.length}/${need}`,
      primary: true,
      disabled: locked || app.discardSel.length !== need,
    });
  } else if (s.phase === "mulligan") {
    buttons.push({ id: "start", label: "开始出牌", primary: true, disabled: locked });
  } else if (s.fusion_card) {
    buttons.push({ id: "play-fusion", label: `打出${s.fusion_card.kind || "方剂"}`, primary: true, disabled: locked });
  } else if (app.fusionMode) {
    buttons.push({
      id: "confirm-formula",
      label: "确认配伍",
      primary: true,
      disabled: locked || !app.formulaPlan || !app.formulaPlan.exact,
    });
    buttons.push({ id: "cancel-fuse", label: "取消", cancel: true, disabled: locked });
  } else {
    buttons.push({
      id: "play",
      label: "出牌",
      primary: true,
      disabled: locked || !s.can.play || app.selected.length !== 1,
    });
    if (s.can.mulligan) {
      buttons.push({
        id: "swap",
        label: `弃1抽1 · ${s.mulligans_left}`,
        disabled: locked || app.fusionMode,
      });
    }
    buttons.push({ id: "fuse", label: "配伍", disabled: locked || !s.can.fuse });
    buttons.push({ id: "end", label: "结束回合", disabled: locked || !s.can.end });
  }
  $("actions").innerHTML = buttons.map((button) => `
    <button class="btn ${button.primary ? "primary" : ""} ${button.cancel ? "cancel" : ""}"
            data-action="${button.id}" ${button.disabled ? "disabled" : ""}>${button.label}</button>`).join("");
}

function renderStats(s) {
  $("stats").innerHTML = `
    <h3>对局</h3>
    <div class="stat-row"><span>生命</span><b>${s.hp} / ${s.max_hp}</b></div>
    <div class="stat-row"><span>药毒</span><b>${s.toxin} / 3</b></div>
    <div class="stat-row"><span>证候</span><b>${s.syndrome} / 2</b></div>
    <div class="stat-row"><span>行动点</span><b>${s.ap} / ${s.ap_max}</b></div>
    <div class="stat-row"><span>牌库</span><b>${s.deck}</b></div>
    <div class="stat-row"><span>弃牌堆</span><b>${s.discard}</b></div>
    <div class="stat-row"><span>阶段</span><b>${s.env.stage} / 3</b></div>
    <div class="stat-row"><span>配伍</span><b>${s.fusion_used ? "本局已用" : "可用"}</b></div>`;
}

function renderLog(s) {
  const rows = s.log.slice().reverse().map((event) => `
    <div class="log-row k-${esc(event.kind)}">${esc(event.text)}</div>`).join("");
  $("log").innerHTML = `<h3>事件</h3>${rows || '<div class="log-row">还没有事件</div>'}`;
}

function renderOverlay(s) {
  const overlay = $("overlay");
  if (s.over) {
    const title = s.death_cause === "forbidden"
      ? "十八反身亡"
      : (s.won ? "九回合存活" : "生命耗尽");
    overlay.innerHTML = `
      <div class="modal">
        <h2 class="${s.won ? "win" : "lose"}">${title}</h2>
        <div class="rows">
          <div class="row">坚持回合：${s.round} / ${s.rounds}</div>
          <div class="row">剩余生命：${s.hp} / ${s.max_hp}</div>
          <div class="row">药毒：${s.toxin}　证候：${s.syndrome}</div>
          ${s.death_pair ? `<div class="row danger">十八反：${s.death_pair.map(esc).join(" + ")}</div>` : ""}
        </div>
        <div class="footer">
          <button class="btn" data-action="home">返回主菜单</button>
          <button class="btn primary" data-action="restart">再来一局</button>
        </div>
      </div>`;
    overlay.classList.remove("hidden");
    return;
  }
  overlay.classList.add("hidden");
  overlay.innerHTML = "";
}

function renderSoundToggle() {
  for (const id of ["soundToggle", "btnSoundHome"]) {
    const button = $(id);
    if (!button) continue;
    button.textContent = Sound.isEnabled() ? "音效 开" : "音效 关";
    button.classList.toggle("off", !Sound.isEnabled());
  }
}

function toggleSound() {
  Sound.setEnabled(!Sound.isEnabled());
  renderSoundToggle();
}

/* ---------- 绑定 ---------- */
$("hand").addEventListener("click", (event) => {
  const card = event.target.closest(".card");
  if (card) onCardClick(Number(card.dataset.index));
});

$("hand").addEventListener("pointerover", (event) => {
  const card = event.target.closest(".card");
  if (!card) return;
  app.hoverIndex = Number(card.dataset.index);
  applyHandFocus();
  renderPreview(app.data);
});

$("hand").addEventListener("pointerout", (event) => {
  const card = event.target.closest(".card");
  if (!card) return;
  if (event.relatedTarget && event.relatedTarget.closest && event.relatedTarget.closest(".card")) return;
  app.hoverIndex = null;
  applyHandFocus();
  renderPreview(app.data);
});

$("hand").addEventListener("pointerleave", () => {
  app.hoverIndex = null;
  applyHandFocus();
  renderPreview(app.data);
});

$("actions").addEventListener("click", (event) => {
  const button = event.target.closest("button[data-action]");
  if (button && !button.disabled) onAction(button.dataset.action);
});

$("overlay").addEventListener("click", (event) => {
  const homeButton = event.target.closest("button[data-home-action]");
  if (homeButton) {
    onHomeAction(homeButton.dataset.homeAction, homeButton.dataset);
    return;
  }
  const actionButton = event.target.closest("button[data-action]");
  if (actionButton && !actionButton.disabled) {
    onAction(actionButton.dataset.action);
    return;
  }
});

$("soundToggle").addEventListener("click", (event) => {
  event.stopPropagation();
  toggleSound();
});

$("menuButton").addEventListener("click", (event) => {
  event.stopPropagation();
  goHome();
});

$("btnStart").addEventListener("click", () => startGame());
const tutorialButton = $("btnTutorial");
if (tutorialButton) {
  tutorialButton.addEventListener("click", () => { location.href = "/static/tutorial.html?v=9"; });
}
$("btnContinue").addEventListener("click", () => continueGame());
$("btnHelp").addEventListener("click", () => {
  app.homeModal = "help";
  renderHomeOverlay();
});
$("btnSoundHome").addEventListener("click", () => toggleSound());

document.addEventListener("pointerdown", () => Sound.unlock(), { once: true });

document.addEventListener("keydown", (event) => {
  if (app.view !== "game") {
    if (event.key === "Escape" && app.homeModal) {
      app.homeModal = null;
      renderHomeOverlay();
    }
    return;
  }
  if (app.timeline) {
    if (["Space", "Enter", "Escape"].includes(event.code) || event.key === "Escape") {
      event.preventDefault();
      skipTimeline();
    }
    return;
  }
  if (event.key === "Escape") {
    app.selected = [];
    app.fusionMode = false;
    app.formulaPlan = null;
    app.formulaSeq += 1;
    app.swapMode = false;
    render();
    return;
  }
  if (/^Digit[1-7]$/.test(event.code)) {
    const index = Number(event.code.slice(5)) - 1;
    if (app.data && index < app.data.hand.length) onCardClick(index);
    return;
  }
  if (event.code === "Enter") {
    if (!app.data) return;
    if (app.data.phase === "mulligan") act({ type: "start" });
    else if (app.selected.length === 1) onAction("play");
    return;
  }
  if (event.code === "KeyF") {
    if (app.data && app.data.phase === "playing" && !app.data.fusion_card && !app.fusionMode) {
      onAction("fuse");
    }
    return;
  }
  if (event.code === "Space") {
    event.preventDefault();
    if (app.data && app.data.phase === "playing") onAction("end");
  }
});

renderSoundToggle();
boot();
