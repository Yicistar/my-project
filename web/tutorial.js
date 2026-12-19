/* 新手教程：连续 3 回合、固定牌序；不写正式局存档。 */
"use strict";

const $ = (id) => document.getElementById(id);
const CardView = window.CardView;
const { tagHtml } = CardView;

const CARDS = {
  桂枝: { name: "桂枝", effects: ["解表散寒", "调和"], toxin: 0, kind: "功效", harmonizer: false },
  桔梗: { name: "桔梗", effects: ["止咳化痰"], toxin: 0, kind: "功效", harmonizer: false },
  麻黄: { name: "麻黄", effects: ["解表散寒", "止咳化痰"], toxin: 2, kind: "峻药", harmonizer: false },
  黄芩: { name: "黄芩", effects: ["清热"], toxin: 1, kind: "功效", harmonizer: false },
  茯苓: { name: "茯苓", effects: ["祛湿"], toxin: 0, kind: "功效", harmonizer: false },
  甘草: { name: "甘草", effects: ["调和"], toxin: 0, kind: "调和", harmonizer: true },
  附子: { name: "附子", effects: ["补气", "解表散寒"], toxin: 3, kind: "峻药", harmonizer: false },
  白术: { name: "白术", effects: ["祛湿", "补气"], toxin: 0, kind: "功效", harmonizer: false },
};

const ENVS = {
  风寒袭表: {
    name: "风寒袭表", stage: 1, enhanced: false,
    symptoms: [
      { name: "恶寒", effect: "解表散寒" },
      { name: "咳嗽", effect: "止咳化痰" },
    ],
  },
  寒湿困脾: {
    name: "寒湿困脾", stage: 2, enhanced: true,
    symptoms: [
      { name: "恶寒", effect: "解表散寒" },
      { name: "腹泻", effect: "祛湿" },
    ],
  },
};

const ROUNDS = [
  {
    round: 1, env: "风寒袭表", hand: ["桂枝", "桔梗", "甘草"],
    short: "全覆盖 0 伤害",
    goal: "打出桂枝 + 桔梗，覆盖恶寒和咳嗽，然后结束回合。",
    hint: "桂枝→解表散寒，桔梗→止咳化痰。两个症状都覆盖 = 0 伤害。",
  },
  {
    round: 2, env: "寒湿困脾", hand: ["麻黄", "黄芩", "甘草"],
    short: "药毒 + 证候",
    goal: "这回合无法全覆盖：打出麻黄 + 黄芩，把药毒堆到 3，再结束回合。",
    hint: "麻黄毒 2 + 黄芩毒 1 = 3；漏掉腹泻会叠证候，毒 ≥3 会攻心。",
  },
  {
    round: 3, env: "寒湿困脾", hand: ["附子", "白术"],
    short: "配伍药对",
    goal: "选附子 + 白术，依次点「配伍」→「打出配伍」，做到全覆盖，再结束回合。",
    hint: "附子+白术是固定药对，保留全部功效（祛湿、补气、解表）。方效「温阳健脾」：本回合已覆盖「祛湿」时，回复 1 点生命。",
  },
];

let state = { hp: 18, maxHp: 18, toxin: 0, syndrome: 0 };

function effectsOf(cards) {
  const out = new Set();
  for (const card of cards) for (const effect of card.effects) out.add(effect);
  return out;
}

function coverage(env, effects) {
  return env.symptoms.filter((symptom) => effects.has(symptom.effect)).length;
}

function damageFor(cov, syndrome) {
  if (cov >= 2) return 0;
  return cov === 1 ? 2 + syndrome : 3 + syndrome;
}

function startRound(round) {
  const config = ROUNDS[round - 1];
  state.round = round;
  state.config = config;
  state.env = ENVS[config.env];
  state.hand = config.hand.map((name) => CARDS[name]);
  state.ap = 2;
  state.played = [];
  state.selected = [];
  state.fusion = null;
  state.fusionUsed = false;
  state.healed = 0;
  state.hover = null;
  state.done = false;
  state.hint = config.hint;
  state.log = [`第 ${round} 回合 · ${state.env.name}`];
  state.snapshot = makeSnapshot();
  $("overlay").classList.add("hidden");
  $("overlay").innerHTML = "";
  render();
}

