/* Shared lookup for the Cytoscape core behind the dash-cytoscape component.
   dash-cytoscape doesn't expose it, so walk the React fiber tree from #cyto.
   Used by knowledge_map_interaction.js and clientside callbacks in edge_cb.py / position_cb.py. */
window.kmGetCy = function () {
  const el = document.getElementById("cyto");
  if (!el) return null;
  const key = Object.keys(el).find(
    (k) => k.startsWith("__reactFiber$") || k.startsWith("__reactInternalInstance$")
  );
  if (!key) return null;
  let fiber = el[key];
  for (let i = 0; i < 80 && fiber; i++) {
    const sn = fiber.stateNode;
    if (sn && sn._cy && typeof sn._cy.$ === "function") {
      return sn._cy;
    }
    fiber = fiber.return;
  }
  return null;
};
