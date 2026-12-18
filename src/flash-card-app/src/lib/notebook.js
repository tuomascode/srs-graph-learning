const ANSI_RE = /\u001b\[[0-9;]*[A-Za-z]/g;
const BASE64_IMAGE_MIMES = ["image/png", "image/jpeg"];

const joinText = (v) => (Array.isArray(v) ? v.join("") : v ?? "");

function parseRichOutput(data = {}) {
  const b64Mime = BASE64_IMAGE_MIMES.find((m) => data[m]);
  if (b64Mime) {
    return { kind: "image", src: `data:${b64Mime};base64,${joinText(data[b64Mime]).replace(/\s/g, "")}` };
  }
  if (data["image/svg+xml"]) {
    return { kind: "image", src: `data:image/svg+xml;charset=utf-8,${encodeURIComponent(joinText(data["image/svg+xml"]))}` };
  }
  // text/html (e.g. pandas tables) is deliberately not rendered — raw HTML injection.
  if (data["text/plain"]) return { kind: "text", text: joinText(data["text/plain"]) };
  return null;
}

function parseOutput(out) {
  switch (out.output_type) {
    case "stream":
      return { kind: "text", text: joinText(out.text) };
    case "error": {
      const tb = (out.traceback ?? []).join("\n").replace(ANSI_RE, "");
      return { kind: "error", text: tb || `${out.ename}: ${out.evalue}` };
    }
    case "display_data":
    case "execute_result":
      return parseRichOutput(out.data);
    default:
      return null;
  }
}

/**
 * Normalises an nbformat-4 notebook into renderable cells.
 * Returns { type: "markdown"|"code", source, executionCount?, outputs }[]
 * where each output is { kind: "text"|"error", text } or { kind: "image", src }.
 */
export function parseNotebook(nb) {
  const cells = [];
  for (const cell of nb?.cells ?? []) {
    if (cell.cell_type === "markdown") {
      cells.push({ type: "markdown", source: joinText(cell.source), outputs: [] });
    } else if (cell.cell_type === "code") {
      cells.push({
        type: "code",
        source: joinText(cell.source),
        executionCount: cell.execution_count ?? null,
        outputs: (cell.outputs ?? []).map(parseOutput).filter(Boolean),
      });
    }
  }
  return cells;
}
