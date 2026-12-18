import { useEffect, useState } from "react";
import { MAX_CUSTOM_DAYS } from "../../lib/sm2.js";
import { humaniseDays, humaniseSlug } from "../../lib/humanise.js";
import { previewIntervals } from "../../lib/queue.js";
import { parseExercise, parseHint } from "../../lib/parse.js";
import { MarkdownMath } from "../MarkdownMath.jsx";
import { NotebookView } from "../NotebookView.jsx";
import { ScopeGraph } from "./ScopeGraph.jsx";

const RATINGS = [
  { quality: 1, label: "Bad", className: "bg-rose-700 hover:bg-rose-600" },
  { quality: 3, label: "Neutral", className: "bg-slate-600 hover:bg-slate-500" },
  { quality: 5, label: "Good", className: "bg-emerald-700 hover:bg-emerald-600" },
];

function CustomInterval({ onSchedule }) {
  const [days, setDays] = useState("");
  const n = Number(days);
  const valid = Number.isInteger(n) && n >= 1 && n <= MAX_CUSTOM_DAYS;
  return (
    <form
      className="flex items-center gap-2 mt-3"
      onSubmit={(e) => { e.preventDefault(); if (valid) onSchedule(n); }}
    >
      <label htmlFor="custom-days" className="text-xs text-slate-400">Review again in</label>
      <input
        id="custom-days"
        type="number"
        min={1}
        max={MAX_CUSTOM_DAYS}
        step={1}
        value={days}
        onChange={(e) => setDays(e.target.value)}
        className="w-20 rounded-md border border-slate-600 bg-slate-900 px-2 py-1 text-sm text-slate-200"
      />
      <span className="text-xs text-slate-400">days</span>
      <button
        type="submit"
        disabled={!valid}
        className="ml-auto rounded-lg px-3 py-1 text-xs font-semibold text-white transition-colors bg-indigo-700 hover:bg-indigo-600 disabled:opacity-40 disabled:hover:bg-indigo-700"
      >
        Set{valid ? ` (${humaniseDays(n)})` : ""}
      </button>
    </form>
  );
}

function RatingRow({ card, onRate, onSchedule }) {
  const intervals = previewIntervals(card);
  return (
    <>
      <div className="flex gap-3">
        {RATINGS.map(({ quality, label, className }) => (
          <button
            key={quality}
            type="button"
            onClick={() => onRate(quality)}
            className={`flex-1 rounded-lg py-2 text-sm font-semibold text-white transition-colors ${className}`}
          >
            {label}
            <span className="block text-xs font-normal text-white/70">{humaniseDays(intervals[quality])}</span>
          </button>
        ))}
      </div>
      {onSchedule && <CustomInterval key={`${card.nodeId}:${card.requeueKey ?? 0}`} onSchedule={onSchedule} />}
    </>
  );
}

function ReviewLaterButton({ card, onReview }) {
  if ((card.state.seenCount ?? 0) !== 0) return null;
  return (
    <button
      type="button"
      onClick={onReview}
      className="w-full rounded-lg py-2 mb-3 text-sm font-semibold text-white transition-colors bg-teal-700 hover:bg-teal-600"
    >
      Review — come back to this
    </button>
  );
}

function CardActions({ card, onRate, onSchedule, onReview }) {
  return (
    <>
      <ReviewLaterButton card={card} onReview={onReview} />
      <RatingRow card={card} onRate={onRate} onSchedule={onSchedule} />
    </>
  );
}

function NodeImages({ nodeId, files }) {
  if (!files?.length) return null;
  return (
    <div className="flex flex-col gap-3 mt-4">
      {files.map((f) => (
        <img
          key={f}
          src={`/api/node-image?nodeId=${encodeURIComponent(nodeId)}&filename=${encodeURIComponent(f)}`}
          alt={f}
          className="rounded-lg shadow-md max-w-full"
        />
      ))}
    </div>
  );
}

function scopeLabelOf(nodeId) {
  const parts = nodeId.split("/");
  return parts.length > 1 ? humaniseSlug(parts[parts.length - 2]) : null;
}

// Full class strings (not interpolated) so Tailwind's scanner keeps them.
const THEMES = {
  content: { shell: "border-blue-800 bg-blue-950", badge: "bg-blue-900 text-blue-300", label: "text-slate-400" },
  exercise: { shell: "border-amber-800 bg-slate-800", badge: "bg-amber-900 text-amber-300", label: "text-slate-500" },
  graph: { shell: "border-violet-800 bg-violet-950", badge: "bg-violet-900 text-violet-300", label: "text-slate-400" },
};

function CardChrome({ card, onReload, children }) {
  const theme = THEMES[card.cardType];
  const scopeLabel = scopeLabelOf(card.nodeId);
  return (
    <div className={`rounded-2xl border p-6 shadow-xl ${theme.shell}`}>
      <div className="mb-4 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className={`rounded-full px-3 py-0.5 text-xs font-medium uppercase tracking-wide ${theme.badge}`}>
            {card.cardType}
          </span>
          <span className={`text-xs ${theme.label}`}>{card.label}</span>
          {scopeLabel && <span className="text-xs text-slate-600">· {scopeLabel}</span>}
        </div>
        {onReload && (
          <button type="button" onClick={onReload} title="Reload content from disk" className="text-slate-600 hover:text-slate-400 text-xs transition-colors">
            ↻
          </button>
        )}
      </div>
      {children}
    </div>
  );
}

// A new key remounts CardView, so every card (including a requeued or
// reloaded one) starts face down. Resetting `flipped` in an effect instead
// rendered the next card's answer for one frame before the reset.
export function cardKey(card) {
  return `${card.nodeId}|${card.cardType}|${card.requeueKey ?? 0}|${card.reloadKey ?? 0}`;
}

