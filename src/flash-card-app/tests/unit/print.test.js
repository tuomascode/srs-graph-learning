import { describe, expect, it } from "vitest";
import { buildPrintSheets } from "../../src/lib/print.js";

const card = (overrides) => ({
  nodeId: "ml/backprop/chain-rule",
  cardType: "content",
  label: "Chain Rule",
  content: "",
  images: [],
  taskImages: [],
  answerImages: [],
  notebooks: [],
  ...overrides,
});

describe("buildPrintSheets", () => {
  it("content card: prompt is the hint, answer is the body plus node images", () => {
    const [sheet] = buildPrintSheets([
      card({ content: "Body text.\n\n# hint\n\nThink derivatives.", images: ["image-001.png"] }),
    ]);
    expect(sheet.label).toBe("Chain Rule");
    expect(sheet.scopeLabel).toBe("Backprop");
    expect(sheet.prompt).toEqual({ markdown: "Think derivatives.", images: [] });
    expect(sheet.answer).toEqual({ markdown: "Body text.", images: ["image-001.png"] });
  });

  it("content card without a hint has an empty prompt body", () => {
    const [sheet] = buildPrintSheets([card({ content: "Only body." })]);
    expect(sheet.prompt.markdown).toBe("");
    expect(sheet.answer.markdown).toBe("Only body.");
  });

  it("exercise card: prompt is the task plus task images, answer is the answer plus answer images and notebooks", () => {
    const [sheet] = buildPrintSheets([
      card({
        cardType: "exercise",
        content: "# Task\n\nSolve x.\n\n# Answer\n\nx = 1.",
        taskImages: ["image-task-01.png"],
        answerImages: ["image-answer-01.png"],
        notebooks: ["solution.ipynb"],
      }),
    ]);
    expect(sheet.prompt).toEqual({ markdown: "Solve x.", images: ["image-task-01.png"] });
    expect(sheet.answer).toEqual({ markdown: "x = 1.", images: ["image-answer-01.png"], notebooks: ["solution.ipynb"] });
  });

  it("exercise card without '# Answer' has an empty answer", () => {
    const [sheet] = buildPrintSheets([card({ cardType: "exercise", content: "Just a task." })]);
    expect(sheet.prompt.markdown).toBe("Just a task.");
    expect(sheet.answer.markdown).toBe("");
  });

  it("keeps queue order and skips graph cards", () => {
    const sheets = buildPrintSheets([
      card({ nodeId: "a/x", label: "X" }),
      card({ nodeId: "a", cardType: "graph", label: "A" }),
      card({ nodeId: "a/y", cardType: "exercise", label: "Y" }),
    ]);
    expect(sheets.map((s) => s.label)).toEqual(["X", "Y"]);
  });

  it("top-level node has no scope label", () => {
    const [sheet] = buildPrintSheets([card({ nodeId: "solo" })]);
    expect(sheet.scopeLabel).toBeNull();
  });
});
