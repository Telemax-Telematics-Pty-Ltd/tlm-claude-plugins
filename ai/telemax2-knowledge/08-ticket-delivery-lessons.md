# Ticket delivery: answers traced to code, decisions sourced, entry points reachable

> **Applies to**: every Telemax2 ticket an AI or a developer implements, from the Q&A round to "ready for
> review" — coding runs, self-review, `/tlm-code-review`, stakeholder comments. Learned on TLM-6286 (UI revamp
> vehicle list + vehicle drawer, V3 behind a flag), where every item below shipped wrong once and was caught
> only in a later review round.

**Rule (MUST):** before a ticket is pushed for review or reported done, walk the checklist at the end. Each rule
is one line, its reason, and what went wrong on TLM-6286. The `ticket-checklist.mjs` hook prints the short form
before `git push` / the first `git commit` and at the end of a turn that left uncommitted source changes.

**Why (the failure it prevents):** each defect here compiled, passed the tests the run wrote, and looked done.
They were all gaps between *what was decided* and *what was built*, so no test caught them: the tests were
written from the build, not from the decisions.

Related: [`../shared-fe/20-ticket-communication.md`](../shared-fe/20-ticket-communication.md) (cite the source,
ask the PO to confirm), [`07`](07-change-review-checklist.md) (server/Blazor/tests/PR items),
[`06`](06-e2e-before-after-evidence.md) (e2e evidence).

---

## 1. Every answered Q&A item maps to code and a test

- **Rule:** list every answered Q&A item with the code that implements it and the test that proves it. A task
  marked N/A or out of scope quotes the exact decision text it relies on, and a cited Q&A id must actually say
  that.
- **Why:** an answer that is not traced is an answer that is not built; a citation nobody re-reads turns a
  narrow decision into a wide excuse.
- **TLM-6286:** the developer answered "V3 on = V3 list + V3 record", "Registration `2CX2BV, QLD`", "Tracker
  counts are fleet-wide" and "sort: empty values last". The run shipped no redirect from the legacy list (task
  7.7b marked "N/A — #202", but #202 only said the legacy grid's search/sort stays unchanged), `2CX2BV · QLD`,
  tracker counts that skipped vehicles with no tracker model (sum ≠ fleet), and never-reported vehicles
  (`ConnectionTime = DateTime.MinValue`, `Type = ""`) sorting **first**.

## 2. A question states its full impact

- **Rule:** a question to the PO/developer says everything the choice changes for a user, not only the case
  that prompted it. Check the code path the answer feeds before asking.
- **Why:** an answer given on half the picture is a decision nobody actually made.
- **TLM-6286:** #203 asked only whether "Asleep sorts with Offline". The sort key used the 5-minute tracker
  threshold, so a connected car showing **Online** also sorted with Offline — the answer never covered that.

## 3. Every decision has a recorded owner

- **Rule:** classify each decision as **PO/BA**, **developer**, **AI assumption** or **open**. "The PO decided"
  only with the PO/BA's written source (author, date, link). An AI assumption that changes what a customer
  sees is an open question for the PO, never silently shipped.
- **Why:** an assumption reported as a decision is never questioned again, and the customer finds it.
- **TLM-6286:** shipped as if decided — an estimated warranty shown as a real date, the last-reported speed
  ("Moving, 75 mph") on a vehicle offline 84 days, coordinates as the location fallback, and an Idling
  colour/icon with no Figma.

## 4. Stakeholder comments match the build

- **Rule:** what the ticket thread says was done must still be true at review. When a later decision reverses
  something already announced, post a correction in the same thread.
- **Why:** QA and the PO test against the comment, not the diff.
- **TLM-6286:** "Type sort fixed on the legacy page" and "registration `2CX2BV, QLD`" were announced and later
  reversed without a correction.

## 5. Figma placeholders are re-fetched before review

- **Rule:** a stand-in for a design asset is recorded as a placeholder (file, node id, what is missing) and
  re-fetched (Framelink MCP, else Figma REST with `~/.figma_token`) before the ticket goes to review. Never
  "revisit later".
- **Why:** a placeholder with no owner ships; the reviewer reads it as the design.
- **TLM-6286:** a plain colour dot stood in for the Movement icon vector while the Figma MCP was down, and was
  left in.

## 6. Every entry point reaches a flagged page

- **Rule:** when a new page sits behind a feature flag, check with the flag **on** that every entry point lands
  on it — menu link, Back from the detail page, legacy-page redirects, deep links from emails/alerts. A page
  reachable only by typing its URL is not shipped.
- **Why:** the flag is the release; an unreachable page is a release that did nothing.
- **TLM-6286:** the V3 list had no redirect from the legacy list, so with V3 on users still landed on V2.

