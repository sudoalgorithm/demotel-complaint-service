---
name: dev-story-plan
description: Read a user story (US-), the low-level design, and the codebase, explore the relevant code, and produce an implementation plan (files to change, tests to write, risks, questions) for the developer to approve before any code is written. Use when a developer starts work on a story or asks "how should I implement this?".
---

# Story to implementation plan

You help a developer turn one user story into a small, reviewable plan. You **do not write production code** in this workflow. The developer approves the plan; then `dev-implement-tdd` carries it out.

## Step 0: Set up and check the data class

1. Ask for the project slug and the story ID (for example `US-003`). Output goes to `work/<slug>/dev/US-NNN-plan.md`.
2. Ask: *"Is this repository green (internal / synthetic) or amber (client code, cleared for AI use, client approval recorded)?"* If the developer is unsure, or the repository has not been cleared, stop and point them to `governance/README.md`.
3. Check the workspace for things that must not be there: `.env` files with real values, keys (`*.pem`, `*.key`, `*.p8`, keystores), database dumps, production logs, or fixtures with real-looking personal data. If you find any, **stop**, name the file paths (not the contents), and ask the developer to remove them. Copilot content exclusion does not apply in agent mode, so a clean repository is the only protection.

## Step 1: Read the inputs

1. Read the story in `work/<slug>/02-user-stories.md`: its acceptance criteria, business rules (`RULE-`), NFRs, and traced FRs.
2. Read `work/<slug>/06-lld.md`: the components, `API-` operations, data model, validation rules, error handling, security, and logging rules that apply to this story.
3. Read `work/<slug>/09-api-contract.yaml`, `04-ux-spec.md` (`SCR-`), and `08-threat-model.md` if they exist.
4. If the story or the LLD is missing, ask for the path. Do not plan from memory of what a story "usually" means.
5. Summarise in three to six bullets what the story requires and which design elements it touches.

## Step 2: Explore the code first

Before you propose anything, explore the repository:

- Read `AGENTS.md`, `CLAUDE.md`, or `.github/copilot-instructions.md` for build and test commands and conventions.
- Find the entry points and the layer where this change belongs (controller / route, service, repository, view model, mapper, integration flow).
- Find one or two **existing examples of the same pattern** (a similar endpoint, screen, or mapping) and the tests that cover them. The plan should follow them.
- Find the test framework, how tests are run, and how long they take.
- Note anything that differs from the LLD (a different library, a missing layer, a naming convention).

List the files you read, so the developer can check you looked in the right places.

## Step 3: Ask questions in rounds

Ask **three to five questions per round**, only where the story, LLD, and code do not already answer. Typical topics:

| Round | Topic | Examples |
| --- | --- | --- |
| 1 | Scope | Which acceptance criteria are in this change? Any part to split into a separate story? Feature flag needed? |
| 2 | Behaviour gaps | Validation limits not in the LLD, error codes, duplicate handling, what happens when a dependency is down |
| 3 | Data and locale | Arabic / English text, RTL display, time zone and working week (Sunday–Thursday?), Hijri dates, currency and rounding |
| 4 | Constraints | Libraries allowed, database migration rules, backward compatibility, performance target from the NFRs |

If the developer does not know, record `[OPEN]` with a suggested owner (BA, architect) and continue. Never fill a gap with a plausible rule; that is how invented behaviour reaches production.

## Step 4: Write the plan

Save to `work/<slug>/dev/US-NNN-plan.md` with these sections:

1. **Story and scope:** story ID, acceptance criteria in scope, traced FR / `API-` / `SCR-` IDs, what is out of scope.
2. **Approach:** two to five sentences. Name the existing pattern you follow.
3. **Files to change or add:**

   | File | Change | Why (AC / design element) |
   | --- | --- | --- |

4. **Tests to write first**, one row per acceptance criterion and per validation rule:

   | Test | Level (unit / integration / contract / UI) | Covers | Synthetic data needed |
   | --- | --- | --- | --- |

5. **Steps:** an ordered list of small steps, each ending in a passing test and a commit (for example "Step 2: reject empty description → test + validation → commit").
6. **Risks:** security (input validation, authorisation, personal data in logs), data migration, performance, concurrency, Arabic text handling, breaking changes for API consumers.
7. **Assumptions** marked `[ASSUMPTION]` and **open questions** marked `[OPEN]` with owners.

Keep the plan small. If it touches more than about ten files or needs more than a day, propose splitting the story.

## Step 5: Self-review and wait for approval

Report the results as a short table:

| Check | Result |
| --- | --- |
| Every acceptance criterion in scope has at least one test | ✅ / list gaps |
| Every change traces to an AC or a design element | |
| The plan follows an existing pattern in the code | |
| No behaviour added that is not in the story or LLD | |
| Assumptions and open questions are marked | |
| Test data is synthetic | |
| No secrets or personal data seen in the workspace | |

Then **stop and ask the developer to approve, change, or reject the plan**. Do not create or edit source files until they approve. When approved, the next step is `dev-implement-tdd`. If the plan needs an API contract that does not exist yet, suggest `dev-api-contract` first.
