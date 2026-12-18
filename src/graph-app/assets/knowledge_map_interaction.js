/* Left-click: single-select one node. Right-click: toggle node in multiselection.
   Click-drag on background: box-select (additive). Background left-click clears selection.
   Suppresses browser menu on the graph.
   Shortcuts (ignored when focus is in an input/textarea):
     n → open new-node dialog (1/2 picks type)   d → delete selected node
     b → back to parent map          e → add edge
     r → remove selected edge(s)     c → select descendants
     f → flip selected edge(s)       s → save metadata
     u → move selected nodes up      m → move selected nodes into target
     o → create sub-map / open sub-map / group into sub-map  l → apply layout
     z → undo last action            p → toggle display node panel
     q → open/close exercise editor  x → expand sub-map
     [ → previous exercise (editor)  ] → next exercise (editor)
   Ctrl+S → save notes (works even when textarea is focused)
   w → load saved positions          Shift+W → save node positions
   Ctrl+V (paste) → save clipboard image to selected node
   Side-panel drag-resize lives in panel_resize.js. */
(function () {
  const getCy = () => window.kmGetCy();

  function hookCy(cy) {
    if (!cy || cy.scratch("_kmHook")) return;
    cy.scratch("_kmHook", true);

    cy.selectionType("single");

    const dom = cy.container();
    if (dom) {
      dom.addEventListener("contextmenu", function (e) {
        e.preventDefault();
      });
    }

    cy.on("tap", function (evt) {
      if (evt.target === cy) {
        cy.$(":selected").unselect();
      }
    });

    cy.on("cxttap", "node", function (evt) {
      evt.preventDefault();
      const ev = evt.originalEvent;
      if (ev && typeof ev.button === "number" && ev.button !== 2) {
        return;
      }
      const node = evt.target;
      if (node.selected()) {
        node.unselect();
      } else {
        node.select();
      }
    });
  }

  function waitCy() {
    const cy = getCy();
    if (cy) {
      hookCy(cy);
      return;
    }
    requestAnimationFrame(waitCy);
  }

  waitCy();

  document.addEventListener("paste", function (ev) {
    const items = ev.clipboardData && ev.clipboardData.items;
    if (!items) return;
    // Exercise editor image paste is handled by the "Paste image" button (navigator.clipboard.read)
    const editorPage = document.getElementById("editor-page");
    if (editorPage && editorPage.style.display !== "none") return;
    for (let i = 0; i < items.length; i++) {
      if (!items[i].type.startsWith("image/")) continue;
      const cy = getCy();
      if (!cy) return;
      const sel = cy.$("node:selected");
      if (sel.length !== 1) return;
      const nodeId = sel[0].id();
      if (nodeId.includes("/")) return; // expanded sub-map nodes are read-only
      const file = items[i].getAsFile();
      if (!file) return;
      const reader = new FileReader();
      reader.onload = function (e) {
        window._pasted_image_data = { content: e.target.result, node_id: nodeId };
      };
      reader.readAsDataURL(file);
      ev.preventDefault();
      break;
    }
  });

  document.addEventListener(
    "keydown",
    function (ev) {
      if (ev.defaultPrevented) return;
      if ((ev.ctrlKey || ev.metaKey) && (ev.key === "s" || ev.key === "S")) {
        ev.preventDefault();
        const editor = document.getElementById("editor-page");
        const editorOpen = editor && editor.style.display !== "none";
        const btnId = editorOpen ? "btn-editor-save" : "btn-save-meta";
        const btn = document.getElementById(btnId);
        if (btn) btn.click();
        return;
      }
      const t = ev.target;
      if (t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.isContentEditable)) {
        return;
      }
      const nodeTypeDialog = document.getElementById("node-type-dialog");
      const nodeTypeDialogOpen = nodeTypeDialog && nodeTypeDialog.style.display !== "none";
      if (nodeTypeDialogOpen && (ev.key === "1" || ev.key === "2")) {
        // Without this the keystroke lands in the name input we focus below.
        ev.preventDefault();
        const btnId = ev.key === "1" ? "btn-node-type-content" : "btn-node-type-exercise";
        const btn = document.getElementById(btnId);
        if (btn) btn.click();
        const nameInput = document.getElementById("new-node-name");
        if (nameInput) nameInput.focus();
        return;
      }
      if (nodeTypeDialogOpen && ev.key === "Escape") {
        const btn = document.getElementById("btn-new-node-dialog-cancel");
        if (btn) btn.click();
        return;
      }
      if (ev.key === "c" || ev.key === "C") {
        const cy = getCy();
        if (cy) {
          cy.$("node:selected").forEach(function (node) {
            node.successors("node").select();
          });
        }
      } else if (ev.key === "e" || ev.key === "E") {
        const btn = document.getElementById("btn-add-edge");
        if (btn) btn.click();
      } else if (ev.key === "f" || ev.key === "F") {
        const btn = document.getElementById("btn-flip-edge");
        if (btn) btn.click();
      } else if (ev.key === "w" || ev.key === "W") {
        if (ev.shiftKey) {
          const btn = document.getElementById("btn-save-positions");
          if (btn) btn.click();
        } else {
          const btn = document.getElementById("btn-load-positions");
          if (btn) btn.click();
        }
      } else if (ev.key === "n" || ev.key === "N") {
        const btn = document.getElementById("btn-new-node-open");
        if (btn) {
          btn.click();
          ev.preventDefault();
        }
      } else if (ev.key === "d" || ev.key === "D") {
        const btn = document.getElementById("btn-delete-node");
        if (btn) btn.click();
      } else if (ev.key === "r" || ev.key === "R") {
        const btn = document.getElementById("btn-remove-edges");
        if (btn) btn.click();
      } else if (ev.key === "s" || ev.key === "S") {
        const btn = document.getElementById("btn-save-meta");
        if (btn) btn.click();
      } else if (ev.key === "u" || ev.key === "U") {
        const btn = document.getElementById("btn-move-up");
        if (btn && btn.style.display !== "none") btn.click();
      } else if (ev.key === "m" || ev.key === "M") {
        const btn = document.getElementById("btn-move-into");
        if (btn) btn.click();
      } else if (ev.key === "b" || ev.key === "B") {
        const btn = document.getElementById("btn-back");
        if (btn && btn.style.display !== "none") btn.click();
      } else if (ev.key === "o" || ev.key === "O") {
        const btnOpen = document.getElementById("btn-open-submap");
        if (btnOpen && btnOpen.style.display !== "none") {
          btnOpen.click();
        } else {
          const btnCreate = document.getElementById("btn-create-submap");
          if (btnCreate && btnCreate.style.display !== "none") {
            btnCreate.click();
          } else {
            const btnGroup = document.getElementById("btn-group-submap");
            if (btnGroup && btnGroup.style.display !== "none") btnGroup.click();
          }
        }
      } else if (ev.key === "l" || ev.key === "L") {
        const btn = document.getElementById("btn-apply-layout");
        if (btn) btn.click();
      } else if (ev.key === "z" || ev.key === "Z") {
        const btn = document.getElementById("btn-undo");
        if (btn) btn.click();
      } else if (ev.key === "x" || ev.key === "X") {
        const btn = document.getElementById("btn-expand");
        if (btn) btn.click();
      } else if (ev.key === "p" || ev.key === "P") {
        const btn = document.getElementById("btn-display-node");
        if (btn) btn.click();
      } else if (ev.key === "q" || ev.key === "Q") {
        const editor = document.getElementById("editor-page");
        const editorOpen = editor && editor.style.display !== "none";
        const btn = document.getElementById(editorOpen ? "btn-editor-close" : "btn-editor-open");
        if (btn) btn.click();
      } else if (ev.key === "[") {
        const editor = document.getElementById("editor-page");
        if (editor && editor.style.display !== "none") {
          const btn = document.getElementById("btn-editor-ex-prev");
          if (btn) btn.click();
        }
      } else if (ev.key === "]") {
        const editor = document.getElementById("editor-page");
        if (editor && editor.style.display !== "none") {
          const btn = document.getElementById("btn-editor-ex-next");
          if (btn) btn.click();
        }
      }
    },
    true
  );
})();
