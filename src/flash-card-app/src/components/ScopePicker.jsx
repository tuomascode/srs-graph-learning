import { useState } from "react";
import { graphScopesFor } from "../lib/config.js";
import { humaniseSlug } from "../lib/humanise.js";
import { dueTodayByType, scopeStats } from "../lib/stats.js";
import { todayString } from "../lib/sm2.js";

export function computeGroups(scopes) {
  const map = new Map();
  for (const scope of scopes) {
    const groupId = scope.id.split("/")[0];
    if (!map.has(groupId)) map.set(groupId, []);
    map.get(groupId).push(scope);
  }
  return [...map.entries()].map(([id, groupScopes]) => ({
    id,
    label: humaniseSlug(id),
    scopes: groupScopes,
  }));
}

function DueBadges({ byType }) {
  const anyDue = byType.content > 0 || byType.exercises > 0 || byType.graph > 0;
  if (!anyDue) return <span className="text-xs text-slate-600">0 due</span>;
  return (
    <>
      {byType.content > 0 && <span className="text-xs font-medium text-blue-300 bg-blue-900/40 rounded-sm px-1.5 py-0.5">C:{byType.content}</span>}
      {byType.exercises > 0 && <span className="text-xs font-medium text-amber-300 bg-amber-900/40 rounded-sm px-1.5 py-0.5">E:{byType.exercises}</span>}
      {byType.graph > 0 && <span className="text-xs font-medium text-violet-300 bg-violet-900/40 rounded-sm px-1.5 py-0.5">G:{byType.graph}</span>}
    </>
  );
}

function selectionButtonClass(isSelected) {
  return `rounded-xl border px-6 py-4 text-left transition-colors ${
    isSelected
      ? "border-indigo-500 bg-indigo-950 hover:bg-indigo-900"
      : "border-slate-700 bg-slate-800 hover:border-indigo-500 hover:bg-slate-700"
  }`;
}

