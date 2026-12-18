export function todayString() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

export function addDays(dateStr, days) {
  const [y, mo, da] = dateStr.split("-").map(Number);
  const dt = new Date(y, mo - 1, da);
  dt.setDate(dt.getDate() + days);
  return `${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, "0")}-${String(dt.getDate()).padStart(2, "0")}`;
}

export function daysBetween(fromStr, toStr) {
  const [y1, m1, d1] = fromStr.split("-").map(Number);
  const [y2, m2, d2] = toStr.split("-").map(Number);
  return Math.round((Date.UTC(y2, m2 - 1, d2) - Date.UTC(y1, m1 - 1, d1)) / 86_400_000);
}

export function defaultCardState() {
  const today = todayString();
  return { easiness: 2.5, interval: 1, repetitions: 0, nextReview: today, seenCount: 0 };
}

/**
 * Apply SM-2 update. quality: 1 (bad) | 3 (neutral) | 5 (good).
 * Returns new card state. Pure function — no side effects.
 */
export function sm2Update(state, quality, today = todayString()) {
  const { easiness: ef0, interval: iv0, repetitions: rep0 } = state;

  const deltaEF = 0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02);
  const easiness = Math.max(1.3, ef0 + deltaEF);

  let nextInterval;
  let nextRepetitions;

  if (quality < 3) {
    nextRepetitions = 0;
    nextInterval = 1;
  } else if (rep0 === 0) {
    nextInterval = 1;
    nextRepetitions = 1;
  } else if (rep0 === 1) {
    nextInterval = 6;
    nextRepetitions = 2;
  } else {
    nextInterval = Math.max(1, Math.round(iv0 * easiness));
    nextRepetitions = rep0 + 1;
  }

  // Bad cards are requeued in the session; nextReview still becomes tomorrow
  const nextReview = addDays(today, nextInterval);

  // seenCount tracks actual ratings independently of SM-2 repetitions so that
  // a "bad" rating (which resets repetitions to 0) does not re-enable the
  // "Review — come back to this" button for an already-encountered card.
  const seenCount = (state.seenCount ?? 0) + 1;
  return { easiness, interval: nextInterval, repetitions: nextRepetitions, nextReview, seenCount };
}

/**
 * SM-2 update for exercises. Same math as sm2Update, but nextReview is
 * always at least tomorrow — exercises are never repeated on the same day.
 */
export function sm2UpdateExercise(state, quality, today = todayString()) {
  const result = sm2Update(state, quality, today);
  const tomorrow = addDays(today, 1);
  if (result.nextReview < tomorrow) result.nextReview = tomorrow;
  return result;
}

export const MAX_CUSTOM_DAYS = 3650;

/**
 * Schedule the next review exactly `days` from today, bypassing SM-2's interval
 * choice. Easiness is left alone (no quality signal), and repetitions is floored
 * at 2 so the next regular rating grows from this interval instead of resetting
 * to SM-2's 1/6-day warm-up steps.
 */
export function scheduleInDays(state, days, today = todayString()) {
  const interval = Math.min(MAX_CUSTOM_DAYS, Math.max(1, Math.round(Number(days) || 1)));
  return {
    ...state,
    interval,
    repetitions: Math.max(2, (state.repetitions ?? 0) + 1),
    nextReview: addDays(today, interval),
    seenCount: (state.seenCount ?? 0) + 1,
  };
}

/** Earliest future review date across a list of card states. Returns null if none. */
export function earliestFutureReview(cardStates, today = todayString()) {
  let best = null;
  for (const s of cardStates) {
    if (!s?.nextReview || s.nextReview <= today) continue;
    if (best === null || s.nextReview < best) best = s.nextReview;
  }
  return best;
}
