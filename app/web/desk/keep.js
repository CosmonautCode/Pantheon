// A live refresh rebuilds a Desk page from fresh data; this keeps your place across it: the
// sections you opened or closed, the values you typed but have not saved, and where you had
// scrolled, in the page and in each panel that scrolls on its own.
// A field you change is marked "dirty" and keeps your value through every refresh until its
// form is saved (or a button in its card is pressed).
"use strict";
(() => {
  const FIELDS = "input, textarea, select";

  const keyOf = (f) => {
    if (f.id) return `#${f.id}`;
    const data = Object.entries(f.dataset).find(([k]) => k !== "dirty");
    if (data) return `[data-${data[0]}=${data[1]}]`;
    if (f.name) return `${f.form?.id || ""}|${f.name}|${f.value && f.type === "checkbox" ? f.value : ""}`;
    return null;
  };

  const sectionKey = (d, i, all) => {
    const text = (d.querySelector("summary")?.textContent || "").trim();
    const nth = all.slice(0, i).filter((o) => (o.querySelector("summary")?.textContent || "").trim() === text).length;
    return `${text}#${nth}`;
  };

  // A scrolled box is known by its tag and classes and its place among boxes with the same ones.
  const boxKeys = (root) => {
    const seen = {};
    return [...root.querySelectorAll("*")].map((b) => {
      const id = `${b.tagName}.${b.className}`;
      seen[id] = (seen[id] || 0) + 1;
      return [`${id}#${seen[id]}`, b];
    });
  };

  function snapshot(root) {
    const all = [...root.querySelectorAll("details")];
    const open = new Map(all.map((d, i) => [sectionKey(d, i, all), d.open])); // closed ones too
    const values = {};
    root.querySelectorAll(FIELDS).forEach((f) => {
      const key = keyOf(f);
      if (key && f.dataset.dirty === "1") values[key] = f.type === "checkbox" ? f.checked : f.value;
    });
    const scrolls = boxKeys(root).filter(([, b]) => b.scrollTop || b.scrollLeft)
      .map(([k, b]) => [k, b.scrollTop, b.scrollLeft]);
    return { open, values, scrolls };
  }

  function restore(root, snap) {
    if (!snap) return;
    const all = [...root.querySelectorAll("details")];
    all.forEach((d, i) => { const was = snap.open.get(sectionKey(d, i, all)); if (was !== undefined) d.open = was; });
    root.querySelectorAll(FIELDS).forEach((f) => {
      const key = keyOf(f);
      if (!key || !(key in snap.values)) return;
      if (f.type === "checkbox") f.checked = snap.values[key];
      else f.value = snap.values[key];
      f.dataset.dirty = "1";
    });
  }

  // Run once the new page is in place and laid out at its real size.
  function scroll(root, snap) {
    if (!snap?.scrolls.length) return;
    const boxes = new Map(boxKeys(root));
    snap.scrolls.forEach(([k, top, left]) => { const b = boxes.get(k); if (b) { b.scrollTop = top; b.scrollLeft = left; } });
  }

  // Mark what you change; saving a form (or pressing a button in its card) clears the marks.
  const clear = (scope) => scope?.querySelectorAll("[data-dirty]").forEach((f) => delete f.dataset.dirty);
  window.addEventListener("input", (e) => { if (e.target.matches?.(FIELDS)) e.target.dataset.dirty = "1"; });
  window.addEventListener("change", (e) => { if (e.target.matches?.(FIELDS)) e.target.dataset.dirty = "1"; });
  window.addEventListener("submit", (e) => clear(e.target), true);
  window.addEventListener("click", (e) => {
    if (e.target.matches?.("button") && !e.target.closest("#nav")) clear(e.target.closest("form, .card2, tr"));
  }, true);

  window.Desk.keep = { snapshot, restore, scroll };
})();
