# Implementation plan: US-001 Log a complaint

> Slug `demotel-complaints` · Data class 🟢 green (synthetic; confirmed by developer) · Written 2026-11-26 by `dev-story-plan` · **Status: awaiting developer approval. No production code written.**

## What the story requires

- `POST /v1/complaints` (API-001) logs a complaint for a CRM customer and returns **201**, a `Location` header and a `ComplaintResponse` with id, reference `CMP-YYYY-nnnnnn`, status `RECEIVED`, `acknowledgeBy` and `resolveBy` (AC1; `06-lld.md` §3–4).
- Bean Validation on `CreateComplaintRequest` returns **400** Problem Details with `errors[]` per field: required fields, the `channel`/`category` enums, `customerRef` pattern `CUS-\d{6}`, description 10–2000 characters counted as characters (AC2–AC4, RULE-003; LLD §3, §6).
- If the CRM doesn't know the customer, return **422** with type `https://api.demotel.example/problems/unknown-customer` (AC6; LLD §6). A missing `language` defaults to the CRM's `preferredLanguage` (LLD §3).
- SLA dates come from the existing `SlaCalculator` (1 and 15 working days, Sunday to Thursday), using the business time zone **Asia/Dubai** (AC5, RULE-001/002; LLD §6).
- The `Idempotency-Key` header is required. Sending the same key again within 24 hours returns the first complaint with 201, and only one complaint is stored (AC7; LLD §7).
- Logs may contain the complaint id, reference and `customerRef` only, never the description (LLD §8).

## 1. Story and scope

| Item | Value |
| --- | --- |
| Story | US-001 Log a complaint |
| In scope | AC1, AC2, AC3, AC4, AC5, AC6, AC7. No feature flag. |
| Traces | FR-001, FR-002, FR-004, NFR-003 · API-001 · SCR-003, SCR-011 (front ends are not in this repo) |
| Out of scope | US-003 SMS / `complaint.created` event; PostgreSQL (release 0.4); public holidays (Q-007); after-17:00 cut-off (Q-004); real CRM integration, timeout and **503** (see [OPEN] O-6); authentication (API gateway, LLD §8) |

## 2. Approach

Add a write-side pair, `ComplaintController` → `ComplaintService`, that mirrors the existing `ComplaintQueryController` → `ComplaintQueryService` (`ComplaintQueryController.java:14-32`, `ComplaintQueryService.java:8-24`): constructor injection, a thin controller, logic in the service, `ComplaintResponse.from` for the body. The service follows the LLD §4 sequence: idempotency lookup, CRM `findByCustomerRef`, `SlaCalculator`, repository `save`. It reuses `InMemoryComplaintRepository`, `SlaCalculator`, `StubCrmClient` and the `Clock` bean. Idempotency gets a small interface with an in-memory implementation, mirroring `ComplaintRepository`/`InMemoryComplaintRepository`, so release 0.4 can swap in PostgreSQL. Errors extend the existing `ApiExceptionHandler` (`ApiExceptionHandler.java:11-21`).

## 3. Files to change or add

