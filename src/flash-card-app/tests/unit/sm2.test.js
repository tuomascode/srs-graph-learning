import { describe, expect, it } from "vitest";
import { MAX_CUSTOM_DAYS, addDays, daysBetween, defaultCardState, earliestFutureReview, scheduleInDays, sm2Update, sm2UpdateExercise } from "../../src/lib/sm2.js";

describe("addDays", () => {
  it("adds days across month boundary", () => {
    expect(addDays("2026-01-30", 3)).toBe("2026-02-02");
  });
  it("adds 0 days returns same", () => {
    expect(addDays("2026-05-20", 0)).toBe("2026-05-20");
  });
});

describe("daysBetween", () => {
  it("counts calendar days across month and year boundaries", () => {
    expect(daysBetween("2026-01-30", "2026-02-02")).toBe(3);
    expect(daysBetween("2026-12-31", "2027-01-01")).toBe(1);
  });
  it("is 0 for the same day and negative for the past", () => {
    expect(daysBetween("2026-05-20", "2026-05-20")).toBe(0);
    expect(daysBetween("2026-05-20", "2026-05-18")).toBe(-2);
  });
  it("is unaffected by a DST change", () => {
    expect(daysBetween("2026-03-28", "2026-03-30")).toBe(2);
  });
});

describe("sm2Update", () => {
  const TODAY = "2026-05-20";

  it("bad quality resets repetitions and interval=1, nextReview=tomorrow", () => {
    const state = { easiness: 2.5, interval: 10, repetitions: 5 };
    const next = sm2Update(state, 1, TODAY);
    expect(next.repetitions).toBe(0);
    expect(next.interval).toBe(1);
    expect(next.nextReview).toBe("2026-05-21");
  });

  it("first good rep: interval=1, repetitions=1", () => {
    const state = defaultCardState();
    const next = sm2Update(state, 5, TODAY);
    expect(next.repetitions).toBe(1);
    expect(next.interval).toBe(1);
  });

  it("second good rep: interval=6, repetitions=2", () => {
    const state = { easiness: 2.5, interval: 1, repetitions: 1 };
    const next = sm2Update(state, 5, TODAY);
    expect(next.repetitions).toBe(2);
    expect(next.interval).toBe(6);
  });

  it("subsequent good rep multiplies interval by easiness", () => {
    const state = { easiness: 2.5, interval: 6, repetitions: 2 };
    const next = sm2Update(state, 5, TODAY);
    expect(next.interval).toBe(16); // round(6 * 2.6): easiness is updated before the interval
    expect(next.repetitions).toBe(3);
  });

  it("neutral and good give different intervals for a mature card", () => {
    const state = { easiness: 2.7, interval: 6, repetitions: 2 };
    expect(sm2Update(state, 3, TODAY).interval).toBe(15); // round(6 * 2.56)
    expect(sm2Update(state, 5, TODAY).interval).toBe(17); // round(6 * 2.8)
  });

  it("good quality increases easiness", () => {
    const state = defaultCardState();
    const next = sm2Update(state, 5, TODAY);
    expect(next.easiness).toBeGreaterThan(2.5);
  });

  it("bad quality decreases easiness but not below 1.3", () => {
    const state = { easiness: 1.3, interval: 1, repetitions: 0 };
    const next = sm2Update(state, 1, TODAY);
    expect(next.easiness).toBeGreaterThanOrEqual(1.3);
  });

  it("neutral quality (3) decreases easiness (stable point is quality=4 in SM-2)", () => {
    const state = defaultCardState();
    const next = sm2Update(state, 3, TODAY);
    expect(next.easiness).toBeLessThan(2.5);
    expect(next.easiness).toBeGreaterThanOrEqual(1.3);
  });
});

describe("sm2UpdateExercise", () => {
  const TODAY = "2026-05-20";

  it("nextReview is always at least tomorrow regardless of quality", () => {
    const state = { easiness: 2.5, interval: 1, repetitions: 0, nextReview: TODAY };
    for (const quality of [1, 3, 5]) {
      const next = sm2UpdateExercise(state, quality, TODAY);
      expect(next.nextReview > TODAY).toBe(true);
    }
  });

  it("bad quality: nextReview is exactly tomorrow (interval=1 clamped to min)", () => {
    const state = { easiness: 2.5, interval: 1, repetitions: 0, nextReview: TODAY };
    const next = sm2UpdateExercise(state, 1, TODAY);
    expect(next.nextReview).toBe(addDays(TODAY, 1));
  });

  it("SM-2 math is identical to sm2Update for good quality", () => {
    const state = { easiness: 2.5, interval: 6, repetitions: 2, nextReview: TODAY };
    const regular = sm2Update(state, 5, TODAY);
    const exercise = sm2UpdateExercise(state, 5, TODAY);
    expect(exercise.easiness).toBe(regular.easiness);
    expect(exercise.interval).toBe(regular.interval);
    expect(exercise.repetitions).toBe(regular.repetitions);
    expect(exercise.nextReview).toBe(regular.nextReview);
  });
});

