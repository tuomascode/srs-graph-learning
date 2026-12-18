import { GRAPH_STUDY_ENABLED, graphScopesFor } from "../../lib/config.js";
import { todayString } from "../../lib/sm2.js";
import { dueTodayByType, scopeStats } from "../../lib/stats.js";

function StatCell({ label, value, highlight }) {
  return (
    <div className="flex flex-col items-center gap-0.5">
      <span className={`text-xl font-bold ${highlight ? "text-indigo-400" : "text-slate-100"}`}>{value}</span>
      <span className="text-xs text-slate-500">{label}</span>
    </div>
  );
}

const CHIP_COLORS = {
  blue:   { active: "text-blue-300 bg-blue-900/40",   muted: "text-slate-600 bg-slate-700/40" },
  amber:  { active: "text-amber-300 bg-amber-900/40",  muted: "text-slate-600 bg-slate-700/40" },
  violet: { active: "text-violet-300 bg-violet-900/40", muted: "text-slate-600 bg-slate-700/40" },
};

function DueChip({ label, count, color }) {
  const c = CHIP_COLORS[color];
  return (
    <span className={`text-xs font-medium rounded-sm px-1.5 py-0.5 ${count > 0 ? c.active : c.muted}`}>
      {label} {count}
    </span>
  );
}

export function SummaryTab({ nodes, scopes }) {
  const today = todayString();

  return (
    <div className="space-y-4">
      {scopes.map((scope) => {
        const s = scopeStats(nodes, scope.id, today, graphScopesFor(scopes));
        const byType = dueTodayByType(nodes, scope.id, today, graphScopesFor(scopes));
        const pct = s.total > 0 ? Math.round((s.reviewed / s.total) * 100) : 0;
        return (
          <div key={scope.id} className="rounded-2xl border border-slate-700 bg-slate-800 p-5">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="font-semibold text-slate-100">{scope.label}</h2>
              <span className="text-xs text-slate-500">{s.nodeCount} nodes</span>
            </div>

            <div className="grid grid-cols-3 gap-2 mb-3">
              <StatCell label="Total cards" value={s.total} />
              <StatCell label="Reviewed" value={s.reviewed} />
              <StatCell label="Reps done" value={s.reps} />
            </div>

            <div className="flex items-center gap-2 mb-4">
              <span className="text-xs text-slate-500 mr-1">Due today</span>
              <DueChip label="Content" count={byType.content} color="blue" />
              <DueChip label="Exercises" count={byType.exercises} color="amber" />
              {GRAPH_STUDY_ENABLED && <DueChip label="Graph" count={byType.graph} color="violet" />}
            </div>

            {/* Progress bar */}
            <div className="h-1.5 rounded-full bg-slate-700 overflow-hidden">
              <div
                className="h-full rounded-full bg-indigo-500 transition-all"
                style={{ width: `${pct}%` }}
              />
            </div>
            <p className="text-xs text-slate-600 mt-1 text-right">{pct}% reviewed</p>
          </div>
        );
      })}
    </div>
  );
}