| # | File | Change | Why |
| --- | --- | --- | --- |
| 1 | `src/main/java/.../complaint/CreateComplaintRequest.java` | **New** record: `@NotNull @Pattern("CUS-\\d{6}") customerRef`, `@NotNull Channel channel`, `@NotNull Category category`, `@NotNull @Size(min=10,max=2000) description`, optional `@Pattern("ar\|en") language` | AC2, AC3, AC4; LLD §3 table, §6 |
| 2 | `src/main/java/.../complaint/ComplaintController.java` | **New**. `@PostMapping("/v1/complaints")` with `@Valid @RequestBody`, required `@RequestHeader("Idempotency-Key")`. Returns `ResponseEntity.created(/v1/complaints/{id}).body(ComplaintResponse.from(..))` | AC1, AC7; API-001; LLD §2.2, §4 |
| 3 | `src/main/java/.../complaint/ComplaintService.java` | **New**. `create(request, idempotencyKey)`: key seen → return the earlier complaint; else CRM lookup (empty → `UnknownCustomerException`); language = request or CRM `preferredLanguage`; `receivedAt = OffsetDateTime.now(clock)`; SLA dates from `receivedAt.toLocalDate()`; `nextReference(receivedAt.getYear())`; status `RECEIVED`; save; record key. One INFO log line with id, reference, `customerRef` only. | AC1, AC5, AC6, AC7; LLD §2.1, §4, §8 |
| 4 | `src/main/java/.../complaint/UnknownCustomerException.java` | **New** `RuntimeException`, like `ComplaintNotFoundException.java` | AC6; LLD §6 |
| 5 | `src/main/java/.../complaint/IdempotencyStore.java` | **New** interface: atomically "get the complaint id for this key, or run the create and record it" | AC7; LLD §7 |
| 6 | `src/main/java/.../complaint/InMemoryIdempotencyStore.java` | **New** `@Repository`. `ConcurrentHashMap<String, Entry(complaintId, createdAt)>` with per-key atomic `compute`. An entry older than 24 h (by the `Clock`) counts as absent. | AC7; LLD §7 "kept for 24 hours" |
| 7 | `src/main/java/.../common/ApiExceptionHandler.java` | **Change**: add 400 for `MethodArgumentNotValidException` with `errors[]` (field + message, **no rejected value**); 400 for unreadable JSON / invalid enum value, mapped to a field error on that property; 400 for a missing `Idempotency-Key`; 422 for `UnknownCustomerException`. Keep the 404 handler as it is. | AC2, AC3, AC6; LLD §6, §7 |
| 8 | `src/main/java/.../common/ClockConfig.java` | **Change**: `Clock.system(ZoneId.of("Asia/Dubai"))` instead of `systemDefaultZone()` | AC5; LLD §6 "Business time zone is Asia/Dubai (UTC+4) — `Clock` bean". **Needs your approval** (see Risk R-1). |
| 9 | `src/test/java/.../complaint/ComplaintControllerTest.java` | **New**, `@SpringBootTest @AutoConfigureMockMvc` like `ComplaintQueryControllerTest`, with a `@TestConfiguration` `@Primary` fixed `Clock` at Thu 2026-11-26 10:00 +04:00 | All ACs |
| 10 | `src/test/java/.../complaint/ComplaintServiceTest.java` | **New** plain unit test using the real `InMemoryComplaintRepository`, `SlaCalculator(new WorkingCalendar())`, `StubCrmClient`, `InMemoryIdempotencyStore` and `Clock.fixed`. No mocks needed. | AC1, AC5, AC6, AC7 |
| 11 | `src/test/java/.../complaint/InMemoryIdempotencyStoreTest.java` | **New** unit test | AC7 |
| 12 | `src/test/java/.../common/ClockConfigTest.java` | **New** one-line unit test: zone is `Asia/Dubai` | AC5 / LLD §6 |

That is 8 main files (6 new, 2 changed) and 4 test files, a little over the ~10-file guideline. Most files are tiny (records, an exception, a one-line config). I don't recommend splitting: AC1–AC7 all go through the same endpoint.

## 4. Tests to write first

All data is synthetic: the stub customers `CUS-000101` (en), `CUS-000102` (ar), and the unknown `CUS-999999`. Descriptions are invented text.

| # | Test | Level | Covers | Synthetic data |
| --- | --- | --- | --- | --- |
| T1 | Valid complaint → 201, `Location: /v1/complaints/{id}`, body has id, `reference` matching `CMP-2026-\d{6}`, `status=RECEIVED`, `acknowledgeBy`, `resolveBy`; then `GET` by id returns it | integration | AC1, API-001 | CUS-000101, CALL_CENTRE, BILLING, 40-char English text, key `k-ac1` |
| T2 | Service stores the complaint with status RECEIVED and `receivedAt` = clock instant at +04:00 | unit | AC1 | same |
| T3 | Missing `channel` → 400, `errors[]` contains `channel`; customer's complaint count unchanged | integration | AC2 | CUS-000101 |
| T4 | `channel: "FAX"` → 400, `errors[]` contains `channel`; nothing stored | integration | AC2 | CUS-000101 |
| T5 | Missing / unknown `category` → 400 field error `category` | integration | LLD §6 "required fields and enums" | CUS-000101 |
| T6 | Missing `customerRef`, or `customerRef: "CUST-1"` → 400 field error `customerRef` | integration | LLD §3 pattern | none |
| T7 | Description of 9 chars → 400 `description`; 10 → 201; 2000 → 201; 2001 → 400 | integration | AC3, RULE-003 | generated `"x".repeat(n)` |
| T8 | Missing description → 400 `description` | integration | LLD §6 required | |
| T9 | Arabic description is returned and then read back via `GET` **exactly** as sent (byte-for-byte string equality) | integration | AC4 | CUS-000102, invented Arabic sentence |
| T10 | Arabic description of exactly 10 characters (20 UTF-8 bytes) → 201; 9 Arabic characters → 400; 2000 Arabic characters (4000 bytes) → 201 | integration | AC4 "characters, not bytes" | `"ب".repeat(n)` |
| T11 | `language: "fr"` → 400 field error `language` | integration | LLD §3 `ar`/`en` | CUS-000101 |
| T12 | `language` omitted for CUS-000102 → stored `ar`; omitted for CUS-000101 → `en` | unit | LLD §3 default | stub customers |
| T13 | Clock Thu 2026-11-26 10:00 +04:00 → `acknowledgeBy=2026-11-29`, `resolveBy=2026-12-17` | unit + asserted in T1 | AC5, RULE-001/002 | fixed clock |
| T14 | Clock instant 2026-11-25T21:30Z (= Thu 01:30 Dubai) → received date Thursday, same SLA dates as T13 | unit | AC5 + LLD §6 time zone | fixed clock |
| T15 | `ClockConfig.clock().getZone()` is `Asia/Dubai` | unit | LLD §6 | none |
| T16 | `CUS-999999` → 422, `type` ends with `/problems/unknown-customer`; nothing stored | integration + unit | AC6 | CUS-999999 |
| T17 | Same body sent twice with the same key → both 201, same `id` and `reference`; customer count +1 only | integration | AC7 | key `k-ac7` |
| T18 | Two threads call `create` with the same key at once → one complaint stored, both get the same id | unit | AC7 (concurrency) | key `k-race` |
| T19 | Same key after 24 h (advance clock) → a new complaint is created | unit (store) | LLD §7 24 h | mutable test clock |
| T20 | Missing `Idempotency-Key` header → 400, nothing stored | integration | LLD §3/§7 "required" | |
| T21 | Log output of a successful create contains id/reference/`customerRef` and **does not** contain the description; 400 response bodies do not echo the description | integration (`OutputCaptureExtension`) | LLD §8 | unique marker text in description |

