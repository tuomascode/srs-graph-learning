import { describe, expect, it } from "vitest";
import { computeGroups } from "../../src/components/ScopePicker.jsx";

const scope = (id) => ({ id, label: id, content: "", flashMetaId: "x", graphCard: { state: {} } });

describe("computeGroups", () => {
  it("single group when all scopes share the same first segment", () => {
    const scopes = [scope("ml/neural-networks"), scope("ml/backprop")];
    const groups = computeGroups(scopes);
    expect(groups).toHaveLength(1);
    expect(groups[0].id).toBe("ml");
    expect(groups[0].label).toBe("Ml");
    expect(groups[0].scopes).toHaveLength(2);
  });

  it("multiple groups when scopes have different first segments", () => {
    const scopes = [
      scope("deep-learning/neural-networks"),
      scope("deep-learning/probability"),
      scope("algorithms/easy"),
      scope("algorithms/hard"),
    ];
    const groups = computeGroups(scopes);
    expect(groups).toHaveLength(2);
    expect(groups[0].id).toBe("deep-learning");
    expect(groups[0].scopes).toHaveLength(2);
    expect(groups[1].id).toBe("algorithms");
    expect(groups[1].scopes).toHaveLength(2);
  });

  it("single-segment scope id forms its own group", () => {
    const scopes = [scope("mathematics"), scope("statistics/prob")];
    const groups = computeGroups(scopes);
    expect(groups).toHaveLength(2);
    expect(groups[0].id).toBe("mathematics");
    expect(groups[0].scopes).toHaveLength(1);
  });

  it("flat scopes (each scope = own group) yields groups.length === scopes.length — no consolidation", () => {
    const scopes = [scope("neural-networks"), scope("probability"), scope("newtons-method")];
    const groups = computeGroups(scopes);
    // groups.length === scopes.length means multiGroup condition is false (no group phase shown)
    expect(groups.length).toBe(scopes.length);
  });

  it("preserves insertion order of groups", () => {
    const scopes = [scope("z/a"), scope("a/b"), scope("z/c")];
    const groups = computeGroups(scopes);
    expect(groups.map((g) => g.id)).toEqual(["z", "a"]);
  });

  it("humanises group labels", () => {
    const groups = computeGroups([scope("deep-learning/foo")]);
    expect(groups[0].label).toBe("Deep Learning");
  });

  it("empty scopes returns empty groups", () => {
    expect(computeGroups([])).toEqual([]);
  });
});
