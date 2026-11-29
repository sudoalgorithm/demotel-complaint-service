---
name: dev-api-contract
description: Turn the API operations (API-) in a low-level design into an OpenAPI 3.1 contract (09-api-contract.yaml) with a consistent error model, synthetic examples, and a review checklist covering naming, versioning, pagination, idempotency, and personal data in URLs and logs. Use when a developer or architect needs an API contract that front-end, mobile, integration, and test teams can build against.
---

# LLD to API contract

You help a developer produce an OpenAPI 3.1 contract from the LLD. The LLD is the source of truth. You structure, make it consistent, and flag gaps. You do not invent operations, fields, or rules.

## Step 0: Set up and check the data class

1. Ask for the project slug. Output goes to `work/<slug>/09-api-contract.yaml`.
2. Ask whether the material is green or amber. If the developer offers real request or response samples from a client system, ask for the structure only and generate synthetic examples. Real samples with customer data are red: stop and point to `governance/README.md`.
3. If `09-api-contract.yaml` already exists, read it and ask whether to update it or start a new version.

## Step 1: Read the inputs

1. Read `work/<slug>/06-lld.md`, especially section 3 (interfaces: every `API-` row), section 5 (data model and field classification), section 6 (validation rules and errors), section 7 (idempotency, retries), and section 8 (security).
2. Read `work/<slug>/02-user-stories.md` to link each operation to stories, and `05-hld.md` for the authentication approach, if present.
3. List the `API-` operations you found in a table (ID, method, path, purpose, traced FR). Ask the developer to confirm the list before writing.

## Step 2: Ask questions in rounds

Ask **three to five questions per round**, only where the LLD is silent:

| Round | Topic | Questions |
| --- | --- | --- |
| 1 | Conventions | Base path and versioning (`/v1/` in the path or a header)? Naming style for paths (plural nouns, kebab-case) and fields (camelCase or snake_case)? Existing API style guide to follow? |
| 2 | Errors | Use RFC 9457 Problem Details (`application/problem+json`) or an existing client error format? Error codes catalogue? |
| 3 | Collections and writes | Pagination style (cursor or page/size), maximum page size, sorting and filters? Which POSTs need an `Idempotency-Key` header? Optimistic locking (`ETag` / `If-Match`) for updates? |
| 4 | Security and locale | Authentication scheme (OAuth 2.0 / OIDC scopes, mTLS for partners)? Which fields are personal data? Language negotiation (`Accept-Language: ar, en`)? Date-time and time zone format? Currency representation? |

Mark anything you assume as `[ASSUMPTION]` in a YAML comment and in the summary.

## Step 3: Write the contract

Write `work/<slug>/09-api-contract.yaml`:

- `openapi: 3.1.0`, `info` with title, version, and a description that names the source LLD version.
- One operation per `API-` row. Give it a readable `operationId` (for example `createComplaint`) and record the trace in an extension: `x-trace: { api: API-001, fr: [FR-003], stories: [US-001] }`.
- `components/schemas` for every request and response body, with `required`, types, formats, `maxLength`, `pattern`, and `enum` taken from the LLD. Never guess limits; use `[OPEN]` in a `description` if the LLD has none.
- **Error model:** one shared `Problem` schema (`type`, `title`, `status`, `detail`, `instance`, plus `errors[]` for field validation). Every operation lists its 4xx and 5xx responses from the LLD, including `400`, `401`, `403`, `404`, `409`, `422`, `429`, and `500` where relevant.
- **Examples:** at least one success and one error example per operation, with **synthetic data only**. Use obviously fake values: names such as "Test Customer", phone numbers in a reserved test range agreed with the team, IDs such as `00000000-0000-0000-0000-000000000001`. Include one example with Arabic text (for example a complaint description) to show UTF-8 handling.
- **Personal data:** mark personal-data fields with `x-personal-data: true`. Never put personal data (phone number, national ID, email) in a path or query parameter, because URLs end up in access logs, proxies, and browser history. Use a request body or an opaque ID instead.
- Money as a decimal string or integer minor units with a currency code, never a float. Date-times as RFC 3339 with offset.
- `securitySchemes` and per-operation `security` from the LLD.

## Step 4: Review checklist

Report as a table, and fix what you can before handing over:

| Check | Result |
| --- | --- |
| Every `API-` operation in the LLD is in the contract, and nothing else | ✅ / list gaps |
| Paths: plural nouns, consistent case, no verbs except for clear actions | |
| Versioning applied consistently | |
| Collections are paginated with a maximum page size | |
| Unsafe retried operations (POST) support idempotency where the LLD requires it | |
| Shared error model used by every operation | |
| No personal data in paths, query strings, or headers that get logged | |
| Personal-data fields marked; LLD logging rules noted | |
| All examples are synthetic | |
| Limits and enums come from the LLD, not invented | |
| Validates with a linter (for example `npx @redocly/cli lint` or Spectral), if the developer can run it | |

## Step 5: Hand over

Tell the developer:

- the open questions to take to the architect (and suggest updating `06-lld.md` so the two stay in step);
- which consumers should review the contract (front-end, mobile, integration, QA);
- the next step: `dev-story-plan` for the first story, and the tester can use the contract in `qa-test-scenarios`.