## 5. Steps (each ends with green tests and a commit)

0. **Baseline.** The repo has no commits. Commit the untracked starter code as-is first so each later step has a clean diff (see O-9). Run `./mvnw test`: 10 green today.
1. Write T15, then change `ClockConfig` to Asia/Dubai → commit. *(If not approved, drop this step and T14/T15.)*
2. Write T1 (happy path) → add `CreateComplaintRequest`, `ComplaintController`, a minimal `ComplaintService` (no CRM, no idempotency yet), and a fixed test clock → commit.
3. Write T2, T13, T14 (status, `receivedAt`, SLA dates) → commit.
4. Write T16 → add the CRM lookup, `UnknownCustomerException`, and the 422 handler → commit.
5. Write T12 → language default from the CRM → commit.
6. Write T3, T6, T8, T11 → field-error 400 handler with `errors[]` → commit.
7. Write T4, T5 → map unreadable/invalid enum JSON to a field error → commit.
8. Write T7, T9, T10 → description length and Arabic round-trip (expected to pass with `@Size`; if so, they pin the behaviour) → commit.
9. Write T19/T18 for the store, then T17, T20 → `IdempotencyStore`, `InMemoryIdempotencyStore`, required header, 400 when it's missing → commit.
10. Write T21 → the single INFO log line, checked so the description doesn't leak → commit.
11. Full `./mvnw test`, then `dev-code-review` on the diff.

## 6. Risks

| ID | Risk | Mitigation in this plan |
| --- | --- | --- |
| R-1 | **Time zone.** `ClockConfig` uses the server's default zone (`ClockConfig.java:14`). On a UTC host, complaints between 00:00 and 04:00 Dubai time get the previous day's date and wrong SLA dates. Fixing it also changes the `local` sample data and `GET` output on non-Dubai hosts. | Step 1 + T14/T15. You decide whether it ships in this change. |
| R-2 | **Invalid enum ≠ field error.** Jackson rejects `"FAX"` before Bean Validation runs (`HttpMessageNotReadableException`), so AC2's field error for `channel` doesn't happen on its own. | T4 drives a handler that reads the failing property path from the Jackson cause. |
| R-3 | **Two exception handlers.** With `spring.mvc.problemdetails.enabled=true` Boot registers its own handler for the standard MVC exceptions. If our handler covers the same exceptions, it's unclear which one wins. | `[ASSUMPTION]` A-3. Verify in step 6: if the first failing test shows Boot's response, make `ApiExceptionHandler` extend `ResponseEntityExceptionHandler` and override. |
| R-4 | **Idempotency race.** Check-then-save lets two simultaneous retries create two complaints. | Per-key atomic `compute` in the store (T18). It holds a per-key lock during the CRM call; acceptable in memory, revisit for PostgreSQL. |
| R-5 | **Personal data.** The description is personal (LLD §5). It could leak through the log line, the exception message, or `rejectedValue` in `errors[]`. | T21; `errors[]` carries field + message only. |
| R-6 | **Characters vs code points.** `@Size` counts UTF-16 units. That is correct for Arabic letters and harakat, but an emoji counts as 2. | T10 covers Arabic; emoji is O-4. |
| R-7 | **Reference sequence** is global, never resets per year, and restarts on reboot (`InMemoryComplaintRepository.java:20,43`). | Not changed (O-7). |
| R-8 | **Memory growth.** Expired idempotency keys stay in the map until reboot. | Acceptable for in-memory 0.3; note for 0.4. |
| R-9 | **API consumers.** Additive only: a new endpoint; GET responses unchanged except the R-1 zone offset. | No breaking change. |

