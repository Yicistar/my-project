/* 卡牌视图共用模块：正式局和教程共用同一套卡牌 HTML、功效颜色、扇形与让位。 */
(function (global) {
  "use strict";

  const EFFECT_COLORS = {
    "解表散寒": "#367660",
    "清热": "#b2463a",
    "祛湿": "#a87a30",
    "止咳化痰": "#486a94",
    "补气": "#ac7034",
    "调和": "#765c94",
  };

  function esc(value) {
    return String(value).replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[c]));
  }

  function effectColor(effect) {
    return EFFECT_COLORS[effect] || "#8a7a68";
  }

  function tagHtml(text, big = false, colorKey = null) {
    return `<span class="tag ${big ? "big" : ""}" style="--fx:${effectColor(colorKey || text)}">${esc(text)}</span>`;
  }

  function fanLayout(count) {
    const center = (count - 1) / 2;
    const maxAngle = count <= 2 ? 3 : count <= 5 ? 6 : 8;
    const step = center > 0 ? maxAngle / center : 0;
    return Array.from({ length: count }, (_, index) => {
      const offset = index - center;
      return {
        rot: count > 1 ? offset * step : 0,
        lift: Math.abs(offset) * 4,
      };
    });
  }

  function cardHtml(card, options = {}) {
    const {
      selected = false,
      badge = "",
      dim = false,
      data = {},
      fan = { rot: 0, lift: 0 },
    } = options;
    const attrs = Object.entries(data)
      .map(([key, value]) => `data-${key}="${esc(value)}"`)
      .join(" ");
    const tags = card.effects.map((effect) => tagHtml(effect)).join("");
    const props = (card.tags || []).map((tag) => `<span class="prop">${esc(tag)}</span>`).join("");
    return `<div class="card ${selected ? "selected" : ""} ${dim ? "dim" : ""}" ${attrs}
      style="--fx:${effectColor(card.effects[0])};--rot:${Number(fan.rot || 0).toFixed(1)}deg;--lift:${Number(fan.lift || 0).toFixed(0)}px">
      <span class="strip"></span>${badge}
      <span class="name">${esc(card.name)}</span>
      <span class="tags">${tags}</span>
      <span class="props">${props}</span>
      <span class="kind">${esc(card.kind)}</span>
      <span class="toxin ${card.toxin ? "has" : ""}">毒 ${card.toxin}</span>
    </div>`;
  }

  function applyHandFocus(hand, focusIndex) {
    if (!hand || !hand.querySelectorAll) return;
    [...hand.querySelectorAll(".card")].forEach((card, index) => {
      card.classList.toggle("shift-left", focusIndex >= 0 && index < focusIndex);
      card.classList.toggle("shift-right", focusIndex >= 0 && index > focusIndex);
    });
  }

  global.CardView = { esc, effectColor, tagHtml, cardHtml, fanLayout, applyHandFocus };
})(window);
