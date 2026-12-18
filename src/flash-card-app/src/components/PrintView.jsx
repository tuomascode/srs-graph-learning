import { MarkdownMath } from "./MarkdownMath.jsx";
import { NotebookView } from "./NotebookView.jsx";

const SCREEN_PAGE = "mx-auto mb-6 max-w-3xl min-h-[24rem] rounded-lg border border-slate-300 bg-white p-10 shadow";

function imageSrc(nodeId, filename) {
  return `/api/node-image?nodeId=${encodeURIComponent(nodeId)}&filename=${encodeURIComponent(filename)}`;
}

function Side({ sheet, side }) {
  const { markdown, images, notebooks = [] } = sheet[side];
  return (
    <section className={`print-page ${SCREEN_PAGE}`}>
      <p className="mb-1 text-xs uppercase tracking-wide text-slate-500">
        {sheet.cardType}{sheet.scopeLabel ? ` · ${sheet.scopeLabel}` : ""} · {side}
      </p>
      <h2 className="mb-6 text-2xl font-bold text-slate-900">{sheet.label}</h2>
      {markdown && <MarkdownMath source={markdown} invert={false} />}
      {images.length > 0 && (
        <div className="mt-4 flex flex-col gap-3">
          {images.map((f) => <img key={f} src={imageSrc(sheet.nodeId, f)} alt={f} className="max-w-full" />)}
        </div>
      )}
      {notebooks.map((f) => <NotebookView key={f} nodeId={sheet.nodeId} filename={f} invert={false} />)}
    </section>
  );
}

export function PrintView({ sheets, reviewDate = null, onBack }) {
  const due = reviewDate ? `due on ${reviewDate}` : "due today";
  return (
    <div className="min-h-screen bg-slate-100 p-6 text-slate-900 print:bg-white print:p-0">
      <div className="no-print mx-auto mb-6 flex max-w-3xl items-center justify-between">
        <button type="button" onClick={onBack} className="text-sm text-indigo-600 hover:underline">
          ← Back
        </button>
        <span className="text-sm text-slate-500">
          {sheets.length} {sheets.length === 1 ? "card" : "cards"} {due} · prompt / blank / answer per card
        </span>
        <button
          type="button"
          onClick={() => window.print()}
          disabled={sheets.length === 0}
          className="rounded-lg bg-indigo-700 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-600 disabled:opacity-40"
        >
          Print / Save as PDF
        </button>
      </div>

      {sheets.length === 0 && <p className="text-center text-slate-500">No cards {due}.</p>}

      {sheets.map((sheet) => [
        <Side key={`${sheet.key}:prompt`} sheet={sheet} side="prompt" />,
        <section key={`${sheet.key}:blank`} className={`print-page ${SCREEN_PAGE} text-center text-xs text-slate-300`}>
          <span className="no-print">(blank page)</span>
          {" "}
        </section>,
        <Side key={`${sheet.key}:answer`} sheet={sheet} side="answer" />,
      ])}
    </div>
  );
}
