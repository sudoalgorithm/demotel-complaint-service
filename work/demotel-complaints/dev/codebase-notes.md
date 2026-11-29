# Codebase notes: DemoTel complaint service

> Slug `demotel-complaints` · Data class 🟢 green (synthetic) · Written 2026-11-26 by `dev-legacy-explain` · Goal: prepare for US-001 (API-001 Log a complaint). One-page overview.

## 1. Purpose

This Spring Boot service stores DemoTel customer complaints and works out their regulator SLA dates: acknowledge within 1 working day and resolve within 15, on a Sunday to Thursday week (`README.md:7`, `06-lld.md` §1). Today it is **read-only**. API-002 and API-003 are built (US-002). API-001 `POST /v1/complaints` (US-001) is not built yet (`ComplaintQueryController.java:12`).

## 2. Technology

| Item | Value | Source |
| --- | --- | --- |
| Language | Java 21 | `pom.xml:21` |
| Framework | Spring Boot 3.4.1 (web, validation, test) | `pom.xml:10,25-37` |
| Build and test | `./mvnw test`: 10 tests, all green on 2026-11-26 | `README.md:14` |
| Run | `./mvnw spring-boot:run -Dspring-boot.run.profiles=local` (`local` loads sample data) | `README.md:16`, `SampleComplaints.java:16` |
| Errors | RFC 9457 Problem Details on | `application.properties:3` |
| Storage | In-memory `ConcurrentHashMap`; PostgreSQL planned for 0.4 | `InMemoryComplaintRepository.java:14,19` |
| Dependency map | `./mvnw -q compile && python3 tools/callgraph.py` → `target/callgraph.html` | `README.md:22-28` |

## 3. Structure (`src/main/java/com/demotel/complaints/`)

| Folder | Holds |
| --- | --- |
| `complaint/` | `Complaint` record, enums (`Channel`, `Category`, `ComplaintStatus`), repository interface and in-memory implementation, read controller and service, `ComplaintResponse` DTO, `local` seed data |
| `sla/` | `WorkingCalendar` (weekend Fri/Sat, empty holidays) and `SlaCalculator` (1 and 15 working days) |
| `crm/` | `CrmClient` interface, `CustomerSummary`, `StubCrmClient` with 3 synthetic customers |
| `common/` | `ApiExceptionHandler` (404 only), `ClockConfig` (`Clock` bean) |
| `work/demotel-complaints/` | Stories (`02-user-stories.md`) and LLD (`06-lld.md`) |

## 4. Entry points

| Entry point | Type | File:line | What it does |
| --- | --- | --- | --- |
| `GET /v1/complaints/{id}` | HTTP (API-002) | `ComplaintQueryController.java:23` | Service `get` → repository `findById`. Returns 404 Problem Details if missing. |
| `GET /v1/customers/{customerRef}/complaints` | HTTP (API-003) | `ComplaintQueryController.java:28` | Lists the customer's complaints, newest first (`InMemoryComplaintRepository.java:35-38`) |
| `SampleComplaints.seed` | `CommandLineRunner`, `local` profile only | `SampleComplaints.java:20` | Seeds 2 synthetic complaints (ids `…0001` and `…0002`) |
| `ComplaintServiceApplication.main` | Boot main | `ComplaintServiceApplication.java:9` | Starts the app |
| **`POST /v1/complaints`** | **missing** | n/a | US-001. Plan: new `ComplaintController` and `ComplaintService`, following the query pair (`06-lld.md:50`) |

## 5. Key flows

**Today (API-002), checked against the compiled call graph:**

```mermaid
sequenceDiagram
    actor A as Agent desktop
    participant QC as ComplaintQueryController
    participant QS as ComplaintQueryService
    participant R as InMemoryComplaintRepository
    participant EH as ApiExceptionHandler
    A->>QC: GET /v1/complaints/{id}
    QC->>QS: get(id)
    QS->>R: findById(id)
    alt found
        R-->>QS: Optional[Complaint]
        QS-->>QC: Complaint
        QC-->>A: 200 ComplaintResponse.from(c)
    else missing
        QS-->>EH: throw ComplaintNotFoundException
        EH-->>A: 404 Problem Details (complaint-not-found)
    end
```

The US-001 target flow is in `06-lld.md` §4.

**Module dependencies.** Solid lines are calls that exist today. Dashed lines are calls US-001 will add.

```mermaid
flowchart LR
    QC[ComplaintQueryController] --> QS[ComplaintQueryService] --> R[(ComplaintRepository<br/>InMemory)]
    Seed[SampleComplaints<br/>local only] --> R
    Seed --> SLA[SlaCalculator] --> WC[WorkingCalendar]
    Seed --> Clock[Clock bean]
    CC[ComplaintController<br/>NEW]:::new -.-> CS[ComplaintService<br/>NEW]:::new
    CS -.-> R
    CS -.-> SLA
    CS -.-> CRM[CrmClient<br/>StubCrmClient]
    CS -.-> Clock
    classDef new stroke-dasharray: 4 4
```

From the call graph (`target/callgraph.json`): `SlaCalculator` and `ComplaintRepository.save/nextReference` are only called by `SampleComplaints.seed`. **No production code calls either `CrmClient` method.**

