# Flash-Card App — Manual Test Checklist

Run with: `cd src/flash-card-app && npm run dev:test` (or `./ds start test` from the repo root)  
This starts the dev server against `test-graph/` (2 scopes: Neural Networks, Probability).

Check off each item before declaring a release ready. Items marked **[auto]** are also covered by `npm test`.

---

## 1. App load and initial state

- [ ] App loads without console errors at http://localhost:5173
- [ ] If `FLASHCARD_MAP_DIR` points to a dir with no `learningComplete` graph, the empty-state message is shown with map path and scan stats
- [ ] Removing `"learningComplete": true` from one graph.json removes that scope from the picker

---

## 2. Scope picker

- [ ] Both scopes appear: **Neural Networks** and **Probability**
- [ ] Clicking a scope advances to the mode picker
- [ ] Stats → button in the bottom-right is visible
- [ ] **Single-scope shortcut**: if only one scope exists (delete one `graph.json`'s `learningComplete`), the app skips the scope picker and goes directly to mode picker

---

## 3. Mode picker

- [ ] Three mode chips: **Content**, **Exercises**, **Graphs**
- [ ] At least one chip must be selected (verify you cannot start with none selected)
- [ ] All three can be selected simultaneously — starts session with all card types
- [ ] "← Back" returns to scope picker when multiple scopes exist
- [ ] Scope label shown in the header

---

## 4. Content card

- [ ] Blue background (`bg-blue-950`) with blue accents
- [ ] Shows node label and badge with scope name
- [ ] If `index.md` has a `# hint` section: blue hint block visible before flip
- [ ] Flip reveals full body content
- [ ] Markdown renders correctly: bullets, bold, numbered lists
- [ ] LaTeX renders (KaTeX): inline `$...$` and display `$$...$$` both render
- [ ] Nodes marked `category` in the graph do **not** produce content cards (check `buildQueue` skips them — verify with a category node in the graph)

---

## 5. Exercise card

- [ ] Amber background with amber accents
- [ ] Task section shown before flip; answer section hidden
- [ ] Flip reveals the `# Answer` section
- [ ] Only **Good** rating persists — bad-rated exercise does not requeue in the same session (exercise is removed immediately)
- [ ] After rating, exercise does not reappear the same day (verify by returning to scope picker and re-entering the same scope+mode: exercise queue should be empty)
- [ ] Exercise cards use the wider column; display math wider than the card (e.g. a natural-deduction tree, also when written on one line as `$$…$$`) stays inside the card border and scrolls horizontally

---

## 6. Bad-card requeue (content)

- [ ] Rate a content card **Bad**
- [ ] The card reappears ~4 positions later in the session (still visible in `remaining` count)
- [ ] Remaining count stays the same after a bad rating (card stays in queue)

---

## 7. Session progression and done screen

- [ ] `remaining` counter decrements on Good/Neutral ratings
- [ ] When all cards are rated, the Done screen appears
- [ ] Done screen shows **next review date** (earliest future `nextReview` across all cards)
- [ ] "Change mode" link goes back to mode picker
- [ ] "← Graphs" link goes back to scope picker

---

## 8. Stats page

### Summary tab
- [ ] Each scope shows a card with: node count, total cards, reviewed count, reps done, due-today count
- [ ] Progress bar reflects `reviewed / total` percentage
- [ ] After a study session, reviewed count and reps increase on refresh

### Schedule tab
- [ ] 7-day table with scope columns
- [ ] Today row shows all currently-due cards (including past-due catch-up)
- [ ] Tomorrow row shows cards that will be due after today's session
- [ ] Numbers update correctly after studying (compare before/after)
- [ ] "–" shown for days with no cards due

---

## 9. Settings bar

- [ ] Daily limit shown (default 20)
- [ ] `+` / `−` buttons change the limit
- [ ] Reducing limit to 3 immediately truncates the queue to 3 cards
- [ ] Limit persists between page reloads (stored in `flash-settings.json`)

---

## 10. Navigation invariants

- [ ] Pressing "← Graphs" mid-session returns to scope picker without errors
- [ ] Re-entering a scope after completing it shows the done screen immediately (no cards due)
- [ ] Stats → / ← Back navigation does not reset app state (selected scope / session in progress)

---

## 11. Review a past day (back-dated session)

- [ ] Home page shows "📅 Review as of [date]" (bottom right, above the print button), defaulting to today; future dates can't be picked
- [ ] Picking yesterday shows the amber "Reviewing as of …" banner on every phase, including the print view (hidden when printing)
- [ ] Due counts and the print view match what was due/printed on that day ("N cards due on YYYY-MM-DD")
- [ ] Rating a card in a back-dated session writes `nextReview` relative to that day (e.g. Good on a 1-day card → day + 6) and, for a first-rated card, `introducedOn` = that day
- [ ] "Back to today" (or picking today) clears the banner and the queue rebuilds for today

## 12. Regression checks after code changes

Run `npm test` — all tests must pass:

```
npm test
```

Then manually verify:
- [ ] Test count matches expected (check console: should be 52+ JS tests at time of last release)
- [ ] No regressions in card rendering after any style changes
- [ ] `npm run dev:test` still starts cleanly (no Vite plugin errors)
