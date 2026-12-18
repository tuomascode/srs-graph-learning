import { useState } from "react";
import { ScheduleTab } from "./ScheduleTab.jsx";
import { SummaryTab } from "./SummaryTab.jsx";

const TABS = [
  { id: "summary", label: "Summary" },
  { id: "schedule", label: "Schedule" },
];

export function StatsPage({ nodes, scopes, onBack }) {
  const [tab, setTab] = useState("summary");

  return (
    <div className="min-h-screen bg-slate-950 p-4 pb-12 text-slate-100 md:p-8">
      <div className="mx-auto max-w-4xl">
        <header className="mb-6 flex items-center justify-between">
          <button type="button" onClick={onBack} className="text-xs text-indigo-400 hover:underline">
            ← Back
          </button>
          <span className="text-sm font-semibold text-slate-300">Stats</span>
          <span className="w-16" />
        </header>

        {/* Tab bar */}
        <div className="flex gap-2 mb-6">
          {TABS.map(({ id, label }) => (
            <button
              key={id}
              type="button"
              onClick={() => setTab(id)}
              className={`px-4 py-1.5 rounded-full text-sm font-medium transition-colors ${
                tab === id
                  ? "bg-indigo-600 text-white"
                  : "bg-slate-800 text-slate-400 hover:bg-slate-700"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        {tab === "summary" ? (
          <SummaryTab nodes={nodes} scopes={scopes} />
        ) : (
          <ScheduleTab nodes={nodes} scopes={scopes} />
        )}
      </div>
    </div>
  );
}
