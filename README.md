# DemoTel complaint service

**Starter code for the *AI for Developers* sessions of FPT Middle East's AI in Everyday Delivery programme.**

> **Everything here is synthetic.** DemoTel is a fictional GCC mobile operator. Every customer, number and complaint is invented. Data class: 🟢 green. Never add real client or customer data to this repository.

A small Spring Boot service that tracks customer complaints and their regulator SLA dates (acknowledge in 1 working day, resolve in 15, Sunday to Thursday week). You can **read** complaints today. **Logging a new complaint (story US-001) is not built yet**: that is what the sessions do.

## Run it

You need **Java 21** (for example [Eclipse Temurin](https://adoptium.net)). Maven comes with the wrapper.

```bash
./mvnw test                                        # macOS / Linux
.\mvnw.cmd test                                    # Windows
./mvnw spring-boot:run -Dspring-boot.run.profiles=local
curl http://localhost:8080/v1/complaints/00000000-0000-0000-0000-000000000001
```

Tests run in under a minute. The first run downloads Maven and the dependencies.

## See the dependency map

```bash
./mvnw -q compile
python3 tools/callgraph.py          # Windows: python tools\callgraph.py   (or: uv run tools/callgraph.py)
open target/callgraph.html          # Windows: start target\callgraph.html
```

Each box is a class and each node a function. Arrows are real calls, read from the compiled code. Click a function to see its parameters, return type, the fields it reads and writes, the constants and log messages it uses, its annotations (for example the URL it serves), what it calls and who calls it. Add `#Class.method` to the URL to open with a function selected, for example `target/callgraph.html#StubCrmClient.findByMsisdn`.

It works on any compiled Java project: `python3 tools/callgraph.py --classes path/to/target/classes`. It needs a JDK (for `javap`) and Python 3.9+, and sends nothing anywhere.

## What is in here

| Path | What it is |
| --- | --- |
| `work/demotel-complaints/02-user-stories.md` | The stories. **US-001 Log a complaint** is next. |
| `work/demotel-complaints/06-lld.md` | The low-level design: API-001 to API-003, validation, errors, logging rules |
| `src/main/java/.../complaint` | Complaints: model, in-memory repository, the read API |
| `src/main/java/.../sla` | Working calendar (Sunday to Thursday) and SLA dates |
| `src/main/java/.../crm` | CRM client interface and a stub with synthetic customers |
| `.claude/skills/` | The AI workflows: `dev-legacy-explain`, `dev-dependency-map`, `dev-api-contract`, `dev-story-plan`, `dev-implement-tdd`, `dev-unit-tests`, `dev-code-review`. Claude Code and Copilot agent mode both read this folder. |
| `tools/callgraph.py` | Shortcut for the **dependency map** (the `dev-dependency-map` skill): every function, every call between them, and the values around each function, as an interactive page. Built from the compiled code with `javap`; nothing leaves your laptop. |
| `governance/README.md` | The data rules in one page |

## Lab: Part 1, understand and plan

Work in pairs. Use **Copilot Chat in agent mode** (VS Code, IntelliJ or Xcode) or **Claude Code**.

1. **Explain the code.** Build the dependency map (above) and keep it open. Then ask: *"Use the dev-legacy-explain workflow on this repository. Project slug demotel-complaints. I want an overview before I change anything."* Check three of its claims against the map and the code. Did it find anything risky? Is there a function nobody calls?
2. **Tell the AI how the team works.** Ask it to draft an `AGENTS.md` from what it learned: build and test commands, folder layout, conventions, data rules. Cut it to what is true and useful. Keep it short.
3. **Plan US-001.** Ask: *"Use the dev-story-plan workflow for US-001."* Answer its questions. **Do not let it write code yet.**
4. **Check the plan** against `06-lld.md`:
   - Does every acceptance criterion (AC1 to AC7) have a test?
   - Is there any rule in the plan that is **not** in the story or the LLD? Find it and strike it out.
   - Did it notice the open question about complaints after 17:00?

Bring your plan to Part 2, where we build it test-first.

## Lab: Part 2, build test-first and review

Work in pairs, on `main`. The approved plan from Part 1 is in `work/demotel-complaints/dev/US-001-plan.md`.

1. **Build three steps test-first.** Ask: *"Use the dev-implement-tdd workflow for US-001. Only plan tests T11, T1, T2 and T3, in that order. Show me each test failing before you write the code."* Check that every failure is an assertion, for the right reason, and that no test was changed to make it pass.
2. **Pin the legacy SLA code.** Ask: *"Use the dev-unit-tests workflow to pin what SlaCalculator and WorkingCalendar do today. No production code changes."* Then break `WorkingCalendar` on purpose (treat Friday as a working day) and check that the new tests go red. Undo it.
3. **Review a pull request.** `git checkout feature/US-001-log-complaint`. It compiles and all its tests pass. First review it yourself for 10 minutes and write down what you find. Then ask: *"Use the dev-code-review workflow on git diff main...HEAD."*
4. **Beat the AI.** What did you find that it missed? What did it find that you missed? Which of its findings did it verify by running code, and which only by reading it?
