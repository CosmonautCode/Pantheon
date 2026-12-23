// Sharing (plan 39, feature 20): a villager, a map, a scenario or a whole simulation as one file.
// A file from someone else is shown first, and only added when you say so.
"use strict";
window.Share = (() => {
  const say = (e) => (e && e.detail ? (Array.isArray(e.detail) ? e.detail.map((d) => d.msg).join("; ") : String(e.detail)) : String(e?.message || e || "That did not work."));
  const KIND = { agent: "villager", map: "map", scenario: "scenario" };

  // A villager, a map or a scenario, to a file where you choose.
  async function file(kind, key, name) {
    const r = await fetch(`/api/share/${kind}/${encodeURIComponent(key)}`);
    if (!r.ok) throw new Error("It could not be shared.");
    const safe = String(name || key).replace(/[^a-z0-9]+/gi, "-").replace(/^-|-$/g, "").toLowerCase() || kind;
    return Pantheon.saveFile(`${safe}.${kind}.pantheon.json`, new Blob([await r.text()], { type: "application/json" }));
  }

  // Open a shared villager, map or scenario: see what it is, then add it to your library.
  async function open() {
    const picked = await new Promise((resolve) => {
      const input = Object.assign(document.createElement("input"), { type: "file", accept: ".json" });
      input.onchange = () => resolve(input.files[0] || null);
      input.click();
    });
    if (!picked) return null;
    const text = await picked.text();
    const shown = await Menu.post("/api/share/look", { text });
    const yes = await Confirm.ask({ title: `Add the ${KIND[shown.kind]} "${shown.name}"?`, text: shown.about.join(" | ") || "A Pantheon file.", yes: "Add it" });
    return yes ? Menu.post("/api/share/add", { text }) : null;
  }

  // A whole simulation, and one from someone else.
  const simulation = (simId) => Pantheon.saveSimulation(simId);
  async function openSimulation() {
    const found = await Pantheon.openSimulationFile();
    if (!found || found.detail || !found.token) { if (found?.detail) throw new Error(found.detail); return null; }
    const about = `Day ${found.day ?? "?"} on ${found.map || "an island"}, ${found.villagers.length} villagers, ${found.megabytes} MB${found.version ? `, made with ${found.version}` : ""}.`;
    if (!(await Confirm.ask({ title: `Add the world "${found.name}"?`, text: about, yes: "Add it" }))) {
      await Menu.post("/api/share/sims/drop", { token: found.token }).catch(() => {});
      return null;
    }
    return Menu.post("/api/share/sims/add", { token: found.token, name: found.name });
  }

  return { file, open, simulation, openSimulation, say };
})();