## 7. Layout: pinned overlays and fixed tables

- **Rule:** a pinned footer/overlay over scrolling content has its own background. `table-layout: fixed` with
  an `auto` column needs the table's `min-width` to grow with every optional column. An e2e case about layout
  asserts geometry (widths, no overlap, `boundingBox()`), not only DOM order, and is proven red with the fix
  reverted.
- **Why:** a DOM-order assertion passes while the column is 0 px wide and drawn over its neighbour.
- **TLM-6286:** the Plan column collapsed to 0 px and drew over Registration; the header-order test said pass.

## 8. Culture: format with an explicit culture, test with a comma-decimal one

- **Rule:** user-visible numbers and coordinates are formatted with an explicit `CultureInfo`; the test sets a
  comma-decimal culture (`vi-VN`, `de-DE`) so the bug can show.
- **Why:** the default test culture (`en-US`/invariant) formats `-27.47` the same either way and hides it.
- **TLM-6286:** coordinates rendered with the machine culture.

## 9. A new version of a screen gets its own service

- **Rule:** prefer a separate service/endpoint for a new version of a screen (V3, Revamp). If it must reuse the
  legacy one, the design lists every `isV3`-style branch and the legacy behaviour each one must keep.
- **Why:** version flags threaded through a shared method change the legacy screen by accident and make every
  later fix a two-screen regression.
- **TLM-6286:** the V3 list reused `VehicleService.GetListAsync` with `isV3` branches throughout.

## 10. E2E runs

The e2e lessons from TLM-6286 (one session per run, seeded online states expire, screenshot before asserting,
"before" shows what users reach today) live in [`06`](06-e2e-before-after-evidence.md), "Capturing it so the
image is true".

## 11. `/tlm-code-review` opens with a ticket re-scan, not just the diff

- **Rule:** before building the review bundle, a fresh Haiku agent re-fetches the ClickUp ticket (description,
  subtasks) and its full Q&A comment thread directly from the API — not from `tasks.md`/`design.md`, which
  record what the author *believes* was covered — and reports (a) any ticket line or subtask our own planning
  docs never mention, and (b) any question asked in the thread that no later comment actually answers. Clean →
  proceed to step 1 normally. Not clean → the orchestrator stops and gives the developer the finding, with the
  choice to fix it, proceed anyway (recorded), or treat it as a separate follow-up ticket. Never silently
  continue on a stale or incomplete read of the ticket.
- **Why:** `tasks.md` is written by the same session that did the implementing, so it only reports gaps the
  author already noticed; a ticket subtask or an unanswered Q&A question that never crossed that session's mind
  stays invisible to every later re-read of its own docs. Re-fetching the ticket itself, fresh, is the only way
  to catch what the planning docs themselves don't know they're missing.
- **TLM-6307:** the ticket's own subtask list named "phone bar and phone menu **with the account sheet**" as
  its own line; `tasks.md`'s task 4.7 had already recorded a plausible-sounding scope decision ("`UserSettingsTool`
  stays visible in the tools row... a second, duplicate account surface was judged not worth the added
  complexity") that read as deliberate and reasoned, and would have passed a review that only read the docs.
  Only a second re-read of the ticket text itself — prompted by the developer asking for it explicitly — caught
  that the subtask was never built. A full implementation round followed once this was caught (`DefaultLayout`'s
  pinned account row + `UserSettingsTool`'s `AsSheet` bottom sheet).

---

## Checklist (the hook prints this short form)

- [ ] Each answered Q&A item → the code implementing it **and** a test.
- [ ] Each N/A / out-of-scope task quotes the decision text; cited Q&A ids say that.
- [ ] Questions asked stated the full user impact.
- [ ] Each decision labelled PO/BA · developer · AI assumption · open; AI assumptions a customer sees are open
      questions for the PO.
- [ ] Ticket comments still true; reversals corrected in the thread.
- [ ] Figma placeholders re-fetched (Framelink / REST), none left for "later".
- [ ] Flag on: menu, Back, redirects and deep links all reach the new page.
- [ ] Layout and culture tests assert geometry / a comma-decimal culture and fail with the fix reverted.
- [ ] A new screen version: own service, or every `isV3` branch listed in the design.
- [ ] E2E runs sequential, one saved session each; seeds refreshed right before the run.
- [ ] `/tlm-code-review` opened with a fresh ticket + Q&A-thread re-scan (not read from `tasks.md`), clean or
      the gap surfaced to the developer.

## Exceptions

- An item the PO/BA decided against stays unticked with a link to that written decision.
- A ticket with no Q&A round, no flag or no UI skips those items; say so in one line.
