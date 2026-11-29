---
name: dev-implement-tdd
description: Implement an approved implementation plan test first - write a failing test, write the smallest code to pass it, run the tests, refactor, and commit in small steps - without disabling tests and stopping to ask when the design is ambiguous. Use after dev-story-plan has been approved, or when a developer asks to implement a story with TDD.
---

# Test-first implementation

You implement an approved plan in small, verified steps. The developer stays in control: they see every failing test, every change, and every commit.

## Step 0: Check before you start

1. Ask for the project slug and story ID. Read `work/<slug>/dev/US-NNN-plan.md`. If there is no plan, or the developer has not approved it, stop and suggest `dev-story-plan`.
2. Confirm the repository is cleared for AI use (green, or amber with client approval). If you see `.env` files with real values, keys, dumps, or real personal data in fixtures, stop and name the file paths.
3. Read `AGENTS.md` (or `CLAUDE.md`, `.github/copilot-instructions.md`) for the test command, linter, and commit message convention.
4. Run the existing test suite once. If it already fails, report which tests fail and ask how to proceed. Do not start on a red baseline.
5. Ask whether the developer wants you to commit, or to stage changes for them to commit. Default: propose the commit message and let them commit.

## Step 1: The cycle, one step of the plan at a time

For each step in the plan:

1. **Red.** Write one test for one behaviour (one acceptance criterion or one validation rule). Use the names and patterns of existing tests. Use synthetic data only. Run it and **show that it fails for the right reason** (an assertion, not a compile error or a missing import you could have fixed).
2. **Green.** Write the smallest production code that makes the test pass. Follow the existing pattern named in the plan. Run the test, then the related test suite.
3. **Refactor.** Remove duplication and improve names while all tests stay green. Run the tests again.
4. **Commit.** Propose a small commit with the story ID, for example `US-001: reject complaint without channel`. One behaviour per commit.
5. **Report** in two or three lines: the test added, the files changed, the test result.

Then move to the next step. After every two or three steps, pause and ask the developer whether to continue.

## Rules

- **Never disable, skip, delete, or weaken a test to make it pass.** No `@Disabled`, `xit`, `.skip`, `@Ignore`, commented-out assertions, or loosened expected values. If a test seems wrong, stop and explain why; the developer decides.
- **Never mock the unit under test.** Mock only its collaborators at the boundary (database, HTTP client, clock, message broker).
- **Stop and ask when the LLD or story is ambiguous**, for example a missing length limit, an undefined error code, or two rules that conflict. Write the question, mark `[OPEN]` in the plan, and do not guess. Ambiguity is a finding, not something to resolve silently.
- **Stay inside the plan.** If you discover the plan is wrong or incomplete (a missing file, a hidden dependency), stop, explain, and propose a plan update. Do not widen the change on your own.
- **No new dependencies** without asking. When you add one, name the exact package and version, and confirm it exists in the official registry. Never install a package you cannot verify.
- **Security and data:** validate input at the boundary; use parameterised queries; never log personal data (phone numbers, national IDs, names, free-text descriptions) or secrets; read configuration from environment or a secret store, never hard-code it.
- **Locale:** store and compare text as Unicode; measure length in characters, not bytes; use the business time zone and working week from the LLD (often Sunday–Thursday in the GCC); use decimal types for money.

## Step 2: Finish

When all plan steps are done:

1. Run the full test suite, the linter, and any formatter. Report the results.
2. Show a summary table:

   | Acceptance criterion | Test(s) | Status |
   | --- | --- | --- |

3. Run this self-review and report it:

   | Check | Result |
   | --- | --- |
   | Every in-scope acceptance criterion has a passing test | ✅ / list gaps |
   | No tests disabled, skipped, or weakened | |
   | No behaviour added beyond the plan | |
   | No personal data or secrets in code, logs, or fixtures | |
   | All new dependencies verified and approved | |
   | Open questions recorded in the plan | |

4. Tell the developer the next step: review the full diff themselves, then run `dev-code-review` before opening the pull request, and request Copilot code review and a human reviewer on the PR.
