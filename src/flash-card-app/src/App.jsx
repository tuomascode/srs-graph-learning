import { useState } from "react";
import { CardView, cardKey } from "./components/card/CardView.jsx";
import { DoneScreen } from "./components/DoneScreen.jsx";
import { PrintView } from "./components/PrintView.jsx";
import { ScopePicker } from "./components/ScopePicker.jsx";
import { SettingsBar } from "./components/SettingsBar.jsx";
import { StatsPage } from "./components/stats/StatsPage.jsx";
import { StudyModePicker } from "./components/StudyModePicker.jsx";
import { useGraph } from "./hooks/useGraph.js";
import { useSession } from "./hooks/useSession.js";
import { buildPrintSheets } from "./lib/print.js";
import { buildQueue } from "./lib/queue.js";
import { todayString } from "./lib/sm2.js";
import { newCardsIntroducedOn } from "./lib/stats.js";

// Phase: "scope-pick" | "mode-pick" | "reviewing" | "done" | "stats" | "print"
// selectedScopes: string[] — empty = all scopes, otherwise subset of scope ids
// reviewDate: null = today; otherwise an earlier "YYYY-MM-DD" the whole app acts as if it were
//   (for entering cards that were reviewed on paper on that day)

export default function App() {
  const [reviewDate, setReviewDate] = useState(null);
  return (
    <>
      {reviewDate && (
        <div className="no-print sticky top-0 z-50 flex items-center justify-center gap-3 bg-amber-900/90 px-4 py-2 text-xs text-amber-100">
          <span>📅 Reviewing as of <strong>{reviewDate}</strong> — ratings are scheduled from that day</span>
          <button type="button" onClick={() => setReviewDate(null)} className="font-semibold text-amber-300 hover:underline">
            Back to today
          </button>
        </div>
      )}
      <Phases reviewDate={reviewDate} onReviewDateChange={setReviewDate} />
    </>
  );
}

