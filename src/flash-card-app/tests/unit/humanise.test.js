import { describe, expect, it } from "vitest";
import { humaniseDays, humaniseSlug } from "../../src/lib/humanise.js";

describe("humaniseSlug", () => {
  it("converts a multi-word slug to title case", () => {
    expect(humaniseSlug("random-variables")).toBe("Random Variables");
  });

  it("handles a single-word slug", () => {
    expect(humaniseSlug("statistics")).toBe("Statistics");
  });

  it("handles a slug with numbers", () => {
    expect(humaniseSlug("chapter-2-intro")).toBe("Chapter 2 Intro");
  });

  it("exerciseTitle pattern: strip leading number + extension then humanise", () => {
    const filename = "01-gradient-descent.md";
    const result = humaniseSlug(filename.replace(/^\d+-/, "").replace(/\.md$/, ""));
    expect(result).toBe("Gradient Descent");
  });
});

describe("humaniseDays", () => {
  it("says today for 0 days", () => {
    expect(humaniseDays(0)).toBe("today");
  });
  it("uses singular for 1 day and plural otherwise", () => {
    expect(humaniseDays(1)).toBe("in 1 day");
    expect(humaniseDays(6)).toBe("in 6 days");
  });
});
