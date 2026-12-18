import cytoscape from "cytoscape";
import { useEffect, useRef } from "react";
import { humaniseSlug } from "../../lib/humanise.js";

const STYLE = [
  {
    selector: "node",
    style: {
      "background-color": "#312e81",
      "border-color": "#818cf8",
      "border-width": 2,
      "label": "data(label)",
      "color": "#e0e7ff",
      "font-size": 11,
      "font-family": "system-ui, sans-serif",
      "text-valign": "bottom",
      "text-margin-y": 6,
      "text-halign": "center",
      "text-wrap": "wrap",
      "text-max-width": 80,
      "width": 52,
      "height": 52,
    },
  },
  {
    selector: "edge",
    style: {
      "line-color": "#374151",
      "width": 1.5,
      "curve-style": "bezier",
      "target-arrow-shape": "triangle",
      "target-arrow-color": "#374151",
    },
  },
];

export function ScopeGraph({ scopeId, allNodes, edges }) {
  const ref = useRef(null);

  useEffect(() => {
    if (!ref.current) return;

    const prefix = scopeId + "/";
    const children = (allNodes ?? []).filter((n) => {
      if (!n.id.startsWith(prefix)) return false;
      return !n.id.slice(prefix.length).includes("/");
    });

    const allHavePosition = children.length > 0 && children.every((n) => n.position);

    const nodeElements = children.map((n) => ({
      data: { id: n.id, label: humaniseSlug(n.id.split("/").pop()) },
      ...(n.position ? { position: n.position } : {}),
    }));

    const childIds = new Set(children.map((n) => n.id));
    const edgeElements = (edges ?? [])
      .filter((e) => childIds.has(e.source) && childIds.has(e.target))
      .map((e) => ({ data: { source: e.source, target: e.target } }));

    const layout = allHavePosition
      ? { name: "preset", animate: false, padding: 24 }
      : { name: "cose", animate: false, padding: 24, nodeRepulsion: 4096, idealEdgeLength: 80 };

    const cy = cytoscape({
      container: ref.current,
      elements: [...nodeElements, ...edgeElements],
      layout,
      style: STYLE,
      userZoomingEnabled: true,
      userPanningEnabled: true,
      minZoom: 0.3,
      maxZoom: 3,
    });

    const ro = new ResizeObserver(() => {
      cy.resize();
      cy.fit(undefined, 24);
    });
    ro.observe(ref.current);

    return () => { ro.disconnect(); cy.destroy(); };
  }, [scopeId, allNodes, edges]);

  return (
    <div
      ref={ref}
      className="w-full rounded-xl overflow-hidden bg-slate-950"
      style={{ height: "clamp(200px, 42vh, 400px)" }}
    />
  );
}
