import { describe, expect, it } from "vitest";
import { parseNotebook } from "../../src/lib/notebook.js";

// Trimmed from a real exercise notebook (exponential random variable statistics).
const NOTEBOOK = {
  nbformat: 4,
  nbformat_minor: 5,
  metadata: { kernelspec: { language: "python", name: "python3" } },
  cells: [
    {
      cell_type: "code",
      execution_count: 113,
      metadata: {},
      outputs: [],
      source: ["import numpy as np\n", "import matplotlib.pyplot as plt"],
    },
    {
      cell_type: "markdown",
      metadata: {},
      source: ["Generate the sample and calculate $E[Y]$:"],
    },
    {
      cell_type: "code",
      execution_count: 114,
      metadata: {},
      outputs: [{ output_type: "stream", name: "stdout", text: ["Y mean: 1.661\n", "Y var: 4.710\n"] }],
      source: "print(Y.mean())",
    },
    {
      cell_type: "code",
      execution_count: 115,
      metadata: {},
      outputs: [
        {
          output_type: "display_data",
          metadata: {},
          data: { "image/png": "iVBORw0KGgo=\n", "text/plain": ["<Figure size 640x480 with 1 Axes>"] },
        },
      ],
      source: ["plt.hist(Y)"],
    },
  ],
};

describe("parseNotebook", () => {
  it("joins source arrays and keeps cell order and type", () => {
    const cells = parseNotebook(NOTEBOOK);
    expect(cells.map((c) => c.type)).toEqual(["code", "markdown", "code", "code"]);
    expect(cells[0].source).toBe("import numpy as np\nimport matplotlib.pyplot as plt");
    expect(cells[1].source).toBe("Generate the sample and calculate $E[Y]$:");
    expect(cells[2].source).toBe("print(Y.mean())");
  });

  it("keeps the execution count on code cells", () => {
    const cells = parseNotebook(NOTEBOOK);
    expect(cells[0].executionCount).toBe(113);
    expect(cells[1].executionCount).toBeUndefined();
  });

  it("stream output becomes text", () => {
    const [, , printCell] = parseNotebook(NOTEBOOK);
    expect(printCell.outputs).toEqual([{ kind: "text", text: "Y mean: 1.661\nY var: 4.710\n" }]);
  });

  it("image output wins over text/plain and becomes a base64 data URI", () => {
    const [, , , plotCell] = parseNotebook(NOTEBOOK);
    expect(plotCell.outputs).toEqual([{ kind: "image", src: "data:image/png;base64,iVBORw0KGgo=" }]);
  });

  it("svg output is URI-encoded, not base64", () => {
    const [cell] = parseNotebook({
      cells: [{ cell_type: "code", source: "", outputs: [{ output_type: "display_data", data: { "image/svg+xml": ["<svg>", "</svg>"] } }] }],
    });
    expect(cell.outputs[0]).toEqual({ kind: "image", src: "data:image/svg+xml;charset=utf-8,%3Csvg%3E%3C%2Fsvg%3E" });
  });

  it("execute_result with only text/html falls back to text/plain", () => {
    const [cell] = parseNotebook({
      cells: [{
        cell_type: "code",
        source: "df",
        outputs: [{ output_type: "execute_result", data: { "text/html": "<table/>", "text/plain": "   a\n0  1" } }],
      }],
    });
    expect(cell.outputs).toEqual([{ kind: "text", text: "   a\n0  1" }]);
  });

  it("error output strips ANSI escapes from the traceback", () => {
    const [cell] = parseNotebook({
      cells: [{
        cell_type: "code",
        source: "1/0",
        outputs: [{
          output_type: "error",
          ename: "ZeroDivisionError",
          evalue: "division by zero",
          traceback: ["\u001b[0;31mZeroDivisionError\u001b[0m: division by zero"],
        }],
      }],
    });
    expect(cell.outputs).toEqual([{ kind: "error", text: "ZeroDivisionError: division by zero" }]);
  });

  it("drops raw cells and unsupported outputs", () => {
    const cells = parseNotebook({
      cells: [
        { cell_type: "raw", source: "raw" },
        { cell_type: "code", source: "w", outputs: [{ output_type: "display_data", data: { "application/vnd.jupyter.widget-view+json": {} } }] },
      ],
    });
    expect(cells).toHaveLength(1);
    expect(cells[0].outputs).toEqual([]);
  });

  it("returns [] for something that isn't a notebook", () => {
    expect(parseNotebook(null)).toEqual([]);
    expect(parseNotebook({})).toEqual([]);
  });
});