export function CardView({ card, onRate, onSchedule, onReview, onReload, allNodes, edges }) {
  const [flipped, setFlipped] = useState(false);

  // Space to flip
  useEffect(() => {
    function onKey(e) {
      if (e.code !== "Space") return;
      if (e.target.closest("input, textarea, button")) return;
      if (flipped) return;
      e.preventDefault();
      setFlipped(true);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [flipped]);

  if (card.cardType === "exercise") {
    return <ExerciseCard card={card} flipped={flipped} onFlip={() => setFlipped(true)} onRate={onRate} onSchedule={onSchedule} onReview={onReview} onReload={onReload} />;
  }

  if (card.cardType === "graph") {
    return <GraphCard card={card} flipped={flipped} onFlip={() => setFlipped(true)} onRate={onRate} onSchedule={onSchedule} onReview={onReview} onReload={onReload} allNodes={allNodes} edges={edges} />;
  }

  const { body: contentBody, hint } = parseHint(card.content);

  return (
    <CardChrome card={card} onReload={onReload}>
      <p className={`text-base text-slate-200 mb-6 ${flipped ? "text-slate-500" : ""}`}>
        {`What does "${card.label}" describe?`}
      </p>

      {!flipped && hint && (
        <div className="mt-4 rounded-lg border border-blue-900 bg-blue-950/60 px-4 py-3">
          <p className="text-xs text-blue-500 uppercase tracking-wide font-medium mb-2">Hint</p>
          <MarkdownMath source={hint} />
        </div>
      )}

      {flipped ? (
        <>
          <div className="border-t border-blue-800 pt-4 mb-6">
            <MarkdownMath source={contentBody || "_No content._"} />
            <NodeImages nodeId={card.nodeId} files={card.images} />
          </div>
          <CardActions card={card} onRate={onRate} onSchedule={onSchedule} onReview={onReview} />
        </>
      ) : (
        <button
          type="button"
          onClick={() => setFlipped(true)}
          className="w-full rounded-lg py-2.5 text-sm font-semibold text-white transition-colors bg-blue-700 hover:bg-blue-600"
        >
          Flip <span className="font-normal text-xs text-blue-300">[Space]</span>
        </button>
      )}
    </CardChrome>
  );
}

function ExerciseCard({ card, flipped, onFlip, onRate, onSchedule, onReview, onReload }) {
  const { task, answer } = parseExercise(card.content);
  return (
    <CardChrome card={card} onReload={onReload}>
      <div className="mb-6">
        <MarkdownMath source={task || "_No content._"} />
        <NodeImages nodeId={card.nodeId} files={card.taskImages} />
      </div>

      {flipped ? (
        <>
          {(answer || card.answerImages?.length > 0 || card.notebooks?.length > 0) && (
            <div className="border-t border-slate-700 pt-4 mb-4">
              <p className="text-xs text-amber-500 uppercase tracking-wide font-medium mb-2">Answer</p>
              {answer && <MarkdownMath source={answer} />}
              <NodeImages nodeId={card.nodeId} files={card.answerImages} />
              {card.notebooks?.map((f) => <NotebookView key={f} nodeId={card.nodeId} filename={f} />)}
            </div>
          )}
          <p className="text-sm text-slate-400 mb-4">
            How did it go? Rate your performance on paper.
          </p>
          <CardActions card={card} onRate={onRate} onSchedule={onSchedule} onReview={onReview} />
        </>
      ) : (
        <button
          type="button"
          onClick={onFlip}
          className="w-full rounded-lg bg-amber-700 py-2.5 text-sm font-semibold text-white hover:bg-amber-600 transition-colors"
        >
          Done — self-evaluate <span className="text-amber-300 font-normal text-xs">[Space]</span>
        </button>
      )}
    </CardChrome>
  );
}

function GraphCard({ card, flipped, onFlip, onRate, onSchedule, onReview, onReload, allNodes, edges }) {
  const prefix = card.nodeId + "/";
  const nodeCount = (allNodes ?? []).filter(
    (n) => n.id.startsWith(prefix) && !n.id.slice(prefix.length).includes("/")
  ).length;

  return (
    <CardChrome card={card} onReload={onReload}>
      <p className={`text-base font-semibold text-slate-100 mb-2 ${flipped ? "text-slate-500" : ""}`}>
        Draw the graph for: <em>{card.label}</em>
      </p>

      {!flipped && (
        <p className="text-sm text-violet-400 mb-4">
          {nodeCount} {nodeCount !== 1 ? "nodes" : "node"}
        </p>
      )}

      {!flipped && card.content && (
        <div className="mb-6">
          <MarkdownMath source={card.content} />
        </div>
      )}

      {flipped ? (
        <>
          <div className="border-t border-violet-800 pt-4 mb-6">
            <p className="text-xs text-violet-400 uppercase tracking-wide font-medium mb-3">Sub-graph</p>
            <ScopeGraph scopeId={card.nodeId} allNodes={allNodes} edges={edges} />
          </div>
          <CardActions card={card} onRate={onRate} onSchedule={onSchedule} onReview={onReview} />
        </>
      ) : (
        <button
          type="button"
          onClick={onFlip}
          className="w-full rounded-lg bg-violet-700 py-2.5 text-sm font-semibold text-white hover:bg-violet-600 transition-colors"
        >
          Show sub-graph <span className="font-normal text-xs text-violet-300">[Space]</span>
        </button>
      )}
    </CardChrome>
  );
}
