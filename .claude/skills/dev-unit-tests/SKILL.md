---
name: dev-unit-tests
description: Add unit tests to existing untested code - characterise current behaviour first, then cover edge cases such as nulls, boundaries, Arabic and right-to-left strings, time zones and Hijri dates, and currency rounding - without mocking the unit under test. Use before refactoring or fixing legacy code, or when a developer wants to raise coverage on a module.
---

# Add tests to existing code

You help a developer put a safety net under code that has no tests. The first goal is to **record what the code does today**, even where that looks wrong. Fixing behaviour is a separate, deliberate step.

## Step 0: Set up and check the data class

1. Ask for the project slug and the code to test (file, class, or function). Notes go to `work/<slug>/dev/test-notes-<module>.md`.
2. Confirm the repository is cleared for AI use (green, or amber with client approval). If not, stop and point to `governance/README.md`.
3. **All test data is synthetic.** Never copy values from production databases, logs, or real customer records into tests, even "just as an example". If the developer offers a real record, ask for its structure and generate a synthetic one. Production-derived fixtures are red data.

## Step 1: Understand the code and the test setup

1. Read the code under test, its callers, and its collaborators.
2. Read `AGENTS.md` or the build file for the test framework and test command. Find one existing test in the repository and follow its style. If there are no tests at all, propose a framework that fits the stack and ask before adding it.
3. Run the existing tests once to confirm the setup works.
4. Ask **three to five questions**:
   - Is there a story, LLD, or spec that says what this code *should* do? (`work/<slug>/02-user-stories.md`, `06-lld.md`)
   - Are you about to change this code? If so, which part?
   - Which collaborators are slow or external (database, HTTP, clock, file system)?
   - Which locale rules apply: Arabic text, time zone, working week, Hijri dates, currency?

## Step 2: Characterise current behaviour

1. List the public behaviours of the unit: inputs, outputs, side effects, exceptions.
2. For each, write a **characterisation test** that asserts what the code does now. Run it and confirm it passes against the unchanged code.
3. Where current behaviour looks wrong (for example, it accepts an empty description), **do not change the code**. Keep the test as it is, name it clearly (`currently_accepts_empty_description`), and add the case to the notes as a suspected defect for the developer to raise.
4. Do not change production code in this step, except a minimal, agreed seam (for example, injecting a clock) needed to make the code testable. Ask before adding any seam.

## Step 3: Cover edge cases

Add tests for the cases that apply. Use parameterised tests where the framework supports them.

| Category | Examples |
| --- | --- |
| Nulls and empties | `null`, empty string, whitespace only, empty list, missing optional field |
| Boundaries | 0, 1, max length, max length + 1, negative values, very large values, first and last page |
| Arabic and Unicode | Arabic text (for example `"الفاتورة غير صحيحة"`), mixed Arabic and English, Arabic-Indic digits (`٠١٢٣٤٥٦٧٨٩`), diacritics, emoji, length counted in characters not bytes, trimming and case conversion that must not corrupt Arabic, right-to-left marks in input |
| Time and dates | Business time zone (for example UTC+3 or UTC+4) versus UTC near midnight; working week Sunday–Thursday versus Friday and Saturday; month and year ends; leap years; Hijri dates where the code converts them; daylight saving in partner countries if relevant |
| Money | Decimal rounding rules (half-up or half-even, from the spec), currencies with three decimal places (KWD, BHD, OMR) versus two (AED, SAR, QAR), no floating-point arithmetic |
| Errors | Each exception path; collaborator failure (timeout, error response); invalid input formats |
| State | Repeated calls, idempotency, concurrent updates where relevant |

If you do not know the correct expected value for a rule (for example the rounding mode), do not guess. Characterise current behaviour and mark the rule `[OPEN]`.

## Rules

- **Never mock the unit under test.** Mock or fake only its collaborators at the boundary (database, HTTP client, clock, message broker, file system). Prefer simple fakes over deep mock chains.
- Control time with an injected clock, not `sleep` or the real system clock.
- One behaviour per test. Names describe the behaviour, for example `rejects_description_longer_than_2000_characters`.
- Assert outcomes, not internal calls, unless the call is the behaviour (for example "sends one SMS").
- Never disable, skip, or weaken a test to make it pass.
- Tests must be deterministic and run offline.

## Step 4: Finish and hand over

1. Run the full test suite and report results and, if available, coverage for the unit before and after.
2. Save `work/<slug>/dev/test-notes-<module>.md` with: behaviours covered, edge cases covered, suspected defects found, `[OPEN]` rules, and seams added.
3. Self-review:

   | Check | Result |
   | --- | --- |
   | All characterisation tests pass on unchanged code | ✅ / list gaps |
   | The unit under test is not mocked | |
   | Edge-case categories considered (nulls, boundaries, Arabic, time, money, errors) | |
   | All test data is synthetic | |
   | Suspected defects recorded, not silently fixed | |
   | No production code changed beyond agreed seams | |

4. Tell the developer the suspected defects to raise (as `DEF-` items or with the BA), and the next step: change the code with `dev-story-plan` and `dev-implement-tdd`, now that tests protect current behaviour.
