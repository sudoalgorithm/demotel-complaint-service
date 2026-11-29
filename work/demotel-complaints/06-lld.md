# Low-Level Design: Complaint service

> **Synthetic.** Workshop material for DemoTel, a fictional operator. Data class: 🟢 green.

| Field | Value |
| --- | --- |
| Version | 0.3 (reviewed) |
| Input HLD | `05-hld.md` v0.2, component C-02 Complaint service |
| Status | Approved for US-001 and US-002 |

## 1. Scope

The complaint service (C-02) stores complaints from every channel, calculates SLA dates, and exposes them to the agent desktop and the mobile app. This LLD covers FR-001, FR-002, FR-004 and NFR-003.

## 2. Component design

### 2.1 Responsibilities

- Accept a complaint from the agent desktop or the mobile app backend (API-001).
- Check the customer exists in the CRM by `customerRef`.
- Calculate `acknowledgeBy` and `resolveBy` with the working calendar.
- Return complaints by id or by customer (API-002, API-003).

### 2.2 Internal structure

```mermaid
classDiagram
    class ComplaintController {
        +create(request, idempotencyKey) 201
    }
    class ComplaintQueryController {
        +get(id)
        +forCustomer(customerRef)
    }
    class ComplaintService {
        +create(command) Complaint
    }
    class ComplaintRepository
    class SlaCalculator
    class WorkingCalendar
    class CrmClient
    ComplaintController --> ComplaintService
    ComplaintQueryController --> ComplaintQueryService
    ComplaintService --> ComplaintRepository
    ComplaintService --> SlaCalculator
    ComplaintService --> CrmClient
    SlaCalculator --> WorkingCalendar
```

`ComplaintController` and `ComplaintService` are new for US-001. Follow the pattern of `ComplaintQueryController` and `ComplaintQueryService`.

### 2.3 Technology and libraries

| Concern | Choice | Version | Reason |
| --- | --- | --- | --- |
| Language | Java | 21 | Client standard |
| Framework | Spring Boot | 3.4 | Client standard |
| Validation | Jakarta Bean Validation (`spring-boot-starter-validation`) | via Boot | Field errors without hand-written checks |
| Errors | RFC 9457 Problem Details (`ProblemDetail`) | via Boot | Same format as the rest of the client's APIs |
| Storage | In memory (release 0.3), PostgreSQL from release 0.4 | | |

## 3. Interfaces

| ID | Operation | Method and path | Request | Response | Errors | Requirements |
| --- | --- | --- | --- | --- | --- | --- |
| API-001 | Log a complaint | `POST /v1/complaints` | `CreateComplaintRequest`, header `Idempotency-Key` (required) | `201` + `Location` + `ComplaintResponse` | `400`, `422`, `500` | FR-001, FR-002, US-001 |
| API-002 | Get a complaint | `GET /v1/complaints/{id}` | | `200 ComplaintResponse` | `404` | FR-004, US-002 |
| API-003 | Complaints for a customer | `GET /v1/customers/{customerRef}/complaints` | | `200 ComplaintResponse[]` | | FR-004, US-002 |

### CreateComplaintRequest

| Field | Type | Required | Rule |
| --- | --- | --- | --- |
| `customerRef` | string | yes | Pattern `CUS-\d{6}`. Must exist in the CRM (else 422 unknown-customer). |
| `channel` | enum | yes | `CALL_CENTRE`, `MOBILE_APP`, `BRANCH`, `SOCIAL_MEDIA` |
| `category` | enum | yes | `BILLING`, `NETWORK`, `DEVICE`, `CUSTOMER_SERVICE`, `OTHER` |
| `description` | string | yes | 10 to 2000 characters (RULE-003). Arabic and English. |
| `language` | string | no | `ar` or `en`. If missing, use the CRM's `preferredLanguage`. |

## 4. Key flow: log a complaint

```mermaid
sequenceDiagram
    actor A as Agent desktop / app backend
    participant C as ComplaintController
    participant S as ComplaintService
    participant CRM as CrmClient
    participant SLA as SlaCalculator
    participant R as ComplaintRepository
    A->>C: POST /v1/complaints (Idempotency-Key)
    C->>C: Bean Validation (400 on failure)
    C->>S: create(command, key)
    S->>R: seen this key? (return the earlier complaint)
    S->>CRM: findByCustomerRef
    CRM-->>S: CustomerSummary or empty (422)
    S->>SLA: acknowledgeBy, resolveBy
    S->>R: save (status RECEIVED)
    S-->>C: Complaint
    C-->>A: 201 Created, Location: /v1/complaints/{id}
```

## 5. Data model

| Entity | Field | Type | Constraints | Classification |
| --- | --- | --- | --- | --- |
| Complaint | id | UUID | PK | internal |
| Complaint | reference | string | `CMP-YYYY-nnnnnn`, unique | internal |
| Complaint | customerRef | string | `CUS-\d{6}` | personal (pseudonymous) |
| Complaint | channel, category, status | enum | | internal |
| Complaint | description | text | 10–2000 chars | **personal** (free text may contain names or numbers) |
| Complaint | language | string | `ar` / `en` | internal |
| Complaint | receivedAt | timestamp with offset | business time zone | internal |
| Complaint | acknowledgeBy, resolveBy | date | | internal |

## 6. Business rules and validation

| Rule | Where enforced | Error returned |
| --- | --- | --- |
| Required fields and enums | Bean Validation on `CreateComplaintRequest` | 400, Problem Details with `errors[]` per field |
| Description 10–2000 characters (RULE-003) | `@Size(min = 10, max = 2000)` | 400 |
| Customer must exist in the CRM | `ComplaintService` | 422, type `https://api.demotel.example/problems/unknown-customer` |
| SLA dates (RULE-001, RULE-002) | `SlaCalculator` | |
| Business time zone is Asia/Dubai (UTC+4) | `Clock` bean | |

## 7. Error handling and resilience

- `Idempotency-Key` is required on API-001. The same key returns the complaint created the first time, with `201`. Keys are kept for 24 hours.
- CRM timeout: 2 seconds, no retry inside the request; return 503 with Problem Details. The CRM allows about 50 requests per second.

## 8. Security and logging

- Authentication is handled by the API gateway (OAuth 2.0 client credentials). Out of scope for this service.
- **Never log** the mobile number, national ID, or the complaint description. Log the complaint id, the reference and the `customerRef` only.

## 9. Open questions

| ID | Question | Owner |
| --- | --- | --- |
| Q-004 | Complaints after 17:00: received today or next working day? | BA |
| Q-007 | Public holiday calendar source and format | Architect, HR |