function makeSnapshot() {
  return {
    hp: state.hp,
    toxin: state.toxin,
    syndrome: state.syndrome,
    ap: state.ap,
    hand: [...state.hand],
    played: [],
    fusion: null,
    fusionUsed: false,
    healed: 0,
    hint: state.config.hint,
    log: [...state.log],
  };
}

function restoreSnapshot() {
  const snap = state.snapshot;
  state.hp = snap.hp;
  state.toxin = snap.toxin;
  state.syndrome = snap.syndrome;
  state.ap = snap.ap;
  state.hand = [...snap.hand];
  state.played = [];
  state.selected = [];
  state.fusion = null;
  state.fusionUsed = false;
  state.healed = 0;
  state.hover = null;
  state.hint = snap.hint;
  state.log = [...snap.log, "重试本回合"];
  state.done = false;
  $("overlay").classList.add("hidden");
  $("overlay").innerHTML = "";
  render();
}

function resetRun() {
  state = { hp: 18, maxHp: 18, toxin: 0, syndrome: 0 };
  startRound(1);
}

function addLog(text, kind = "") {
  state.log.push({ text, kind });
}

function render() {
  if (!state || state.done) return;
  const env = state.env;
  const effects = effectsOf(state.played);
  const cov = coverage(env, effects);
  const dmg = damageFor(cov, state.syndrome);
  const toxinAtEnd = state.toxin;

  $("vitals").innerHTML =
    `生命 <b class="${state.hp <= 6 ? "danger" : ""}">${state.hp}/${state.maxHp}</b>` +
    ` · 药毒 <b>${state.toxin}</b> · 证候 <b>${state.syndrome}</b> · 行动点 <b>${state.ap}</b>`;
  $("roundLabel").textContent = `第 ${state.round} / 3 回合`;
  $("goalShort").textContent = state.config.short;

  $("env").innerHTML = `
    <div class="env-head">
      <span class="env-name">${env.name}</span>
      <span class="env-stage">${env.enhanced ? "强化 · " : ""}第 ${env.stage} 阶段</span>
    </div>
    ${env.symptoms.map((symptom) => {
      const covered = effects.has(symptom.effect);
      return `<div class="symptom">
        <span class="symptom-name">${symptom.name}</span>
        <span class="arrow">→</span>
        ${tagHtml(symptom.effect)}
        ${covered ? '<span class="covered-mark"><span class="dot"></span>已覆盖</span>' : ""}
      </div>`;
    }).join("")}`;

  const attackRisk = toxinAtEnd >= 3 ? (cov === 0 ? 2 : 1) : 0;
  $("preview").textContent =
    `覆盖 ${cov} / 2 · 环境伤害 ${dmg} · 药毒 ${toxinAtEnd}` +
    (attackRisk ? `（结束会攻心 ${attackRisk}）` : "") +
    ` · 行动点 ${state.ap}`;

  $("played").innerHTML = state.played.length
    ? `<span class="played-label">本回合已出</span>${state.played.map((card) =>
        tagHtml(card.name, false, card.effects[0])).join("")}`
    : `<span class="played-label">本回合还没出牌</span>`;

  renderHand();
  renderActions();
  renderPanel();
}

function renderHand() {
  const fans = CardView.fanLayout(state.hand.length);
  $("hand").innerHTML = state.hand.map((card, index) => {
    const selected = state.selected.some((item) => item.name === card.name);
    return CardView.cardHtml(card, {
      selected,
      data: { name: card.name },
      fan: fans[index],
    });
  }).join("");
  applyHandFocus();
}

function applyHandFocus() {
  const hand = $("hand");
  if (!hand.querySelectorAll) return;
  const cards = [...hand.querySelectorAll(".card")];
  const focusName = state.hover || (state.selected[0] && state.selected[0].name);
  const focusIndex = cards.findIndex((card) => card.dataset.name === focusName);
  if (focusIndex < 0) state.hover = null;
  CardView.applyHandFocus(hand, focusIndex);
}