## 7. Assumptions and open questions

| ID | Item | Owner |
| --- | --- | --- |
| A-1 | `[ASSUMPTION]` The received date is the calendar date in Asia/Dubai, with **no** 17:00 cut-off until Q-004 is answered. The date calculation stays in one private method so the change is easy. | BA to confirm via Q-004 |
| A-2 | `[ASSUMPTION]` `CreateComplaintRequest` is the "command" in the LLD's `create(command, key)`; no separate command class. | Tech lead |
| A-3 | `[ASSUMPTION]` Boot's Problem Details 400 for validation has no `errors[]`, so we add a handler (see R-3). | Verified by the first failing test |
| A-4 | `[ASSUMPTION]` A missing `Idempotency-Key` returns 400. The LLD says "required" and lists 400 but doesn't tie them together. | Architect |
| A-5 | `[ASSUMPTION]` An invalid `language` (not `ar`/`en`) returns 400, using LLD §6 "required fields and enums → 400". | Architect |
| A-6 | `[ASSUMPTION]` The 422 detail text is generic ("Customer not found in CRM"). The `customerRef` is pseudonymous; we don't repeat it. | Architect |
| O-1 | `[OPEN]` **Q-004:** is a complaint after 17:00 received the next working day? | BA (named in `02-user-stories.md:67`), client customer-care director |
| O-2 | `[OPEN]` What if a key is reused with a **different** body? This plan follows LLD §7 literally (return the first complaint). Many APIs return 422 instead. | Architect |
| O-3 | `[OPEN]` Shape of each `errors[]` element. The plan uses `{ "field", "message" }`, but the LLD doesn't define it and no `09-api-contract.yaml` exists. | Architect (consider `dev-api-contract`) |
| O-4 | `[OPEN]` Does "characters" in RULE-003 mean UTF-16 units or code points (emoji, rare scripts)? | BA |
| O-5 | `[OPEN]` Is a description of only whitespace (for example 10 spaces) valid? Nothing in the story or LLD rejects it; the plan does **not** add `@NotBlank`. Should the text be trimmed? (AC4 says "exactly as submitted", so the plan doesn't trim.) | BA |
| O-6 | `[OPEN]` LLD §7 says a CRM timeout (2 s) returns 503, but the CRM is a synchronous in-memory stub with no failure mode, so it can't be tested meaningfully here. Deferred to the CRM integration story? | Architect / tech lead |
| O-7 | `[OPEN]` Should `CMP-YYYY-nnnnnn` restart at 000001 each year? | BA |
| O-8 | `[OPEN]` For a complaint received on a Friday or Saturday, the calculator gives `acknowledgeBy` = Sunday (the next working day). Is that what the regulator rule means? | BA |
| O-9 | `[OPEN]` Is the baseline commit in step 0 fine, and on which branch? `main` has no commits. | Developer |
| O-10 | `[OPEN]` Is a blank `Idempotency-Key` header (`""`) the same as a missing one? Is there a length or format limit? | Architect |

## Files read

`README.md`, `pom.xml`, `src/main/resources/application.properties`, `.claude/settings.json`, `.gitignore`, every file in `src/main/java/com/demotel/complaints/**` and `src/test/java/com/demotel/complaints/**`, `work/demotel-complaints/02-user-stories.md`, `work/demotel-complaints/06-lld.md`, `work/demotel-complaints/dev/codebase-notes.md`, `target/callgraph.json`. Looked for but not present: `09-api-contract.yaml`, `04-ux-spec.md`, `08-threat-model.md`, `AGENTS.md`, `CLAUDE.md`, `.github/copilot-instructions.md`.

## Self-review

| Check | Result |
| --- | --- |
| Every acceptance criterion in scope has at least one test | ✅ AC1 T1–T2 · AC2 T3–T4 · AC3 T7 · AC4 T9–T10 · AC5 T13–T14 · AC6 T16 · AC7 T17–T19 |
| Every change traces to an AC or a design element | ✅ See the "Why" column; `ClockConfig` traces to LLD §6 and is flagged for approval |
| The plan follows an existing pattern in the code | ✅ Query controller/service pair, repository interface + in-memory impl, exception + `ApiExceptionHandler`, `@SpringBootTest` + MockMvc tests |
| No behaviour added that is not in the story or LLD | ✅ Gaps (whitespace, emoji, key reuse, 503, blank key, Friday ack) are `[OPEN]`, not implemented. A-4/A-5/A-6 are the narrowest reading of LLD §3/§6/§7. |
| Assumptions and open questions are marked | ✅ A-1 to A-6, O-1 to O-10 |
| Test data is synthetic | ✅ Stub customers and invented text only |
| No secrets or personal data seen in the workspace | ✅ No `.env`, keys, dumps or logs. `StubCrmClient` holds synthetic MSISDNs only. |
