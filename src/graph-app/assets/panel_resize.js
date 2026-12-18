/* Drag the inner edge of the left node panel / right side panel to resize it.
   Widths live in CSS variables (--km-left-w / --km-right-w, read by ui_styles.py)
   so Dash re-sending a panel's style never resets them. Saved per browser in
   localStorage; double-click a handle to reset to the default. */
(function () {
  var DEFAULT_W = 350;
  var MIN_W = 200;
  var MAX_FRACTION = 0.6;
  var STORAGE_KEY = "km-panel-widths";
  var HANDLES = {
    "left-panel-resize": { cssVar: "--km-left-w", side: "left" },
    "right-panel-resize": { cssVar: "--km-right-w", side: "right" },
  };

  function clamp(w) {
    return Math.round(Math.max(MIN_W, Math.min(w, window.innerWidth * MAX_FRACTION)));
  }

  function setWidth(cssVar, w) {
    document.documentElement.style.setProperty(cssVar, w + "px");
  }

  function loadSaved() {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY)) || {};
    } catch (e) {
      return {};
    }
  }

  function save(cssVar, w) {
    try {
      var saved = loadSaved();
      if (w === null) delete saved[cssVar];
      else saved[cssVar] = w;
      localStorage.setItem(STORAGE_KEY, JSON.stringify(saved));
    } catch (e) {}
  }

  // Cytoscape only re-measures its container on window resize.
  var resizeQueued = false;
  function refitGraph() {
    if (resizeQueued) return;
    resizeQueued = true;
    requestAnimationFrame(function () {
      resizeQueued = false;
      window.dispatchEvent(new Event("resize"));
    });
  }

  var saved = loadSaved();
  Object.keys(saved).forEach(function (cssVar) {
    if (typeof saved[cssVar] === "number") setWidth(cssVar, clamp(saved[cssVar]));
  });

  var drag = null;

  document.addEventListener("pointerdown", function (e) {
    var cfg = e.target && HANDLES[e.target.id];
    if (!cfg || e.button !== 0) return;
    var panel = cfg.side === "left" ? e.target.parentElement : e.target.nextElementSibling;
    if (!panel) return;
    e.preventDefault();
    drag = { cfg: cfg, handle: e.target, startX: e.clientX, startW: panel.getBoundingClientRect().width, width: null };
    e.target.setPointerCapture(e.pointerId);
    e.target.classList.add("km-active");
    document.body.classList.add("km-resizing");
  });

  document.addEventListener("pointermove", function (e) {
    if (!drag) return;
    var dx = e.clientX - drag.startX;
    drag.width = clamp(drag.cfg.side === "left" ? drag.startW + dx : drag.startW - dx);
    setWidth(drag.cfg.cssVar, drag.width);
    refitGraph();
  });

  function endDrag() {
    if (!drag) return;
    if (drag.width !== null) save(drag.cfg.cssVar, drag.width);
    drag.handle.classList.remove("km-active");
    document.body.classList.remove("km-resizing");
    drag = null;
    refitGraph();
  }
  document.addEventListener("pointerup", endDrag);
  document.addEventListener("pointercancel", endDrag);

  document.addEventListener("dblclick", function (e) {
    var cfg = e.target && HANDLES[e.target.id];
    if (!cfg) return;
    setWidth(cfg.cssVar, DEFAULT_W);
    save(cfg.cssVar, null);
    refitGraph();
  });
})();
