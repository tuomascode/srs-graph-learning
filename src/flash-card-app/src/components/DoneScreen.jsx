export function DoneScreen({ nextReviewDate, onChangeMode, onChangeScope }) {
  return (
    <div className="flex flex-col items-center text-center py-10">
      <div className="text-4xl mb-4">✓</div>
      <h2 className="text-xl font-bold text-slate-100 mb-2">All cards reviewed</h2>
      {nextReviewDate ? (
        <p className="text-sm text-slate-400 mb-8">
          Next review due: <span className="text-slate-200 font-mono">{nextReviewDate}</span>
        </p>
      ) : (
        <p className="text-sm text-slate-400 mb-8">No upcoming reviews scheduled.</p>
      )}
      <div className="flex flex-col gap-2 w-full max-w-xs">
        <button
          type="button"
          onClick={onChangeMode}
          className="rounded-lg border border-slate-600 px-5 py-2 text-sm text-slate-300 hover:bg-slate-700 transition-colors"
        >
          Change study mode
        </button>
        <button
          type="button"
          onClick={onChangeScope}
          className="rounded-lg border border-slate-700 px-5 py-2 text-sm text-slate-500 hover:bg-slate-800 transition-colors"
        >
          Change graph
        </button>
      </div>
    </div>
  );
}
