// Forms for the villagers' tools (plan 27). Each tool sends its JSON schema; this builds one
// field per argument and reads the values back. An argument named for a person lists the
// people here, one named for an item lists your backpack, one named for a place lists the places.
(() => {
"use strict";
const { esc } = Panels;

const PERSON = /^(villager|target|who|to|person|other|name|guest|victim|buyer|seller|borrower|lender|friend|partner|candidate)$/;
const ITEM = /^(item|kind|what|food|thing|goods)$/;
const PLACE = /^(place|where|destination)$/;
const LONG = /^(text|message|note|content|body|reason|story|memory|line|words|letter)$/;

function options(list, value) {
  return list.map((o) => `<option value="${esc(o)}" ${o === value ? "selected" : ""}>${esc(o)}</option>`).join("");
}

// ctx: { people: [first names here], items: [kinds you carry], places: [place names] }
function field(name, spec, required, ctx, id) {
  const label = `<span class="pf-name">${esc(name.replace(/_/g, " "))}${required ? "" : " (optional)"}</span>`;
  const help = spec.description ? `<small>${esc(spec.description)}</small>` : "";
  const def = spec.default ?? "";
  const listed = (list) => `<input name="${esc(name)}" list="${id}-${esc(name)}" value="${esc(def)}" ${required ? "required" : ""}>
    <datalist id="${id}-${esc(name)}">${options(list)}</datalist>`;
  let input;
  if (spec.enum) input = `<select name="${esc(name)}">${options(spec.enum.map(String), String(def))}</select>`;
  else if (spec.type === "boolean") input = `<input type="checkbox" name="${esc(name)}" ${def ? "checked" : ""}>`;
  else if (spec.type === "integer" || spec.type === "number") input = `<input type="number" name="${esc(name)}" value="${esc(def)}" ${spec.type === "integer" ? 'step="1"' : 'step="any"'} ${required ? "required" : ""}>`;
  else if (PERSON.test(name) && ctx.people.length) input = `<select name="${esc(name)}">${required ? "" : '<option value="">nobody</option>'}${options(ctx.people)}</select>`;
  else if (ITEM.test(name)) input = listed(ctx.items);
  else if (PLACE.test(name)) input = listed(ctx.places);
  else if (LONG.test(name)) input = `<textarea name="${esc(name)}" rows="2" maxlength="600" ${required ? "required" : ""}>${esc(def)}</textarea>`;
  else input = `<input name="${esc(name)}" value="${esc(def)}" maxlength="200" ${required ? "required" : ""}>`;
  return `<label class="pf-field">${label}${input}${help}</label>`;
}

function form(tool, ctx) {
  const props = tool.schema.properties || {}, need = new Set(tool.schema.required || []);
  const fields = Object.entries(props).map(([n, s]) => field(n, s, need.has(n), ctx, `pf-${tool.name}`)).join("");
  return `<form class="pf" data-tool="${esc(tool.name)}">${fields}
    <button type="submit">${esc(tool.name.replace(/_/g, " "))}</button>
    <span class="pf-cost">${tool.minutes ? `${tool.minutes} min` : "no time"}</span></form>`;
}

// The values in the types the schema asks for. Empty optional fields are left out.
function read(formEl, tool) {
  const props = tool.schema.properties || {}, need = new Set(tool.schema.required || []), args = {};
  for (const [name, spec] of Object.entries(props)) {
    const el = formEl.elements[name];
    if (!el) continue;
    if (spec.type === "boolean") { args[name] = el.checked; continue; }
    const raw = el.value.trim();
    if (raw === "" && !need.has(name)) continue;
    args[name] = spec.type === "integer" ? parseInt(raw, 10) : spec.type === "number" ? Number(raw) : raw;
  }
  return args;
}

window.PlayerForms = { form, read };
})();
