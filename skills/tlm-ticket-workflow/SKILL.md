---
name: tlm-ticket-workflow
description: Work a ticket end-to-end from any tracker (ClickUp, Jira, Linear, Azure DevOps, GitHub Issues) — fetch it, optionally run the QA analysis and settle its open questions on the ticket, move it to in-progress, cut a branch, write a plan file, implement, then sync a non-technical summary back and move it to review. Optionally attaches QA evidence (screenshots, self-test videos). TRIGGER when the user gives a ticket id like TLM-1234 / ABC-567, pastes a ticket URL, or says "work on task", "pick up ticket", "start task", "làm task", "nhận task", "xử lý ticket".
---

Take a ticket from "assigned" to "in review" in one guided pass:

**Pre-flight → Fetch → QA Q&A (optional) → In progress → Branch → Plan (approve) → Implement → Sync back**

Tracker-agnostic: the ticket system, id pattern, statuses and branch conventions all come from this
project's config, so the same flow works on ClickUp, Jira, Linear, Azure DevOps or GitHub Issues.

**Input**: a ticket id (`TLM-1234`), a ticket URL, or nothing (then ask). May also include **media** —
local paths (`~/Downloads/selftest.mp4`, `./shots/*.png`) or `http(s)` URLs to an image/video. Accepted:
`.png .jpg .jpeg .gif .webp .mp4 .mov .webm .m4v`. Media is optional — if none is given, skip that part
silently. Never block asking for it.

---

## PHASE 0 — PRE-FLIGHT

Read `tlm.tickets` from `.claude/settings.local.json` (fall back to `.claude/tlm.local.json`). Key
meanings: `${CLAUDE_PLUGIN_ROOT}/setup/tlm-config.reference.json`.

Needed: `system`, `idPattern`, `statuses.inProgress`, `statuses.inReview`, `urlTemplate`,
`planDir` (default `_docs`), `branchPrefixes`, and `tlm.project.baseBranch`.

Confirm the tracker's MCP is actually reachable (**ToolSearch**, e.g. `mcp__*ClickUp*__clickup_get_task`;
GitHub Issues uses `gh` instead).

**Tickets is an all-or-nothing capability (see `companions` in the reference).** Handle a not-set-up
tracker like this:

- **Missing single config values** (id pattern, a status name) while the tracker itself is reachable →
  ask *inline, right here* in one focused question, persist them, continue. A missing value alone does
  not stop the skill.
- **Tracker MCP/CLI unreachable, or a real ticket won't fetch** → the capability isn't usable. **Stop**
  and give the user two choices: finish setup via `/tlm-project-setup`, or set `tlm.tickets.enabled=false`
  to work without a tracker. Do **not** fall back to a degraded local-only (branch + plan only) mode —
  a ticket workflow with no ticket sync isn't this skill's job.

Verify with one real fetch (name **and** status) before continuing.

---

## PHASE 1 — PARSE & FETCH

Accept a bare id matching `idPattern`, or a full URL (extract the id from the path). Fetch the ticket
with description, subtasks, checklists, dependencies, and the **expanded status list**.

Show a short summary: name, id, current status, assignee, priority, due date, description (truncate if
long). If it has subtasks, fetch each — they're part of the scope.

---

## PHASE 1.5 — QA ANALYZE (questions answered before any code)

Read `tlm.qa.analyzeOnIntake` (default `ask`). Runs when a ticket is being **picked up** here — not
whenever a ticket id is merely mentioned (the analysis costs three agents).

- `never` → skip to PHASE 2.
- `ask` → one question: "Run the QA analysis for <TICKET> first? It builds a test checklist and the open
  questions, posts them on the ticket, and applies your answers before branching." No → PHASE 2.
- `always` → run it.

Run it as `tlm-qa-workflow` STEP 4 (install check first — STEP 1/2 of that skill). The ticket stays in
this phase until STEP 4 stops: the answers it collects are the requirements the plan in PHASE 4 builds
on, so read the updated `.qa/<TICKET>/checklist_<TICKET>.md` there.
Carry every answered item into the plan as a row: answer → the code that implements it → the test that
proves it. A task later marked N/A quotes the answer it relies on, word for word.

---

## PHASE 2 — MOVE TO IN PROGRESS

If the status isn't already `statuses.inProgress`, set it and confirm. If it already is, note it and
carry on. Ask before changing status — a status change is visible to the whole team.

---

## PHASE 3 — CUT THE BRANCH

Pick the prefix from `branchPrefixes` by ticket kind: title/type contains *bug/fix/hotfix* → `fix`,
*refactor* → `refactor`, otherwise `feat` (defaults in the reference file).

Slug: lowercase kebab-case from the ticket name, ≤5 words, strip tag prefixes like `[Mobile]`.

```bash
git checkout <baseBranch> && git pull origin <baseBranch>
git checkout -b <prefix>/<TICKET>-<slug>
```

Confirm the branch name. If the working tree is dirty, stop and let the user decide — never stash or
discard their work.

---

## PHASE 4 — PLAN, THEN GET APPROVAL

Research the codebase for the files and modules involved before writing the plan — the plan is only
useful if it names real files.

Write `<planDir>/<TICKET>.md`:

