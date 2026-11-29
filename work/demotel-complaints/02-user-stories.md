# User stories: DemoTel complaint tracking (extract for the complaint service)

> **Synthetic.** DemoTel is a fictional GCC mobile operator. Every name, number and figure is invented. Data class: 🟢 green.

| Field | Value |
| --- | --- |
| Version | 0.3 (reviewed) |
| Input BRD | `01-brd.md` v0.4 (not included in this extract) |
| Status | Ready for development: US-001. Done: US-002. Later: US-003 |

## US-001 · Log a complaint

**As a** call-centre agent or a customer using the mobile app, **I want to** log a complaint once, with the channel, category and description, **so that** it is tracked against the regulator's SLA and the customer does not have to repeat their story.

**Traces to:** FR-001, FR-002, FR-004, NFR-003 · **API:** API-001 · **Screens:** SCR-003 (agent form), SCR-011 (app form)

### Acceptance criteria

```gherkin
Scenario: AC1 A valid complaint is logged
  Given customer CUS-000101 exists in the CRM
  When a complaint is submitted with channel CALL_CENTRE, category BILLING and a description of 10 to 2000 characters
  Then the complaint is stored with status RECEIVED
  And the response is 201 Created with the complaint id, a reference such as CMP-2026-000123, acknowledgeBy and resolveBy

Scenario: AC2 Missing or unknown channel
  When a complaint is submitted without a channel, or with a channel that is not in the list
  Then the response is 400 with a field error for "channel"
  And nothing is stored

Scenario: AC3 Description length
  When the description is shorter than 10 or longer than 2000 characters
  Then the response is 400 with a field error for "description"

Scenario: AC4 Arabic description
  When the description is written in Arabic
  Then it is stored and returned exactly as submitted
  And its length is counted in characters, not bytes

Scenario: AC5 SLA dates use the Sunday to Thursday week
  Given a complaint is received on Thursday 26 November 2026
  Then acknowledgeBy is Sunday 29 November 2026
  And resolveBy is 15 working days after the received date

Scenario: AC6 Unknown customer
  Given no customer CUS-999999 exists in the CRM
  When a complaint is submitted for CUS-999999
  Then the response is 422 with type ".../unknown-customer"

Scenario: AC7 Safe retry
  When the same request is sent twice with the same Idempotency-Key
  Then only one complaint is stored
  And both responses return the same complaint
```

### Business rules

| ID | Rule |
| --- | --- |
| RULE-001 | Working days are Sunday to Thursday. Public holidays also count as non-working days once the HR calendar is available. |
| RULE-002 | Acknowledge within 1 working day, resolve within 15 working days (synthetic regulator rule). |
| RULE-003 | The description must be 10 to 2000 characters, Arabic or English. |

### Notes

- The mobile number and national ID are used by the CRM to find the customer; the complaint service only stores the CRM's `customerRef`.
- `[OPEN]` Q-004: does a complaint received after 17:00 count as received the next working day? Owner: BA (Mona), with the client's customer-care director.

## US-002 · View a complaint (done)

**As an** agent, **I want to** see a complaint and its SLA dates, **so that** I can answer the customer. **API:** API-002, API-003. Implemented in `ComplaintQueryController`.

## US-003 · Acknowledge by SMS (later)

**As a** customer, **I want** an SMS in my preferred language when my complaint is logged, **so that** I know it was received. **API:** event `complaint.created` (LLD section 3). Not in this release.
