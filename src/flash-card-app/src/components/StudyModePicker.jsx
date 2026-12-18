import { useState } from "react";
import { GRAPH_STUDY_ENABLED, graphScopesFor } from "../lib/config.js";
import { dueTodayByType } from "../lib/stats.js";
import { todayString } from "../lib/sm2.js";

const ALL_OPTIONS = [
  { id: "content", label: "Content", description: "What does this node describe?" },
  { id: "exercises", label: "Exercises", description: "Pen-and-paper practice" },
  { id: "graphs", label: "Graphs", description: "Recall the full sub-graph from its overview" },
];

export const OPTIONS = GRAPH_STUDY_ENABLED
  ? ALL_OPTIONS
  : ALL_OPTIONS.filter((o) => o.id !== "graphs");

export const ALL_IDS = OPTIONS.map((o) => o.id);

export function StudyModePicker({ scopeLabel, onPick, onBack, nodes = [], scopes = [], today = todayString() }) {
  const [selected, setSelected] = useState([]);
  const byType = dueTodayByType(nodes, null, today, graphScopesFor(scopes));
  const dueCounts = { content: byType.content, exercises: byType.exercises, graphs: byType.graph };

  function toggle(id) {
    setSelected((prev) =>
      prev.includes(id) ? prev.filter((m) => m !== id) : [...prev, id]
    );
  }

  const hasSelection = selected.length > 0;
  const confirmLabel = hasSelection
    ? `Start studying → ${selected.map((id) => OPTIONS.find((o) => o.id === id).label).join(" · ")}`
    : "Study all types →";

  function confirm() {
    onPick(hasSelection ? selected : ALL_IDS);
  }

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-slate-950 p-6">
      {onBack && (
        <button
          type="button"
          onClick={onBack}
          className="absolute top-6 left-6 text-xs text-indigo-400 hover:underline"
        >
          ← Back
        </button>
      )}
      <h1 className="mb-1 text-2xl font-bold text-slate-100">Flashcards</h1>
      {scopeLabel && (
        <p className="mb-1 text-sm text-indigo-400">{scopeLabel}</p>
      )}
      <p className="mb-8 text-sm text-slate-400">What do you want to study?</p>
      <div className="flex flex-col gap-3 w-full max-w-xs">
        {OPTIONS.map(({ id, label, description }) => {
          const active = selected.includes(id);
          const due = dueCounts[id] ?? 0;
          return (
            <button
              key={id}
              type="button"
              onClick={() => toggle(id)}
              className={`rounded-xl border px-6 py-4 text-left transition-colors ${
                active
                  ? "border-indigo-500 bg-indigo-950 hover:bg-indigo-900"
                  : "border-slate-700 bg-slate-800 hover:border-indigo-500 hover:bg-slate-700"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className={`font-semibold ${active ? "text-slate-100" : "text-slate-400"}`}>
                  {label}
                </span>
                <div className="flex items-center gap-1.5">
                  {due > 0 && (
                    <span className="text-xs font-medium text-amber-300 bg-amber-900/40 rounded-sm px-1.5 py-0.5">
                      {due} due
                    </span>
                  )}
                  {active && <span className="text-indigo-400 text-sm ml-1">✓</span>}
                </div>
              </div>
              <div className="text-xs mt-0.5 text-slate-400">{description}</div>
            </button>
          );
        })}

        <button
          type="button"
          onClick={confirm}
          className="mt-2 rounded-xl border border-indigo-600 bg-indigo-700 hover:bg-indigo-600 px-6 py-4 text-left transition-colors"
        >
          <span className="font-semibold text-white">
            {confirmLabel}
          </span>
        </button>
      </div>
    </div>
  );
}