## 6. External dependencies

| Dependency | State | Note |
| --- | --- | --- |
| CRM customer master | Stubbed (`StubCrmClient.java:16-24`) | Knows CUS-000101/102/103. CUS-999999 is unknown, which suits AC6. Real CRM: about 50 req/s and a 2 s timeout, then 503 (`06-lld.md:128`). The stub has no timeout behaviour. |
| HR holiday calendar | Not integrated | `WorkingCalendar.java:17-18` TODO; open question Q-007 |
| PostgreSQL | Not yet (0.4) | |
| Libraries | Spring Boot 3.4.1 BOM only | Nothing outdated or extra |

## 7. Risky areas (for US-001)

| Area | File(s) | Why it is risky |
| --- | --- | --- |
| **Time zone** | `ClockConfig.java:14` | Uses `Clock.systemDefaultZone()`, but the LLD requires **Asia/Dubai** (`06-lld.md:123`). On a UTC server, a complaint at 00:30 Dubai time gets the previous day's date and wrong SLA dates. Tests pin dates directly, so they do not catch this. |
| **Personal data in logs** | `StubCrmClient.java:33` | Logs the MSISDN in plain text, which breaks `06-lld.md:133`. The method has no callers today, but don't copy the pattern or call it from US-001. |
| Idempotency | `ComplaintRepository.java` | No key store, no 24 h expiry, no atomic "check then save". A naive version races when two retries arrive at once (AC7). |
| Reference sequence | `InMemoryComplaintRepository.java:20,43` | One counter for every year that never resets per year and restarts at 1 on reboot. Once storage is persistent, references collide with the earlier ones. |
| Error handling | `ApiExceptionHandler.java` | Handles 404 only. US-001 needs 400 with `errors[]` per field, 422 unknown-customer and 503 CRM timeout. `[ASSUMPTION]` Boot's default 400 Problem Details has no `errors[]`, so a handler is needed. |
| Arabic length | n/a (new code) | AC4 counts characters, not bytes. `@Size` counts UTF-16 code units, which is fine for Arabic letters but miscounts emoji and supplementary characters. |
| After-17:00 rule | n/a | Q-004 is open. Don't invent a cut-off. |
| Thin test coverage | `src/test/**` | No tests for `ApiExceptionHandler` alone, API-003, `StubCrmClient` or `ClockConfig`. |

## 8. Where to make common changes

- **Add API-001:** new `complaint/ComplaintController.java`, `ComplaintService.java` and `CreateComplaintRequest.java` (Bean Validation: `@NotNull` enums, `@Pattern("CUS-\\d{6}")`, `@Size(10,2000)`). Add handlers to `common/ApiExceptionHandler.java` and an idempotency store (repository method or separate component).
- **Add a field to a complaint:** `Complaint.java`, `ComplaintResponse.java` (record and `from`), `SampleComplaints.java`, and the test fixtures in `ComplaintQueryControllerTest` and `InMemoryComplaintRepositoryTest`.
- **Change SLA rules:** `SlaCalculator.java:13-14`, `WorkingCalendar.java:15-18`.
- **Add a CRM customer for tests:** `StubCrmClient.java:16-19`.

## 9. Things to verify with the team

- `[OPEN]` Q-004: does a complaint after 17:00 count as received the next working day? Owner: the BA (named in `02-user-stories.md:67`) and the client's customer-care director.
- `[OPEN]` Q-007: source of the public holiday calendar. Owner: the Architect and HR.
- `[OPEN]` Should `ClockConfig` be fixed to `Asia/Dubai` as part of US-001, or in a separate change? Owner: tech lead.
- `[OPEN]` Where should idempotency keys live (in memory now, then PostgreSQL), and what happens when a key is reused with a different body? The LLD doesn't say. Owner: architect.
- `[OPEN]` Should the reference sequence be per year (`CMP-YYYY-nnnnnn` suggests it)? Owner: BA.
- `[ASSUMPTION]` AC5 `resolveBy` for Thu 26 Nov 2026 = **Thu 17 Dec 2026** (worked by hand from `WorkingCalendar.addWorkingDays`; it matches the fixture at `ComplaintQueryControllerTest.java:34`).
- `[ASSUMPTION]` `language` defaults to the CRM's `preferredLanguage` when missing (`06-lld.md:78`). This is the only reason US-001 uses `CustomerSummary.preferredLanguage`.

## Self-review

| Check | Result |
| --- | --- |
| Every claim about the code has a file reference | ✅ |
| Inferences marked `[ASSUMPTION]` | ✅ |
| Diagrams match the code (checked against `target/callgraph.json`) | ✅ |
| No secrets, keys, or personal data copied | ✅ Only synthetic `CUS-` refs; no MSISDNs copied |
| No restricted files opened | ✅ None exist in the repo |

Files read: `README.md`, `.gitignore`, `.claude/settings.json`, `pom.xml`, `application.properties`, every file under `src/main/java` and `src/test/java`, `work/demotel-complaints/02-user-stories.md`, `work/demotel-complaints/06-lld.md`.
