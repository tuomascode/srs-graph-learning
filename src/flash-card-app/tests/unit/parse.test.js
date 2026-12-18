import { describe, expect, it } from "vitest";
import { parseExercise, parseHint } from "../../src/lib/parse.js";

describe("parseHint", () => {
  it("returns full content as body and null hint when no hint heading", () => {
    const content = "Some content\n\nWith paragraphs.";
    const { body, hint } = parseHint(content);
    expect(body).toBe(content.trim());
    expect(hint).toBeNull();
  });

  it("splits body and hint on '# hint'", () => {
    const content = "Main body.\n\n# hint\n\nHint text here.";
    const { body, hint } = parseHint(content);
    expect(body).toBe("Main body.");
    expect(hint).toBe("Hint text here.");
  });

  it("is case-insensitive ('# Hint', '# HINT')", () => {
    for (const heading of ["# Hint", "# HINT", "# HiNt"]) {
      const { body, hint } = parseHint(`Body.\n\n${heading}\n\nHint.`);
      expect(body).toBe("Body.");
      expect(hint).toBe("Hint.");
    }
  });

  it("handles hint heading with trailing spaces", () => {
    const { hint } = parseHint("Body.\n\n# hint   \n\nHint text.");
    expect(hint).toBe("Hint text.");
  });

  it("returns empty body when hint heading is first", () => {
    const { body, hint } = parseHint("# hint\n\nOnly hint.");
    expect(body).toBe("");
    expect(hint).toBe("Only hint.");
  });

  it("handles null and empty content gracefully", () => {
    expect(parseHint(null).hint).toBeNull();
    expect(parseHint("").hint).toBeNull();
    expect(parseHint(undefined).hint).toBeNull();
  });

  it("preserves markdown and LaTeX in both body and hint", () => {
    const content = "$$E = mc^2$$\n\n# hint\n\n$E$ is energy.";
    const { body, hint } = parseHint(content);
    expect(body).toBe("$$E = mc^2$$");
    expect(hint).toBe("$E$ is energy.");
  });
});

describe("parseExercise", () => {
  it("returns full content as task and null answer when no answer heading", () => {
    const content = "Solve for x.\n\n1. $x + 2 = 5$";
    const { task, answer } = parseExercise(content);
    expect(task).toBe(content.trim());
    expect(answer).toBeNull();
  });

  it("splits task and answer on '# Answer'", () => {
    const content = "# Task\n\nSolve for x.\n\n# Answer\n\n$x = 3$";
    const { task, answer } = parseExercise(content);
    expect(task).toBe("Solve for x.");
    expect(answer).toBe("$x = 3$");
  });

  it("strips leading '# Task' header from task body", () => {
    const content = "# Task\n\nThe task text.\n\n# Answer\n\nThe answer.";
    const { task } = parseExercise(content);
    expect(task).toBe("The task text.");
  });

  it("works without a '# Task' header", () => {
    const content = "The task text.\n\n# Answer\n\nThe answer.";
    const { task, answer } = parseExercise(content);
    expect(task).toBe("The task text.");
    expect(answer).toBe("The answer.");
  });

  it("is case-insensitive for '# ANSWER', '# answer'", () => {
    for (const heading of ["# Answer", "# ANSWER", "# AnSwEr"]) {
      const { answer } = parseExercise(`Task.\n\n${heading}\n\nThe answer.`);
      expect(answer).toBe("The answer.");
    }
  });

  it("handles null, undefined, and empty content gracefully", () => {
    expect(parseExercise(null).answer).toBeNull();
    expect(parseExercise(undefined).answer).toBeNull();
    expect(parseExercise("").answer).toBeNull();
    expect(parseExercise("").task).toBe("");
  });

  it("preserves LaTeX in both task and answer", () => {
    const content = "# Task\n\nCompute $E[X]$.\n\n# Answer\n\n$$E[X] = \\mu$$";
    const { task, answer } = parseExercise(content);
    expect(task).toBe("Compute $E[X]$.");
    expect(answer).toBe("$$E[X] = \\mu$$");
  });
});