export function ScopePicker({ scopes, nodes = [], today = todayString(), onPick }) {
  const groups = computeGroups(scopes);
  // Only use group phase when scopes are actually consolidated into fewer groups
  const multiGroup = groups.length > 1 && groups.length < scopes.length;

  const [internalPhase, setInternalPhase] = useState(multiGroup ? "group" : "scope");
  const [selectedGroups, setSelectedGroups] = useState(new Set());
  const [selected, setSelected] = useState(new Set());

  function toggleGroup(id) {
    setSelectedGroups((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  function toggleScope(id) {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  const totalDue = scopes.reduce((sum, { id }) => sum + scopeStats(nodes, id, today, graphScopesFor(scopes)).dueToday, 0);

  if (internalPhase === "group") {
    const confirmGroup = selectedGroups.size > 0
      ? () => { setSelected(new Set()); setInternalPhase("scope"); }
      : () => onPick([]);
    const confirmGroupLabel = selectedGroups.size > 0
      ? `Choose graphs from ${selectedGroups.size} ${selectedGroups.size === 1 ? "topic" : "topics"} →`
      : "All topics →";

    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-slate-950 p-6">
        <h1 className="mb-2 text-2xl font-bold text-slate-100">Flashcards</h1>
        <p className="mb-10 text-sm text-slate-400">Which topics do you want to study?</p>
        <div className="flex flex-col gap-3 w-full max-w-xs">
          {groups.map(({ id, label, scopes: groupScopes }) => {
            const isSelected = selectedGroups.has(id);
            const byType = groupScopes.reduce(
              (sum, s) => {
                const d = dueTodayByType(nodes, s.id, today, graphScopesFor(scopes));
                return { content: sum.content + d.content, exercises: sum.exercises + d.exercises, graph: sum.graph + d.graph };
              },
              { content: 0, exercises: 0, graph: 0 },
            );
            return (
              <button key={id} type="button" onClick={() => toggleGroup(id)} className={selectionButtonClass(isSelected)}>
                <div className="flex items-center justify-between">
                  <div>
                    <span className="font-semibold text-slate-100">{label}</span>
                    <span className="ml-2 text-xs text-slate-500">{groupScopes.length} {groupScopes.length === 1 ? "graph" : "graphs"}</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <DueBadges byType={byType} />
                    {isSelected && <span className="text-indigo-400 text-sm ml-1">✓</span>}
                  </div>
                </div>
              </button>
            );
          })}

          <button
            type="button"
            onClick={confirmGroup}
            className="mt-2 rounded-xl border border-indigo-600 bg-indigo-700 hover:bg-indigo-600 px-6 py-4 text-left transition-colors"
          >
            <div className="flex items-center justify-between">
              <span className="font-semibold text-white">
                {confirmGroupLabel}
              </span>
              {selectedGroups.size === 0 && (
                totalDue > 0
                  ? <span className="text-xs font-medium text-amber-300 bg-amber-900/40 rounded-sm px-1.5 py-0.5">{totalDue} due</span>
                  : <span className="text-xs text-slate-600">0 due</span>
              )}
            </div>
          </button>
        </div>
      </div>
    );
  }

  // Scope phase — filtered to selected groups, then to those with cards due today
  const visibleScopes = (multiGroup
    ? scopes.filter((s) => selectedGroups.has(s.id.split("/")[0]))
    : scopes
  ).filter((s) => scopeStats(nodes, s.id, today, graphScopesFor(scopes)).dueToday > 0);

  const allVisibleScopeIds = visibleScopes.map((s) => s.id);
  const visibleDue = visibleScopes.reduce((sum, { id }) => sum + scopeStats(nodes, id, today, graphScopesFor(scopes)).dueToday, 0);

  const confirmScope = selected.size > 0
    ? () => onPick([...selected])
    : () => onPick(multiGroup ? allVisibleScopeIds : []);
  const confirmScopeLabel = selected.size > 0
    ? `Start studying → ${selected.size} ${selected.size === 1 ? "graph" : "graphs"}`
    : multiGroup ? "All in these topics →" : "All graphs →";
  const confirmScopeDue = selected.size === 0 ? visibleDue : null;

  if (visibleScopes.length === 0) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-slate-950 p-6 text-center">
        <p className="text-2xl font-bold text-slate-100 mb-3">All caught up!</p>
        <p className="text-sm text-slate-400 max-w-xs leading-relaxed">
          No cards are due in any of your active graphs today.
        </p>
        <p className="text-sm text-slate-500 max-w-xs leading-relaxed mt-2">
          Come back tomorrow, or open the graph app to mark more topics for review.
        </p>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-slate-950 p-6">
      <h1 className="mb-2 text-2xl font-bold text-slate-100">Flashcards</h1>
      <p className="mb-10 text-sm text-slate-400">Which graphs do you want to study?</p>
      <div className="flex flex-col gap-3 w-full max-w-xs">
        {multiGroup && (
          <button
            type="button"
            onClick={() => setInternalPhase("group")}
            className="text-xs text-indigo-400 hover:underline text-left pb-1"
          >
            ← Topics
          </button>
        )}

        {visibleScopes.map(({ id, label }) => {
          const isSelected = selected.has(id);
          const byType = dueTodayByType(nodes, id, today, graphScopesFor(scopes));
          return (
            <button key={id} type="button" onClick={() => toggleScope(id)} className={selectionButtonClass(isSelected)}>
              <div className="flex items-center justify-between">
                <span className="font-semibold text-slate-100">{label}</span>
                <div className="flex items-center gap-1.5">
                  <DueBadges byType={byType} />
                  {isSelected && <span className="text-indigo-400 text-sm ml-1">✓</span>}
                </div>
              </div>
            </button>
          );
        })}

        <button
          type="button"
          onClick={confirmScope}
          className="mt-2 rounded-xl border border-indigo-600 bg-indigo-700 hover:bg-indigo-600 px-6 py-4 text-left transition-colors"
        >
          <div className="flex items-center justify-between">
            <span className="font-semibold text-white">
              {confirmScopeLabel}
            </span>
            {confirmScopeDue !== null && (
              confirmScopeDue > 0
                ? <span className="text-xs font-medium text-amber-300 bg-amber-900/40 rounded-sm px-1.5 py-0.5">{confirmScopeDue} due</span>
                : <span className="text-xs text-slate-600">0 due</span>
            )}
          </div>
        </button>
      </div>
    </div>
  );
}
