import { graphScopesFor } from "../../lib/config.js";
import { addDays, todayString } from "../../lib/sm2.js";
import { countDue } from "../../lib/stats.js";

const DAYS = 7;

function dayLabel(dateStr, today) {
  if (dateStr === today) return "Today";
  if (dateStr === addDays(today, 1)) return "Tomorrow";
  // Use noon to avoid local-timezone date shift
  const d = new Date(dateStr + "T12:00:00");
  return d.toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric" });
}

export function ScheduleTab({ nodes, scopes }) {
  const today = todayString();
  const days = Array.from({ length: DAYS }, (_, i) => addDays(today, i));

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-base border-collapse">
        <thead>
          <tr>
            <th className="py-3 pr-6 text-left text-xs font-medium text-slate-500 uppercase tracking-wide whitespace-nowrap">
              Day
            </th>
            {scopes.length > 1 && (
              <th className="py-3 px-4 text-center text-xs font-medium text-slate-500 uppercase tracking-wide">
                All
              </th>
            )}
            {scopes.map((s) => (
              <th key={s.id} className="py-3 px-4 text-center text-xs font-medium text-slate-500 uppercase tracking-wide whitespace-nowrap">
                {s.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {days.map((dateStr, i) => {
            const isToday = i === 0;
            const perScope = scopes.map((s) => countDue(nodes, s.id, dateStr, isToday, graphScopesFor(scopes)));
            const total = perScope.reduce((a, b) => a + b, 0);
            return (
              <tr
                key={dateStr}
                className={`border-t border-slate-800 ${isToday ? "bg-slate-800/50" : ""}`}
              >
                <td className={`py-4 pr-6 whitespace-nowrap font-medium ${isToday ? "text-slate-100" : "text-slate-400"}`}>
                  {dayLabel(dateStr, today)}
                </td>
                {scopes.length > 1 && (
                  <td className="py-4 px-4 text-center">
                    <span className={total > 0 ? "text-slate-200 font-semibold" : "text-slate-600"}>
                      {total > 0 ? total : "–"}
                    </span>
                  </td>
                )}
                {perScope.map((count, j) => (
                  <td key={scopes[j].id} className="py-4 px-4 text-center">
                    <span className={count > 0 ? "text-indigo-400 font-semibold" : "text-slate-600"}>
                      {count > 0 ? count : "–"}
                    </span>
                  </td>
                ))}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