function Phases({ reviewDate, onReviewDateChange }) {
  const graph = useGraph();
  const [phase, setPhase] = useState("scope-pick");
  const [selectedScopes, setSelectedScopes] = useState([]);
  const [studyMode, setStudyMode] = useState(null);
  const [freezeBusy, setFreezeBusy] = useState(false);

  if (graph.status === "loading") {
    return <Screen><p className="text-slate-400">Loading graph…</p></Screen>;
  }

  if (graph.status === "error") {
    return <Screen><p className="text-rose-400">{graph.error}</p></Screen>;
  }

  if (graph.scopes.length === 0) {
    const s = graph.stats;
    return (
      <Screen>
        <div className="text-sm text-center max-w-sm space-y-3">
          <p className="text-amber-300 font-medium">No graphs ready for review</p>
          <p className="text-slate-400 text-xs">
            Add <code className="text-amber-200">"learningComplete": true</code> to a{" "}
            <code className="text-amber-200">graph.json</code> to opt a subgraph in.
          </p>
          {s && (
            <div className="rounded-lg border border-slate-800 bg-slate-900 px-4 py-3 text-left space-y-1 text-xs text-slate-500">
              <p>{s.nodeDirs} node {s.nodeDirs === 1 ? "dir" : "dirs"} found</p>
              <p>{s.graphJsons} subgraph {s.graphJsons === 1 ? "graph.json" : "graph.jsons"} found</p>
              <p>{s.readyScopes} ready (learningComplete)</p>
            </div>
          )}
        </div>
      </Screen>
    );
  }

  if (phase === "stats") {
    return <StatsPage nodes={graph.nodes} scopes={graph.scopes} onBack={() => setPhase("scope-pick")} />;
  }

  const today = reviewDate ?? todayString();
  const newCardsToday = reviewDate ? newCardsIntroducedOn(graph.nodes, reviewDate) : (graph.stats?.newCardsToday ?? 0);

  if (phase === "print") {
    const queue = buildQueue(graph.nodes, ["content", "exercises"], graph.settings.dailyLimit, today, graph.scopes, graph.edges, newCardsToday);
    return <PrintView sheets={buildPrintSheets(queue)} reviewDate={reviewDate} onBack={() => setPhase("scope-pick")} />;
  }

  const refreshBtn = (
    <button
      type="button"
      onClick={graph.refresh}
      disabled={graph.refreshing}
      className="fixed bottom-6 left-6 rounded-full bg-slate-800 border border-slate-700 px-4 py-2 text-xs font-medium text-slate-400 hover:text-slate-200 hover:border-slate-500 transition-colors shadow-lg disabled:opacity-40"
    >
      {graph.refreshing ? "…" : "↺ Refresh"}
    </button>
  );

  const statsBtn = (
    <button
      type="button"
      onClick={() => setPhase("stats")}
      className="fixed bottom-6 right-6 rounded-full bg-slate-800 border border-slate-700 px-4 py-2 text-xs font-medium text-slate-400 hover:text-slate-200 hover:border-slate-500 transition-colors shadow-lg"
    >
      Stats →
    </button>
  );

  const printBtn = (
    <button
      type="button"
      onClick={() => setPhase("print")}
      className="fixed bottom-20 right-6 rounded-full bg-slate-800 border border-slate-700 px-4 py-2 text-xs font-medium text-slate-400 hover:text-slate-200 hover:border-slate-500 transition-colors shadow-lg"
    >
      🖨 Import cards to be reviewed
    </button>
  );

  const pastDayPicker = (
    <label className="fixed bottom-[8.5rem] right-6 flex items-center gap-2 rounded-full bg-slate-800 border border-slate-700 px-4 py-2 text-xs font-medium text-slate-400 shadow-lg">
      📅 Review as of
      <input
        type="date"
        value={today}
        max={todayString()}
        onChange={(e) => {
          const d = e.target.value;
          onReviewDateChange(d && d < todayString() ? d : null);
        }}
        className="rounded bg-slate-900 px-1 text-slate-200 [color-scheme:dark]"
      />
    </label>
  );

  const frozenSince = graph.settings.frozenSince ?? null;

  async function handleFreezeToggle() {
    setFreezeBusy(true);
    try {
      await fetch(frozenSince ? "/api/unfreeze" : "/api/freeze", { method: "POST" });
      graph.refresh();
    } finally {
      setFreezeBusy(false);
    }
  }

  const freezeBtn = (
    <button
      type="button"
      onClick={handleFreezeToggle}
      disabled={freezeBusy}
      className="fixed bottom-20 left-6 rounded-full bg-slate-800 border border-slate-700 px-4 py-2 text-xs font-medium text-slate-400 hover:text-slate-200 hover:border-slate-500 transition-colors shadow-lg disabled:opacity-40"
    >
      {freezeBusy ? "…" : frozenSince ? `▶ Unfreeze (frozen since ${frozenSince})` : "❄️ Freeze"}
    </button>
  );

  const scopedNodes = selectedScopes.length > 0
    ? graph.nodes.filter((n) => selectedScopes.some((s) => n.id.startsWith(s + "/")))
    : graph.nodes;

  const scopedScopes = selectedScopes.length > 0
    ? graph.scopes.filter((s) => selectedScopes.includes(s.id))
    : graph.scopes;

  const scopedEdges = selectedScopes.length > 0
    ? (graph.edges ?? []).filter((e) => selectedScopes.some((s) => e.source.startsWith(s + "/") && e.target.startsWith(s + "/")))
    : (graph.edges ?? []);

  if (phase === "scope-pick") {
    // Auto-advance when only one scope exists
    if (graph.scopes.length === 1) {
      const only = graph.scopes[0];
      const onlyNodes = graph.nodes.filter((n) => n.id.startsWith(only.id + "/"));
      return (
        <>
          <StudyModePicker
            scopeLabel={only.label}
            nodes={onlyNodes}
            scopes={[only]}
            today={today}
            onPick={(mode) => { setSelectedScopes([only.id]); setStudyMode(mode); setPhase("reviewing"); }}
            onBack={null}
          />
          {refreshBtn}
          {statsBtn}
          {printBtn}
          {pastDayPicker}
          {freezeBtn}
        </>
      );
    }
    return (
      <>
        <ScopePicker
          scopes={graph.scopes}
          nodes={graph.nodes}
          today={today}
          onPick={(scopeIds) => { setSelectedScopes(scopeIds); setPhase("mode-pick"); }}
        />
        {refreshBtn}
        {statsBtn}
        {printBtn}
        {pastDayPicker}
        {freezeBtn}
      </>
    );
  }

  if (phase === "mode-pick") {
    return (
      <>
        <StudyModePicker
          scopeLabel={buildScopeLabel(selectedScopes, graph.scopes)}
          nodes={scopedNodes}
          scopes={scopedScopes}
          today={today}
          onPick={(mode) => { setStudyMode(mode); setPhase("reviewing"); }}
          onBack={graph.scopes.length > 1 ? () => setPhase("scope-pick") : null}
        />
        {refreshBtn}
        {freezeBtn}
      </>
    );
  }

  return (
    <ReviewScreen
      key={`${graph.version}:${today}`}
      nodes={scopedNodes}
      scopes={scopedScopes}
      edges={scopedEdges}
      mode={studyMode}
      initialLimit={graph.settings.dailyLimit}
      newCardsToday={newCardsToday}
      today={today}
      scopeLabel={buildScopeLabel(selectedScopes, graph.scopes)}
      onChangeScope={() => { setPhase("scope-pick"); setStudyMode(null); setSelectedScopes([]); graph.refresh(); }}
      onChangeMode={() => { setPhase("mode-pick"); graph.refresh(); }}
      onRefresh={graph.refresh}
      refreshing={graph.refreshing}
    />
  );
}