```markdown
# <TICKET>: <Task Name>

**Status:** In Progress
**Branch:** <branch-name>
**Date:** <YYYY-MM-DD>

## Task Summary
<what the task requires>

## Root Cause Analysis
<bug: the actual cause — not the symptom>
<feature: the current gap and why it matters>

## Implementation Plan
1. <step — what, and in which file>
2. …

## Files to Modify
- `path/to/file.ts` — <reason>

## Notes
<risks, edge cases, dependencies>
```

Concise and actionable. **English** (or `tlm.tickets.commentLanguage`) regardless of chat language.
No emojis, no filler. Subtasks become items within this one plan file.

**Backend gate — when the change adds or alters DB queries or migrations (MUST):**
- **No N+1, ever.** Related data for a collection loads in one round-trip (`Include`/projection or one
  `IN` query) — never a query inside a loop. → `ai/shared-be/01-avoid-n-plus-1-queries.md`
- **Complex query → brainstorm first.** 3+ table joins, aggregates, sub-queries, recursive walks, large /
  time-series tables, hot-path queries: put 2–3 candidate shapes in the plan (round-trips, indexes, rows
  scanned, generated SQL) with a recommendation, and **get the user to confirm the shape before coding**.
  → `ai/shared-be/04-complex-queries-brainstorm-first.md`
- **Touches Telemax2 DataService (or the tables it reads/writes)** → add a `## DB impact` section to the
  plan reviewing every migration (lock, table size / hypertable, `CREATE INDEX CONCURRENTLY`, rewrites,
  backfill, backward-compat with the running build, `Down()`) and every query (per batch not per vehicle,
  index used, time-bounded, COPY BINARY compatibility). → `ai/telemax2-knowledge/04-dataservice-db-impact-review.md`

**Present the plan and wait for approval before implementing.**

---

## PHASE 5 — IMPLEMENT

Follow the plan step by step. Apply the `tlm-fe-coding` skill — it detects the stack from
`tlm.project.type` and applies the matching conventions. Update the plan file if the approach changes
mid-way; a stale plan is worse than no plan. If a confirmed query shape or migration has to change while
implementing, stop and re-confirm it — don't swap it silently.

Before PHASE 6, walk the ticket delivery checklist (Telemax2: `ai/telemax2-knowledge/08-ticket-delivery-lessons.md`;
the `ticket-checklist.mjs` hook prints it at push): Q&A items traced to code + test, flag entry points
reachable, Figma placeholders re-fetched, AI assumptions listed as open questions, earlier comments still true.

---

## PHASE 6 — SYNC BACK

Ask for confirmation before posting anything. Then:

**1. Comment the summary.** Post as two comments so it stays readable:
   - Task Summary + Root Cause Analysis
   - Implementation Plan + Files Modified + Notes

**Write comments for a non-technical reader.** What changed and why, from a user/QA perspective — not
file names, not function names, not code. Markdown, no emojis, `commentLanguage`.

**2. Attach media, if any was provided.** Comments are text-only — attach files to the *ticket*, then
reference them in a comment.
   - **Local file** (videos are always this path, regardless of size): request an attachment upload
     slot, then upload via a native HTTP client using the returned URL / method / field name
     (e.g. `curl -F "<field>=@<path>"`).
   - **`http(s)` URL**: attach by URL.
   - **Small image** (< ~200KB): inline base64 + filename is acceptable.

   Verify each upload succeeded. If one fails, report which file and continue with the rest — don't
   abort the sync over one attachment. Then post a final line: `Self-test evidence attached: a.mp4, b.png`.

   **Telemax2, fix verified end to end:** the evidence is one before/after composite per ticket, not loose
   screenshots → `ai/telemax2-knowledge/06-e2e-before-after-evidence.md`.

   **Telemax2, before push or review:** tick the matching sections of
   `ai/telemax2-knowledge/07-change-review-checklist.md` (server, jobs/email, Blazor, tests, docs, PR).

**3. Move to `statuses.inReview`** — after confirming with the user.

**4. Roll up to the parent.** If the ticket has a parent, run `/tlm-feature-brief` on it (Rollup mode) so the
parent shows this slice's new state.

---

## RULES

- **Confirm before every outward action** — status changes and comments are visible to the team.
- Plan files and ticket comments in `commentLanguage` (default English), whatever language the chat is in.
- Comments are non-technical. Plans are technical. Don't mix them up.
- **Cite the source of truth; write test cases out.** A requirement or expected result names its source —
  Figma node link + frame/layer, artifact link + section, or the quoted AC / PO comment. A test case is
  never only `TC-007` / `#12`: give ID + title + expected result + source. → `ai/shared-fe/20-ticket-communication.md`
- **PO Q&A: decided → the decision only; undecided → the 2–3 most feasible options.** Decided item: plain
  question + "Dev decision: …" (+ example), no "A or B" / "(recommended)". Undecided item: under *Open —
  need your choice*, each option with what the user sees. Codes explained (`M` = Mileage…); ask for
  "OK all" / "OK except M2…" + a pick per open item. → `ai/shared-fe/20-ticket-communication.md` §3
- No emojis in plans or comments.
- Never invent a ticket id. If the given id doesn't resolve, say so and ask.
- Media is optional. Attach to the ticket, reference from a comment — never try to embed a file in
  comment text.
- Working on several tickets? Run them as parallel agents only if genuinely independent — shared files
  mean sequential.
