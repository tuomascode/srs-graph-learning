import { describe, expect, it } from "vitest";
import { ALL_IDS, OPTIONS } from "../../src/components/StudyModePicker.jsx";
import { GRAPH_STUDY_ENABLED } from "../../src/lib/config.js";

describe("StudyModePicker options — GRAPH_STUDY_ENABLED gating", () => {
  it("excludes graphs from OPTIONS while the toggle is off (default)", () => {
    expect(GRAPH_STUDY_ENABLED).toBe(false);
    expect(OPTIONS.some((o) => o.id === "graphs")).toBe(false);
  });

  it("ALL_IDS mirrors OPTIONS and excludes graphs", () => {
    expect(ALL_IDS).not.toContain("graphs");
    expect(ALL_IDS).toEqual(OPTIONS.map((o) => o.id));
  });

  it("content and exercises remain available", () => {
    expect(ALL_IDS).toEqual(expect.arrayContaining(["content", "exercises"]));
  });
});