function buildScopeLabel(selectedScopes, allScopes) {
  if (selectedScopes.length === 0) return "All graphs";
  const labels = selectedScopes.map((id) => allScopes.find((s) => s.id === id)?.label ?? id);
  if (labels.length <= 2) return labels.join(" + ");
  return `${labels[0]} + ${labels[1]} + ${labels.length - 2} more`;
}

function ReviewScreen({ nodes, scopes = [], edges = [], mode, initialLimit, newCardsToday = 0, today, scopeLabel, onChangeScope, onChangeMode, onRefresh, refreshing }) {
  const session = useSession(nodes, mode, initialLimit, scopes, edges, newCardsToday, today);

  async function handleReload() {
    const card = session.currentCard;
    if (!card || card.cardType === "graph") return;
    const qs = new URLSearchParams({ nodeId: card.nodeId, cardType: card.cardType });
    if (card.cardType === "exercise") qs.set("filename", card.filename);
    const res = await fetch(`/api/node-content?${qs}`);
    if (!res.ok) return;
    const { content } = await res.json();
    session.reloadCurrentCard(content);
  }

  if (session.isDone) {
    return (
      <Screen>
        <DoneScreen
          nextReviewDate={session.nextReviewDate}
          onChangeMode={onChangeMode}
          onChangeScope={onChangeScope}
        />
      </Screen>
    );
  }

  const columnWidth = { graph: "max-w-4xl", exercise: "max-w-3xl" }[session.currentCard?.cardType] ?? "max-w-lg";
  return (
    <div className="min-h-screen bg-slate-950 p-4 pb-12 text-slate-100 md:p-8">
      <div className={`mx-auto ${columnWidth}`}>
        <header className="mb-6 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button type="button" onClick={onChangeScope} className="text-xs text-indigo-400 hover:underline">
              ← Graphs
            </button>
            <button type="button" onClick={onChangeMode} className="text-xs text-slate-500 hover:underline">
              Mode
            </button>
            <button type="button" onClick={onRefresh} disabled={refreshing} className="text-xs text-slate-500 hover:underline disabled:opacity-40">
              {refreshing ? "…" : "↺ Refresh"}
            </button>
          </div>
          <span className="text-xs text-slate-500">
            {scopeLabel} · {mode.join(" + ")}
          </span>
        </header>

        <SettingsBar
          dailyLimit={session.dailyLimit}
          onChange={session.setDailyLimit}
          remaining={session.remaining}
          newCardsToday={session.newCardsTodayCount}
        />

        <CardView key={cardKey(session.currentCard)} card={session.currentCard} onRate={session.rate} onSchedule={session.schedule} onReview={session.review} onReload={handleReload} allNodes={nodes} edges={edges} />
      </div>
    </div>
  );
}

function Screen({ children }) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-950 p-6">
      {children}
    </div>
  );
}