function renderActions() {
  if (state.fusion) {
    $("actions").innerHTML = `
      <button class="btn primary" data-action="playFusion">打出配伍</button>
      <button class="btn" data-action="retry">重试本回合</button>`;
    return;
  }
  const playDisabled = state.selected.length !== 1 || state.ap < 1;
  const buttons = [`<button class="btn primary" data-action="play" ${playDisabled ? "disabled" : ""}>出牌</button>`];
  if (state.round === 3) {
    const fuseDisabled = state.selected.length < 2 || state.ap < 2;
    buttons.push(`<button class="btn" data-action="fuse" ${fuseDisabled ? "disabled" : ""}>配伍</button>`);
  }
  buttons.push(`<button class="btn" data-action="end">结束回合</button>`);
  buttons.push(`<button class="btn" data-action="retry">重试本回合</button>`);
  $("actions").innerHTML = buttons.join("");
}

function renderPanel() {
  $("goal").textContent = state.config.goal;
  $("hint").textContent = state.hint;
  $("log").innerHTML = state.log.slice(-9).map((item) =>
    `<div class="log-item ${item.kind || ""}">${item.text}</div>`).join("");
}

function endRound() {
  if (state.done) return;
  if (state.fusion) {
    state.hint = "配伍牌还没打出去，先点「打出配伍」。";
    render();
    return;
  }
  const env = state.env;
  const cov = coverage(env, effectsOf(state.played));
  const damage = damageFor(cov, state.syndrome);
  state.hp -= damage;
  let stacked = false;
  if (env.enhanced && cov <= 1 && state.syndrome < 2) {
    state.syndrome += 1;
    stacked = true;
  }
  let attack = 0;
  if (state.toxin >= 3) {
    attack = cov === 0 ? 2 : 1;
    state.hp -= attack;
    state.toxin = Math.max(0, state.toxin - 3);
  }
  addLog(`结算：覆盖 ${cov}/2 · 伤害 ${damage}${stacked ? " · 证候 +1" : ""}${attack ? ` · 攻心 ${attack}` : ""}`, attack ? "hit" : "");

  const pass = state.hp > 0 && roundPassed({ cov, damage, attack, stacked });
  state.done = true;
  showSummary({ cov, damage, attack, stacked, pass });
}

function roundPassed(result) {
  if (state.round === 1) return result.cov === 2 && result.damage === 0;
  if (state.round === 2) return result.attack > 0 && result.stacked;
  return state.fusionUsed && result.cov === 2 && result.damage === 0;
}

function showSummary(result) {
  const death = state.hp <= 0;
  const pass = result.pass && !death;
  const rows = [
    `<div class="row k-damage">环境伤害 ${result.damage}（覆盖 ${result.cov}/2）</div>`,
  ];
  if (result.stacked) rows.push('<div class="row k-syndrome">证候 +1（强化环境未全覆盖，后续环境伤害 +1）</div>');
  if (result.attack) rows.push(`<div class="row k-toxin">攻心 ${result.attack}（药毒 ≥3，然后毒 −3）</div>`);
  if (state.healed) rows.push('<div class="row k-heal">方效「温阳健脾」：回 1 血</div>');
  rows.push(`<div class="row">生命 ${state.hp} / ${state.maxHp} · 药毒 ${state.toxin} · 证候 ${state.syndrome}</div>`);

  let title;
  if (death) title = "生命归零";
  else if (pass && state.round === 3) title = "教程完成";
  else if (pass) title = `第 ${state.round} 回合完成`;
  else title = `第 ${state.round} 回合未达标`;

  let body;
  if (death) body = "本回合失败。重试本回合会回到回合开始，不会从头再来。";
  else if (pass && state.round === 1) body = "全覆盖 = 0 伤害。下一回合开始，生命和药毒会带过去。";
  else if (pass && state.round === 2) body = "漏掉腹泻叠了证候，药毒 3 触发攻心；毒已经 −3。";
  else if (pass && state.round === 3) body = "配伍保留全部功效，全覆盖；方效「温阳健脾」回了 1 血。";
  else body = state.round === 1
    ? "还没覆盖两个症状：桂枝管恶寒，桔梗管咳嗽。"
    : state.round === 2
      ? (result.attack === 0 ? `药毒只有 ${state.toxin}，没到 3：麻黄 + 黄芩都要打。` : "强化环境没全覆盖才会叠证候。")
      : "本关要求选附子 + 白术药对，并做到全覆盖。";

  const buttons = [];
  if (pass && state.round < 3) {
    buttons.push('<button class="btn primary" data-action="nextRound">下一回合</button>');
  } else if (pass && state.round === 3) {
    buttons.push('<button class="btn" data-action="again">再玩一次</button>');
    buttons.push('<button class="btn primary" data-action="home">回主菜单</button>');
  } else {
    buttons.push('<button class="btn primary" data-action="retry">重试本回合</button>');
    buttons.push('<button class="btn" data-action="again">重开教程</button>');
  }

  $("overlay").classList.remove("hidden");
  $("overlay").innerHTML = `
    <div class="modal">
      <h2 class="${pass ? "win" : "lose"}">${title}</h2>
      <div class="rows">${rows.join("")}</div>
      <p class="sub">${body}</p>
      <div class="footer">${buttons.join("")}</div>
    </div>`;
}

