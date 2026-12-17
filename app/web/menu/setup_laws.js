// The starting laws and the government presets on the New simulation screen (doc 34): choose a
// preset (Default, Dictatorship, Democracy, Communism) to fill the seats, the regime, the tax
// and the laws; then change any row. A law is a text, or a law of any kind with its settings.
"use strict";
(() => {
  const KEYS = ["STARTING_LAWS", "STARTING_REGIME"];
  const esc = (s) => Menu.esc(s);
  let cat = { presets: {}, law_kinds: {}, actions: [] }, places = [], extra = {}, chosen = "default";

  const num = (k, v, lo, hi) => `<label class="law-num">${esc(k)} <input type="number" data-k="${k}" min="${lo}" max="${hi}" value="${v ?? lo}"></label>`;
  const pick = (k, list, v, none) => `<select data-k="${k}">${none ? `<option value="">${esc(none)}</option>` : ""}${list.map((x) =>
    `<option value="${esc(x)}"${x === v ? " selected" : ""}>${esc(x.replace(/_/g, " "))}</option>`).join("")}</select>`;

  // The fields of one law kind.
  function fields(kind, d = {}) {
    if (kind === "law") return `<input type="text" data-k="text" maxlength="300" placeholder="The law, in words" value="${esc(d.text || "")}"> ${pick("tool", cat.actions, d.tool, "no action")}`;
    if (kind === "ban") return `everyone: ${pick("tool", cat.actions, d.tool)} ${pick("place", places, d.place, "anywhere")}`;
    if (kind === "close_place") return pick("place", places, d.place);
    if (kind === "curfew") return num("from", d.from ?? 21, 0, 23) + num("to", d.to ?? 6, 0, 23);
    if (kind === "punishment") return num("fines", d.fines ?? 3, 1, 10) + num("detention", d.detention ?? 4, 1, 10);
    if (kind === "basic_income") return num("amount", d.amount ?? 2, 1, 50);
    if (kind === "price_cap") return `<input type="text" data-k="item" maxlength="20" placeholder="meal, bread ..." value="${esc(d.item || "meal")}">${num("amount", d.amount ?? 3, 1, 100)}`;
    if (kind === "wealth_tax") return num("threshold", d.threshold ?? 40, 0, 10000) + num("percent", d.percent ?? 10, 1, 50);
    return '<span class="muted">no settings</span>';
  }

  function row(law) {
    const entry = typeof law === "string" ? { kind: "law", text: law, details: {} } : law;
    const d = { ...entry.details, text: entry.text };
    return `<div class="law-row" data-kind="${esc(entry.kind)}" title="${esc(cat.law_kinds[entry.kind] || "")}">
      <b>${esc(entry.kind.replace(/_/g, " "))}</b><span class="law-fields">${fields(entry.kind, d)}</span>
      <button class="linkish" data-drop title="Remove this law">&#10005;</button></div>`;
  }

  // One preset as a box (doc 35): its own colour, an emblem, what it is, and three facts.
  function box(key, p) {
    const tone = p.tone || key, emblem = (window.PresetEmblems || {})[tone] || "";
    return `<button type="button" class="preset-box preset-${esc(tone)}" data-preset="${esc(key)}">
      <span class="preset-top">${emblem}<b>${esc(p.label)}</b></span>
      <span class="preset-about">${esc(p.about)}</span>
      <span class="preset-facts">${(p.facts || []).map((f) => `<span>${esc(f)}</span>`).join("")}</span></button>`;
  }

  function html() {
    const presets = Object.entries(cat.presets);
    const kinds = Object.keys(cat.law_kinds).filter((k) => k !== "repeal");
    return `<div class="section-head laws-head"><h3>Starting laws</h3><span class="muted">any law kind; the village can repeal them</span></div>
      <div class="preset-boxes">${presets.map(([k, p]) => box(k, p)).join("")}</div>
      <div class="gov-grid"><label class="gov-pick"><span>Government</span>${pick("regime", ["democracy", "emergency rule", "dictatorship"], "democracy")}</label>
        <label class="gov-pick"><span>Wage tax %</span><input id="gov-tax" type="number" min="0" max="60" value="10"></label></div>
      <div id="law-rows" class="law-rows"></div>
      <div class="law-add"><select id="law-kind">${kinds.map((k) => `<option value="${k}">${esc(k.replace(/_/g, " "))}</option>`).join("")}</select>
        <button class="linkish" id="law-add">+ Add a law</button></div>`;
  }

  function apply(el, key) {
    const p = cat.presets[key];
    if (!p) return;
    chosen = key;
    const v = p.values;
    extra = { VOTE_RULES: v.VOTE_RULES, ECON_RULES: v.ECON_RULES };
    el.querySelector("#law-rows").innerHTML = (v.STARTING_LAWS || []).map(row).join("");
    el.querySelector('[data-k="regime"]').value = v.STARTING_REGIME || "democracy";
    el.querySelector("#gov-tax").value = v.NATION?.tax_rate ?? 10;
    const seats = { "gov-mayor": v.STARTING_OFFICES?.mayor || "", "gov-treasurer": v.STARTING_OFFICES?.treasurer ?? "waffles",
      "gov-constable": v.STARTING_OFFICES?.constable || "", "gov-c1": v.STARTING_COUNCIL?.[0] || "", "gov-c2": v.STARTING_COUNCIL?.[1] || "" };
    for (const slug of Object.values(seats).filter(Boolean)) {  // a preset's leaders take part
      const box = el.querySelector(`[data-villager="${slug}"]`);
      if (box && !box.checked) { box.checked = true; box.dispatchEvent(new Event("change", { bubbles: true })); }
    }
    for (const [id, slug] of Object.entries(seats)) { const box = el.querySelector(`#${id}`); if (box) box.value = slug; }
    el.querySelectorAll("[data-preset]").forEach((b) => b.classList.toggle("on", b.dataset.preset === key));
    const head = el.querySelector(".laws-head");
    if (head) head.dataset.tone = p.tone || key;  // the heading's rule takes the chosen colour
  }

  function bind(el) {
    el.querySelectorAll("[data-preset]").forEach((b) => (b.onclick = () => apply(el, b.dataset.preset)));
    el.querySelector("#law-add").onclick = () => {
      const kind = el.querySelector("#law-kind").value;
      el.querySelector("#law-rows").insertAdjacentHTML("beforeend", row({ kind, text: "", details: {} }));
    };
    el.querySelector("#law-rows").onclick = (e) => { if (e.target.closest("[data-drop]")) e.target.closest(".law-row").remove(); };
    apply(el, "default");
  }

  // One row back into a starting law: a text, or {kind, text, details}.
  function readRow(r) {
    const kind = r.dataset.kind, out = {};
    r.querySelectorAll("[data-k]").forEach((i) => {
      if (i.value === "") return;
      out[i.dataset.k] = i.type === "number" ? Number(i.value) : i.value;
    });
    const text = out.text || "";
    delete out.text;
    if (kind === "law" && !out.tool) return text.trim() || null;
    if (kind === "ban") out.villager = "everyone";
    return { kind, text, details: out };
  }

  function read(el) {
    const laws = [...el.querySelectorAll("#law-rows .law-row")].map(readRow).filter(Boolean);
    if (laws.length > 20) throw new Error("at most 20 starting laws");
    const out = {}, regime = el.querySelector('[data-k="regime"]').value, tax = Number(el.querySelector("#gov-tax").value);
    if (laws.length) out.STARTING_LAWS = laws;
    if (regime !== "democracy") out.STARTING_REGIME = regime;
    if (tax !== 10) out.NATION = { tax_rate: tax };
    for (const [k, v] of Object.entries(extra)) if (v && chosen !== "default") out[k] = v;
    return out;
  }

  const setCatalogue = (found) => { cat = found || cat; };
  const setPlaces = (list) => { places = list; };

  window.SetupLaws = { KEYS, html, bind, read, setCatalogue, setPlaces };
})();
