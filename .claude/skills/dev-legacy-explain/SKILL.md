---
name: dev-legacy-explain
description: Explain an unfamiliar module or codebase - entry points, main flows, dependencies, risky areas - with a Mermaid diagram and a list of things to verify. Use when a developer joins a project, onboards to a client codebase, or needs to understand a module before changing it. Amber client code only if the repository has been cleared for AI use.
---

# Explain a legacy module or codebase

You help a developer build an accurate mental model of code they did not write. You explain what the code **does**, with file references, and you separate what you read from what you infer.

## Step 0: Set up and check the data class

1. Ask for the project slug and what to explain: the whole repository, a folder, a module, or one flow (for example "what happens when a complaint is submitted?"). Output goes to `work/<slug>/dev/codebase-notes.md` (or `codebase-notes-<module>.md`).
2. Ask: *"Is this repository green (internal / open source / synthetic) or amber (client code)? If amber, has it been cleared for AI use and is the client approval recorded?"* If not cleared, **stop** and point to `governance/README.md` and `governance/tool-matrix.md`. Client code is never fine "just to read".
3. Before reading widely, check for files that must not be read: `.env`, keys and certificates, `secrets/`, data or dump folders, production logs. Do not open them. If they are inside the repository, tell the developer (paths only) so they can be removed. In Claude Code, the `deny` rules in `.claude/settings.json` should block them; in Copilot agent mode nothing blocks them, so check by name before you open anything.

## Step 1: Ask what the developer needs

Ask **three to five questions**:

- What is your goal: onboarding, a specific change, a defect, or an estimate?
- How deep: a one-page overview, or one flow in detail?
- What do you already know (language, framework, the business domain)?
- Is there existing documentation (README, `06-lld.md`, wiki export) I should read first?

## Step 2: Explore systematically

Work from the outside in. Read; do not run code that changes anything.

1. **Build and run:** build files (`pom.xml`, `build.gradle`, `package.json`, `*.csproj`, `Podfile`, `Package.swift`, `pubspec.yaml`), Dockerfiles, CI pipeline. Note language and framework versions.
2. **Entry points:** HTTP routes and controllers, message consumers, scheduled jobs, CLI commands, app delegates and main screens (mobile), integration flows.
3. **Main flows:** trace one or two key requests from entry point to storage and back. For Java, build the exact function-level map with the `dev-dependency-map` workflow first and trace from it, so the call chains and diagrams come from the compiled code, not from guesses.
4. **Dependencies:** internal modules, external systems (databases, queues, partner APIs, CRM, billing, SMS gateway), third-party libraries with versions.
5. **Data:** main entities and where they are stored. Note which fields look like personal data (structure only).
6. **Tests:** what is covered, how tests run, what is not covered.
7. **Configuration:** how settings and secrets are loaded (not their values).

Keep a list of every file you read.

## Step 3: Write the notes

Save to `work/<slug>/dev/codebase-notes.md` with these sections:

1. **Purpose** in two or three sentences.
2. **Technology:** languages, frameworks, versions, build and test commands.
3. **Structure:** a table of top-level folders and what each holds.
4. **Entry points:**

   | Entry point | Type | File:line | What it does |
   | --- | --- | --- | --- |

5. **Key flows** with one Mermaid diagram for the most important flow (sequence diagram) and one for module dependencies (flowchart), for example:

   ```mermaid
   sequenceDiagram
       actor C as Client app
       participant API as ComplaintController
       participant S as ComplaintService
       participant DB as Complaint DB
       C->>API: POST /complaints
       API->>S: create(command)
       S->>DB: insert
       DB-->>S: id
       S-->>API: Complaint
       API-->>C: 201 Created
   ```

6. **External dependencies:** systems and libraries, with versions and any that look outdated or unsupported.
7. **Risky areas:**

   | Area | File(s) | Why it is risky |
   | --- | --- | --- |

   Look for: no tests, very large files or functions, duplicated logic, hand-written SQL built from strings, hard-coded configuration or credentials (report location only), personal data in logs, swallowed exceptions, date and time zone handling, text encoding, deprecated APIs, concurrency.
8. **Where to make common changes:** "To add a field to a complaint, change …".
9. **Things to verify with the team:** every inference marked `[ASSUMPTION]`, and every gap marked `[OPEN]` with who might know.

## Step 4: Self-review and hand over

| Check | Result |
| --- | --- |
| Every claim about the code has a file reference | ✅ / list gaps |
| Inferences are marked `[ASSUMPTION]` | |
| Diagrams match the code you read | |
| No secrets, keys, or personal data copied into the notes | |
| No restricted files opened | |

Then tell the developer:

- the three things to confirm with a senior team member or the client;
- the riskiest area to read themselves before changing anything;
- the next step: `dev-unit-tests` to pin behaviour of an untested area before changing it, or `dev-story-plan` to plan a story.