$("hand").addEventListener("click", (event) => {
  const card = event.target.closest(".card");
  if (!card || state.done || state.fusion) return;
  const picked = state.hand.find((item) => item.name === card.dataset.name);
  if (!picked) return;
  if (state.selected.some((item) => item.name === picked.name)) {
    state.selected = state.selected.filter((item) => item.name !== picked.name);
  } else {
    state.selected.push(picked);
  }
  render();
});

$("hand").addEventListener("pointerover", (event) => {
  const card = event.target.closest(".card");
  if (!card) return;
  state.hover = card.dataset.name;
  applyHandFocus();
});

$("hand").addEventListener("pointerout", (event) => {
  const card = event.target.closest(".card");
  if (!card) return;
  if (event.relatedTarget && event.relatedTarget.closest && event.relatedTarget.closest(".card")) return;
  state.hover = null;
  applyHandFocus();
});

$("hand").addEventListener("pointerleave", () => {
  state.hover = null;
  applyHandFocus();
});

$("actions").addEventListener("click", (event) => {
  const button = event.target.closest("[data-action]");
  if (!button || button.disabled || state.done) return;
  const action = button.dataset.action;

  if (action === "play") {
    const card = state.selected[0];
    if (!card || state.ap < 1) return;
    state.hand = state.hand.filter((item) => item !== card);
    state.played.push(card);
    state.selected = [];
    state.ap -= 1;
    state.toxin += card.toxin;
    addLog(`打出 ${card.name}（毒 ${card.toxin}）`);
    render();
    return;
  }

  if (action === "fuse") {
    if (state.round !== 3 || state.selected.length !== 2 || state.ap < 2) return;
    const cards = state.selected.slice();
    const effects = [...effectsOf(cards)];
    const harmonizers = cards.filter((card) => card.harmonizer).length;
    state.fusion = {
      name: cards.map((card) => card.name).join("+"),
      effects,
      toxin: Math.max(0, Math.max(...cards.map((card) => card.toxin)) - harmonizers),
      kind: "药对",
      bonusName: "温阳健脾",
      bonusText: "本回合已覆盖「祛湿」时，回复 1 点生命。",
    };
    for (const card of cards) {
      state.hand = state.hand.filter((item) => item !== card);
    }
    state.selected = [];
    state.ap -= 1;
    state.fusionUsed = true;
    addLog(`配伍：${state.fusion.name} · 功效 ${effects.join("、")} · 毒 ${state.fusion.toxin} · 方效「温阳健脾」`, "good");
    render();
    return;
  }

  if (action === "end") {
    endRound();
    return;
  }

  if (action === "retry") {
    restoreSnapshot();
    return;
  }

  if (action === "playFusion") {
    if (!state.fusion || state.ap < 1) return;
    const fusion = state.fusion;
    state.played.push(fusion);
    state.ap -= 1;
    state.toxin += fusion.toxin;
    state.fusion = null;
    addLog(`打出配伍 ${fusion.name}（毒 ${fusion.toxin}）`);
    if (effectsOf(state.played).has("祛湿") && state.env.symptoms.some((s) => s.effect === "祛湿")) {
      state.hp = Math.min(state.maxHp, state.hp + 1);
      state.healed = 1;
      addLog("方效「温阳健脾」：回 1 血", "good");
    }
    render();
  }
});

$("overlay").addEventListener("click", (event) => {
  const action = event.target.closest("[data-action]");
  if (!action || action.disabled) return;
  const name = action.dataset.action;

  if (name === "retry") {
    restoreSnapshot();
    return;
  }
  if (name === "nextRound") {
    startRound(state.round + 1);
    return;
  }
  if (name === "again") {
    resetRun();
    return;
  }
  if (name === "home") {
    location.href = "/";
  }
});

resetRun();
