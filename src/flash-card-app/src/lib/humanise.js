/** "random-variables" → "Random Variables" */
export function humaniseSlug(slug) {
  return slug
    .replace(/-/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

/** 0 → "today", 1 → "in 1 day", 6 → "in 6 days" */
export function humaniseDays(n) {
  if (n <= 0) return "today";
  return `in ${n} ${n === 1 ? "day" : "days"}`;
}
