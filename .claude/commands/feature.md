---
description: Plan and optionally implement a new feature. Writes a feasibility + impact study and implementation plan to docs/plans/, then asks the user whether to implement.
argument-hint: <feature description>
---

You are helping plan and optionally implement a new feature for this project.

The feature the user wants to explore is:

<feature>
$ARGUMENTS
</feature>

Follow these steps in order. Do not skip steps.

---

## Step 1 — Research

Read `CLAUDE.md` (this project's rules), `docs/architecture.md` and, if the feature touches stored data, `docs/content-format.md`. Then read whatever source files are relevant to understanding how this feature would fit: the data flow, the components it touches, the API surface, and any existing tests. Use Glob and Grep as needed. Do not implement anything yet.

---

## Step 2 — Write the plan to docs/plans/

Create `docs/plans/<short-kebab-slug>.md` with this exact structure:

```
### Pending feature: <short title>

**Feasibility & impact**

<3–6 bullet points covering: what data/APIs are already available, what changes are needed, what the risk is, and what the learning/UX value is. Be concrete — name files and functions.>

**Implementation plan**

<Numbered steps. Each step names the exact file(s) to change, what to add/remove, and any test additions. Estimate lines changed. No pseudocode — describe intent.>

**Estimated effort:** <X hours / small / medium / large>
```

Write this to the file, then show the user the plan in your response (quote the block you wrote).

---

## Step 3 — Ask the user

After showing the plan, ask exactly this question using the AskUserQuestion tool:

- Question: "Implement this feature now?"
- Header: "Feature"
- Options:
  - "Yes — implement it" (description: "Proceed with the implementation plan as written")
  - "No — keep the plan for later" (description: "Leave the plan in docs/plans/ and stop here")

---

## Step 4 — Branch on answer

**If the user chose "No":** Stop. Say "Plan saved to docs/plans/<file> — run /feature again when ready to implement."

**If the user chose "Yes":** Implement the feature following the plan exactly. Then:

1. Delete the plan file from `docs/plans/`.
2. Add a one-line entry under **Unreleased** in `CHANGELOG.md` if a user would notice the change.
3. Update `docs/architecture.md` / `docs/content-format.md` / `README.md` where they no longer match.
4. Verify per `CLAUDE.md`: run `./src/ci.sh` and report the pass counts, fixing any failures before declaring done. For UI changes, also run the app (`./ds start test`) and say plainly what you checked in a browser.
