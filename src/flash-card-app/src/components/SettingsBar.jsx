export function SettingsBar({ dailyLimit, onChange, remaining, newCardsToday }) {
  return (
    <div className="mb-6">
      <div className="flex items-center justify-between text-sm text-slate-400">
        <span className="font-medium text-slate-300">{remaining} left in session</span>
        <div className="flex items-center gap-2">
          <span className="text-slate-500">Daily limit:</span>
          <button
            type="button"
            onClick={() => onChange(dailyLimit - 1)}
            disabled={dailyLimit <= 1}
            className="w-6 h-6 rounded-sm bg-slate-700 hover:bg-slate-600 disabled:opacity-30 font-bold leading-none"
          >
            −
          </button>
          <span className="w-8 text-center font-mono text-slate-200">{dailyLimit}</span>
          <button
            type="button"
            onClick={() => onChange(dailyLimit + 1)}
            className="w-6 h-6 rounded-sm bg-slate-700 hover:bg-slate-600 font-bold leading-none"
          >
            +
          </button>
        </div>
      </div>
      <div className="mt-1 text-xs text-slate-500">{newCardsToday} new today</div>
    </div>
  );
}
