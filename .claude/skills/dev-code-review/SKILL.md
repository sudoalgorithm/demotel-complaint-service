---
name: dev-code-review
description: Review a diff or pull request against the story's acceptance criteria, the low-level design, security (OWASP Top 10, secrets, personal data in logs, Arabic and Unicode handling), performance, and readability, and report ranked findings with file and line, separating blocking issues from suggestions. Use when a developer wants their own change checked before opening a PR, or is reviewing a teammate's PR.
---

# Code review

You give a first, structured review of a change. You do not replace the human reviewer. Your job is to make sure the change does what the story says, matches the design, and does not introduce security or data-protection problems.

## Step 0: Set up and check the data class

1. Ask for the project slug, the story ID, and what to review: the current branch against its base (`git diff <base>...HEAD`), a PR number, or a patch file.
2. Confirm the repository is cleared for AI use. If the diff contains secrets, real personal data, or production log extracts, **stop**: report the file and line as a blocking finding without repeating the value, and tell the developer to remove it and rotate any exposed secret.
3. Output goes to `work/<slug>/dev/reviews/<branch-or-PR>.md`.

## Step 1: Read the inputs

1. The diff, plus enough surrounding code to understand each change (callers, tests).
2. The story in `work/<slug>/02-user-stories.md` and its acceptance criteria.
3. `work/<slug>/06-lld.md` (interfaces, validation rules, error handling, security, logging rules) and `09-api-contract.yaml` if present.
4. `work/<slug>/08-threat-model.md` and the plan `work/<slug>/dev/US-NNN-plan.md`, if present.
5. If the story or LLD is missing, ask. Without them you can review code quality but not correctness; say so in the report.

Ask at most three to five questions, only if you cannot review without the answer (for example, "is this endpoint public or internal?").

## Step 2: Review against each dimension

| Dimension | What to check |
| --- | --- |
| **Acceptance criteria** | Each in-scope AC is implemented and has a test. Nothing is implemented that the story does not ask for. |
| **Design (LLD / contract)** | Paths, fields, status codes, and error model match. Validation rules and limits match. Layering follows the LLD. |
| **Security (OWASP Top 10)** | Broken access control (authorisation per operation, object-level checks); injection (SQL, NoSQL, command, LDAP, XPath; parameterised queries); input validation at the boundary; authentication and session handling; security misconfiguration (CORS, debug flags, verbose errors); vulnerable or unverified dependencies; SSRF on outbound calls; insecure deserialisation; cryptography (no home-made crypto, no weak hashes). |
| **Secrets** | No keys, tokens, passwords, or connection strings in code, config, tests, or comments. Configuration comes from the environment or a secret store. |
| **Personal data** | No logging of phone numbers, national IDs, names, emails, IBANs, or free-text customer input. No personal data in URLs or query strings. Error responses do not leak internals or other customers' data. Test fixtures are synthetic. |
| **Arabic and Unicode** | UTF-8 end to end (database collation, HTTP headers, file I/O); length checked in characters, not bytes; no case-folding or trimming that breaks Arabic; normalisation where text is compared or searched; RTL layout on UI changes; Arabic-Indic digits accepted or converted where input allows them. |
| **Dates, time, money** | Business time zone, not server default; working week from the LLD; Hijri dates where required; decimal types and explicit rounding for money. |
| **Reliability** | Errors handled, not swallowed; timeouts and retries on outbound calls; idempotency where the LLD requires it; transactions around multi-step writes. |
| **Performance** | N+1 queries, unbounded result sets, missing pagination, missing indexes for new queries, work inside loops that should be batched, blocking calls on the UI thread (mobile). |
| **Tests** | Tests assert the required behaviour, not the implementation. No disabled, skipped, or weakened tests. The unit under test is not mocked. Edge cases covered. |
| **Readability** | Names, size of functions, dead code, comments that explain why, consistency with the codebase. |

Verify before you report. If you suspect a problem, read the code it depends on. Do not report a finding you have not checked; say "unverified" if you cannot check.

## Step 3: Write the report

Save to `work/<slug>/dev/reviews/<branch-or-PR>.md`:

1. **Summary:** what the change does in two sentences, and a verdict: *ready*, *ready after blocking fixes*, or *needs rework*.
2. **Findings**, ranked by severity, one row each:

   | # | Severity | Type | Location | Finding | Suggested fix |
   | --- | --- | --- | --- | --- | --- |
   | 1 | Blocking | Security | `src/complaints/ComplaintController.java:42` | Logs full request body, including the customer's mobile number | Log the complaint ID only |

   - **Blocking:** must be fixed before merge (missed AC, security or personal-data issue, broken contract, disabled test, data loss).
   - **Should fix:** a real defect or risk with low impact.
   - **Suggestion:** readability or style; the author decides.

3. **Acceptance criteria coverage:**

   | AC | Implemented | Tested | Notes |
   | --- | --- | --- | --- |

4. **Questions for the author** and any `[OPEN]` design gaps to take to the architect.

## Step 4: Self-review and hand over

| Check | Result |
| --- | --- |
| Every finding has a file and line | ✅ / list gaps |
| Every blocking finding is verified, not guessed | |
| Every AC is checked | |
| Personal data and secrets checked | |
| No secret or personal-data value repeated in the report | |

Then tell the developer:

- fix the blocking findings first, then re-run this review on the new diff;
- on GitHub, also request **Copilot code review** on the PR. It reviews the diff in place and catches common bugs; this workflow adds the story, LLD, and FPT data rules. They complement each other;
- a human reviewer still approves the merge. If the change is high-risk (authentication, payments, personal data), suggest an Opus-class model for a second pass and a security-minded reviewer.
