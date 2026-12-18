import { useEffect, useState } from "react";
import { parseNotebook } from "../lib/notebook.js";
import { MarkdownMath } from "./MarkdownMath.jsx";

function Output({ out, invert }) {
  if (out.kind === "image") {
    return <img src={out.src} alt="cell output" className="max-w-full rounded-sm bg-white" />;
  }
  const color = out.kind === "error" ? (invert ? "text-red-300" : "text-red-700") : (invert ? "text-slate-300" : "text-slate-800");
  return <pre className={`whitespace-pre-wrap wrap-break-word font-mono text-xs ${color}`}>{out.text}</pre>;
}

export function NotebookView({ nodeId, filename, invert = true }) {
  const [state, setState] = useState({ cells: null, error: null });

  useEffect(() => {
    let cancelled = false;
    setState({ cells: null, error: null });
    const qs = new URLSearchParams({ nodeId, filename });
    fetch(`/api/node-notebook?${qs}`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`HTTP ${r.status}`))))
      .then(({ notebook }) => { if (!cancelled) setState({ cells: parseNotebook(notebook), error: null }); })
      .catch((e) => { if (!cancelled) setState({ cells: null, error: e.message }); });
    return () => { cancelled = true; };
  }, [nodeId, filename]);

  const muted = invert ? "text-slate-500" : "text-slate-400";
  const codeBox = invert ? "bg-slate-900 text-slate-200 border-slate-700" : "bg-slate-50 text-slate-900 border-slate-300";

  return (
    <div className="mt-4">
      <p className={`mb-2 font-mono text-xs ${muted}`}>{filename}</p>
      {state.error && <p className="text-sm text-red-400">Could not load notebook ({state.error}).</p>}
      {!state.cells && !state.error && <p className={`text-sm ${muted}`}>Loading notebook…</p>}
      <div className="flex flex-col gap-3">
        {state.cells?.map((cell, i) =>
          cell.type === "markdown" ? (
            <MarkdownMath key={i} source={cell.source} invert={invert} />
          ) : (
            <div key={i} className="flex flex-col gap-2">
              <div className="flex gap-2">
                <span className={`w-12 shrink-0 pt-2 text-right font-mono text-xs ${muted}`}>
                  [{cell.executionCount ?? " "}]
                </span>
                <pre className={`min-w-0 flex-1 whitespace-pre-wrap wrap-break-word rounded-sm border p-2 font-mono text-xs ${codeBox}`}>
                  {cell.source}
                </pre>
              </div>
              {cell.outputs.length > 0 && (
                <div className="ml-14 flex flex-col gap-2">
                  {cell.outputs.map((out, j) => <Output key={j} out={out} invert={invert} />)}
                </div>
              )}
            </div>
          ),
        )}
      </div>
    </div>
  );
}
