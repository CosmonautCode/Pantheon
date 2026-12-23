// A small scene and a colour for each built-in scenario card on the Scenarios page.
// Each scene is an SVG 360 x 120. A scenario of the player's own gets its map preview instead.
"use strict";
window.ScenarioArt = (() => {
  const svg = (body) => `<svg viewBox="0 0 360 120" preserveAspectRatio="xMidYMid slice" aria-hidden="true">${body}</svg>`;
  const house = (x, y, w, h, wall, roof, win = "#ffd27a") =>
    `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${wall}"/><path d="M${x - 3} ${y} L${x + w / 2} ${y - h * 0.55} L${x + w + 3} ${y} Z" fill="${roof}"/>` +
    `<rect x="${x + w * 0.2}" y="${y + h * 0.3}" width="${w * 0.22}" height="${h * 0.28}" fill="${win}"/><rect x="${x + w * 0.58}" y="${y + h * 0.45}" width="${w * 0.22}" height="${h * 0.55}" fill="${roof}"/>`;
  const sky = (id, top, bottom) => `<defs><linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${top}"/><stop offset="1" stop-color="${bottom}"/></linearGradient></defs><rect width="360" height="120" fill="url(#${id})"/>`;

  const SCENES = {
    "last-light": {
      tint: "#e0714f",
      art: () => svg(sky("ll", "#2a1430", "#c4553a") +
        `<circle cx="70" cy="92" r="26" fill="#f2a052"/>` +
        house(150, 78, 26, 18, "#2a1822", "#1c1018", "#f2c06a") + house(190, 82, 22, 14, "#2a1822", "#1c1018", "#3a2430") +
        `<path d="M0 98 Q60 84 120 92 T240 88 T360 94 V120 H0 Z" fill="#1c1018"/>` +  // over the houses' feet: they stand in the hill
        `<path d="M262 30 L230 98 L300 98 Z" fill="#f6dca0" opacity="0.16"/>` +
        `<g fill="#140a10"><ellipse cx="262" cy="28" rx="18" ry="6"/><rect x="276" y="25" width="26" height="3"/><rect x="236" y="19" width="52" height="2"/><rect x="261" y="20" width="2" height="5"/><rect x="252" y="34" width="22" height="2"/></g>` +
        `<g fill="#140a10"><circle cx="122" cy="86" r="2.4"/><rect x="120.6" y="88" width="2.8" height="8"/></g>`),
    },
    "plague-ship": {
      tint: "#9cc25a",
      art: () => svg(sky("ps", "#5f7266", "#a3b08a") +
        `<rect y="80" width="360" height="40" fill="#3f574f"/>` +
        `<g stroke="#6f8a7c" stroke-width="2" fill="none" opacity="0.7"><path d="M10 92 q10 -4 20 0 t20 0"/><path d="M220 104 q10 -4 20 0 t20 0"/><path d="M300 88 q10 -4 20 0 t20 0"/></g>` +
        `<path d="M110 80 L250 80 L232 98 L128 98 Z" fill="#2c2a28"/><rect x="146" y="64" width="64" height="16" fill="#d9d2bf"/><rect x="152" y="68" width="8" height="6" fill="#5c6b5f"/><rect x="166" y="68" width="8" height="6" fill="#5c6b5f"/><rect x="180" y="68" width="8" height="6" fill="#5c6b5f"/>` +
        `<rect x="196" y="50" width="9" height="14" fill="#8a3b2e"/><rect x="176" y="22" width="2" height="42" fill="#2c2a28"/><rect x="178" y="22" width="20" height="13" fill="#e7cf3b"/>` +
        `<g fill="#cfe39a" opacity="0.35"><circle cx="210" cy="40" r="9"/><circle cx="224" cy="30" r="12"/><circle cx="244" cy="22" r="14"/></g>` +
        `<path d="M300 80 L360 72 V80 Z" fill="#4a5a44"/>`),
    },
    "the-long-winter": {
      tint: "#8cc4e8",
      art: () => svg(sky("lw", "#9bb8cc", "#dfeaf1") +
        `<path d="M0 84 Q90 66 180 80 T360 76 V120 H0 Z" fill="#f4f8fb"/><path d="M0 100 Q120 90 240 100 T360 98 V120 H0 Z" fill="#e3ecf3"/>` +
        house(70, 70, 34, 22, "#7b6a5c", "#f7fbfd", "#ffcf6e") + house(132, 74, 28, 18, "#6d5e52", "#f7fbfd", "#4a3f38") + house(250, 72, 30, 20, "#7b6a5c", "#f7fbfd", "#ffcf6e") +
        `<g fill="#3d5160"><path d="M200 82 l8 -24 l8 24 Z"/><path d="M214 84 l7 -20 l7 20 Z"/><path d="M310 80 l7 -22 l7 22 Z"/></g>` +
        `<g fill="#f7fbfd"><path d="M200 70 l8 -12 l8 12 Z" /><path d="M310 68 l7 -10 l7 10 Z"/></g>` +
        `<g fill="#ffffff">${[[20, 20], [52, 44], [96, 14], [150, 36], [188, 18], [232, 42], [276, 12], [318, 34], [340, 56], [120, 58], [30, 64]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="2"/>`).join("")}</g>`),
    },
    "the-usurper": {
      tint: "#b08ad8",
      art: () => svg(sky("us", "#1a1430", "#4a3470") +
        `<g fill="#fff6d8" opacity="0.8"><circle cx="40" cy="22" r="1.2"/><circle cx="96" cy="12" r="1"/><circle cx="300" cy="18" r="1.3"/><circle cx="330" cy="40" r="1"/></g>` +
        `<rect y="100" width="360" height="20" fill="#241c3a"/>` +
        `<path d="M110 46 L180 24 L250 46 Z" fill="#cfc4dc"/><rect x="116" y="46" width="128" height="6" fill="#bdb1cc"/>` +
        `<g fill="#e4dbee">${[124, 146, 168, 190, 212, 234].map((x) => `<rect x="${x - 4}" y="52" width="8" height="40"/>`).join("")}</g>` +
        `<rect x="108" y="92" width="144" height="8" fill="#bdb1cc"/><rect x="172" y="66" width="16" height="26" fill="#2a2040"/>` +
        `<rect x="179" y="4" width="2" height="22" fill="#cfc4dc"/><path d="M181 6 L204 10 L181 16 Z" fill="#d6a83a"/>` +
        `<g fill="#d6a83a"><rect x="64" y="70" width="3" height="30"/><circle cx="65.5" cy="68" r="4"/><rect x="292" y="70" width="3" height="30"/><circle cx="293.5" cy="68" r="4"/></g>`),
    },
    "two-houses": {
      tint: "#e8b05a",
      art: () => svg(sky("th", "#f0d9a8", "#cfe0d6") +
        `<path d="M0 86 H360 V120 H0 Z" fill="#8fae6a"/>` +
        `<path d="M176 86 L184 86 L178 98 L188 106 L180 120 L170 120 L178 106 L168 98 Z" fill="#5b4a3a"/>` +
        house(48, 62, 54, 30, "#e7b35e", "#a8572f", "#fff2c8") + house(258, 62, 54, 30, "#5fa6a0", "#2f5e66", "#e9fbf6") +
        `<g fill="#3d3328"><circle cx="128" cy="80" r="3"/><rect x="126" y="83" width="4" height="10"/><circle cx="232" cy="80" r="3"/><rect x="230" y="83" width="4" height="10"/></g>` +
        `<path d="M136 74 l6 -4 M138 80 l7 0" stroke="#3d3328" stroke-width="1.6"/><path d="M224 74 l-6 -4 M222 80 l-7 0" stroke="#3d3328" stroke-width="1.6"/>`),
    },
  };

  const of = (key) => SCENES[key] || null;
  return { of };
})();
