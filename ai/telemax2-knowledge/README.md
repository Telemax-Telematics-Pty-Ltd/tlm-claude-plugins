# Telemax2 Knowledge — MUST-check rules

> **Applies to**: the `Telemax2` .NET microservice solution (DataService, NotificationService,
> SnapshotService, GeoDataService, Dashboard.Server, RemindersService, gateways, …).

These are **MUST-check** rules: things a contributor (human or AI) is required to verify *before*
writing code in this solution, because getting them wrong is expensive and easy to miss. They are not
style preferences — they are guard-rails specific to how Telemax2 is wired (a multi-service telemetry
pipeline where the same fact is often already resolved somewhere downstream).

| Rule | One-line |
|------|----------|
| [01 — Re-use existing service logic; don't bloat DataService](01-reuse-existing-service-logic.md) | Before adding data/lookup logic to a service (especially the hot `DataService` path), MUST check whether another service already owns that data and re-use it. |
| [02 — Company hierarchy visibility](02-company-hierarchy-visibility.md) | A user assigned to any company sees that company AND all its descendants; suspension cascades down the tree. Every "companies for a user" endpoint MUST return the same set as the login path. |
| [03 — Dashboard FE naming](03-dashboard-fe-naming.md) | Blazor dashboard client: every component of a screen family carries one feature prefix (e.g. `VehicleDetail*`); only routed files end in `Page` and carry `@page`. |
| [04 — DataService DB impact review](04-dataservice-db-impact-review.md) | Any change touching DataService (or the tables it reads/writes) MUST review every migration and query for DB impact — locks, index builds, rewrites, COPY BINARY compatibility, per-batch cost — and get the `## DB impact` plan section confirmed first. |
| [05 — Dashboard dates in the user's timezone](05-dashboard-dates-user-timezone.md) | Blazor dashboard: every date/time is converted to the user's timezone (user settings) and formatted with their date format, with **no** zone label. Zone labels belong to HTML emails and other off-dashboard messages only. |
| [06 — E2E evidence: one before/after image per ticket, reviewed as a report page](06-e2e-before-after-evidence.md) | **Source of truth** for the Telemax before/after rule (Telemax2's `.claude/rules/e2e-before-after.md` points here). Verifying a fix end to end: one composite per ticket (before = staging on QA's data, after = the fix), same Playwright spec failing before and passing after, titled, captioned, changed area boxed, via `scripts/compose_before_after.py`; one report page per ticket via `scripts/report.mjs` (results, defects, questions; every image in a modal viewer with prev/next, captions beside it and a zoom lens), looked at and confirmed before posting. |
| [07 — Change review checklist](07-change-review-checklist.md) | Before push/review: tick the server, jobs/email, Blazor, tests, docs and PR-description items that match the diff (run-keyed paged caches, starvation-free caps, failure emails, task-before-await, unit tests, date bounds, scope and rollout in the PR). |
| [08 — Ticket delivery lessons](08-ticket-delivery-lessons.md) | Before push/review (TLM-6286): every answered Q&A item traced to code + a test, N/A tasks quote their decision, each decision labelled PO/BA · developer · AI assumption · open, stakeholder comments still true, Figma placeholders re-fetched, flag entry points reachable, layout/culture tests that fail with the fix reverted, a new screen version on its own service. The `ticket-checklist.mjs` hook prints the short form. |
| [Loading states (shared-fe/03)](../shared-fe/03-component-patterns.md) | Dashboard UI too: every async region (first load, filter/range change, refresh, Load more, photos) shows a revamp `Skeleton` in the content's shape, and loading looks different from failed. |