describe("sm2Update — seenCount", () => {
  const TODAY = "2026-05-20";

  it("bad rating resets repetitions but still increments seenCount", () => {
    const state = { easiness: 2.5, interval: 10, repetitions: 5, seenCount: 2 };
    const next = sm2Update(state, 1, TODAY);
    expect(next.repetitions).toBe(0);
    expect(next.seenCount).toBe(3);
  });

  it("good rating increments seenCount", () => {
    const state = { easiness: 2.5, interval: 1, repetitions: 0, seenCount: 0 };
    const next = sm2Update(state, 5, TODAY);
    expect(next.seenCount).toBe(1);
  });

  it("neutral rating increments seenCount", () => {
    const state = { easiness: 2.5, interval: 1, repetitions: 0, seenCount: 1 };
    const next = sm2Update(state, 3, TODAY);
    expect(next.seenCount).toBe(2);
  });

  it("missing seenCount (pre-migration state) treated as 0 and becomes 1", () => {
    const state = { easiness: 2.5, interval: 1, repetitions: 0 };
    const next = sm2Update(state, 5, TODAY);
    expect(next.seenCount).toBe(1);
  });

  it("sm2UpdateExercise also increments seenCount", () => {
    const state = { easiness: 2.5, interval: 1, repetitions: 0, seenCount: 0 };
    const next = sm2UpdateExercise(state, 5, TODAY);
    expect(next.seenCount).toBe(1);
  });
});

describe("earliestFutureReview", () => {
  it("returns null when all states are due today or earlier", () => {
    const states = [{ nextReview: "2026-05-20" }, { nextReview: "2026-05-19" }];
    expect(earliestFutureReview(states, "2026-05-20")).toBeNull();
  });

  it("returns soonest future date", () => {
    const states = [
      { nextReview: "2026-05-25" },
      { nextReview: "2026-05-22" },
      { nextReview: "2026-05-30" },
    ];
    expect(earliestFutureReview(states, "2026-05-20")).toBe("2026-05-22");
  });
});

describe("scheduleInDays", () => {
  const TODAY = "2026-05-20";
  const fresh = { easiness: 2.5, interval: 1, repetitions: 0, nextReview: TODAY, seenCount: 0 };
  const mature = { easiness: 2.2, interval: 15, repetitions: 4, nextReview: TODAY, seenCount: 7 };

  it("sets nextReview exactly n days ahead and interval to n", () => {
    const s = scheduleInDays(fresh, 10, TODAY);
    expect(s.nextReview).toBe("2026-05-30");
    expect(s.interval).toBe(10);
  });

  it("leaves easiness unchanged", () => {
    expect(scheduleInDays(mature, 3, TODAY).easiness).toBe(2.2);
  });

  it("floors repetitions at 2, otherwise increments", () => {
    expect(scheduleInDays(fresh, 5, TODAY).repetitions).toBe(2);
    expect(scheduleInDays(mature, 5, TODAY).repetitions).toBe(5);
  });

  it("increments seenCount", () => {
    expect(scheduleInDays(fresh, 5, TODAY).seenCount).toBe(1);
    expect(scheduleInDays(mature, 5, TODAY).seenCount).toBe(8);
  });

  it("clamps and rounds invalid day counts", () => {
    expect(scheduleInDays(fresh, 0, TODAY).interval).toBe(1);
    expect(scheduleInDays(fresh, -4, TODAY).interval).toBe(1);
    expect(scheduleInDays(fresh, "abc", TODAY).interval).toBe(1);
    expect(scheduleInDays(fresh, 2.6, TODAY).interval).toBe(3);
    expect(scheduleInDays(fresh, 99999, TODAY).interval).toBe(MAX_CUSTOM_DAYS);
  });

  it("a later Good rating grows from the custom interval", () => {
    const custom = scheduleInDays(fresh, 10, TODAY);
    const next = sm2Update(custom, 5, custom.nextReview);
    expect(next.interval).toBe(Math.round(10 * next.easiness));
  });
});
