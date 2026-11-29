---
name: dev-dependency-map
description: Build an exact, function-level dependency map of a Java codebase (every method, every call between methods, and the values around each one - parameters, return type, fields read and written, constants and log messages, annotations, callers) as an interactive HTML page plus JSON, using javap on the compiled classes. Then use the map to answer questions such as "who calls this?", "what does this endpoint touch?", find dead code, functions that write logs, and check claims made about the code. Use when a developer needs to understand dependencies in an unfamiliar Java/Spring codebase, before changing a method, or to verify an AI explanation. Runs locally; nothing is sent anywhere by the tool.
---

# Function-level dependency map (Java)

You help a developer see **which function talks to which**, with the values around each function. The map is built by a script from the compiled bytecode, so every edge is real. You never draw the call graph from memory or by guessing; you build it with the script and read its output.

The script is `scripts/callgraph.py` in this skill's folder (next to this file). In a repository it is usually at `.claude/skills/dev-dependency-map/scripts/callgraph.py`; for a personal install it is at `~/.claude/skills/dev-dependency-map/scripts/callgraph.py`. It needs a JDK (for `javap`) and Python 3.9+, and uses only the standard library. The page works offline: the graph libraries are bundled in `scripts/vendor/`.

## Step 0: Set up and check the data class

1. Ask which project or module to map, and the project slug for notes (`work/<slug>/dev/`).
2. Ask: *"Is this repository green (internal / open source / synthetic) or amber (client code, cleared for AI use, client approval recorded)?"*
   - The **script itself sends nothing anywhere**, so a developer may run it on any code they are allowed to have on their laptop.
   - **You** reading the JSON or the code is AI use. If the repository is not cleared, stop after Step 2: tell the developer how to open the HTML page themselves, and do not read the output. Point to `governance/README.md`.
3. Do not open `.env` files, keys, certificates, dumps or production logs. The script reads only `.class` files.

## Step 1: Compile

The map is built from compiled classes, so the code must compile.

| Build | Command | Classes folder |
| --- | --- | --- |
| Maven (wrapper) | `./mvnw -q compile` (Windows: `.\mvnw.cmd -q compile`) | `target/classes` |
| Maven | `mvn -q compile` | `target/classes` |
| Gradle | `./gradlew classes` | `build/classes/java/main` |
| Multi-module | compile at the root | one folder per module: map them one at a time, or the module you care about |

If compilation fails, stop and show the developer the first error. Do not try to fix the build in this workflow.

Ask before running a build if your harness asks for permission; it downloads dependencies on the first run.

## Step 2: Build the map

```bash
python3 <skill-folder>/scripts/callgraph.py --classes target/classes \
    --out target/callgraph.html --json target/callgraph.json
```

On Windows use `python` and backslashes. With uv: `uv run <skill-folder>/scripts/callgraph.py ...`. Add `--package com.example.orders` to limit the map to one package; by default it uses the common package of all classes.

The script prints `N classes, N functions, N calls -> target/callgraph.html`. Tell the developer to open it:

- macOS `open target/callgraph.html` · Windows `start target\callgraph.html` · Linux `xdg-open target/callgraph.html`
- Add `#Class.method` to open with a function selected, for example `target/callgraph.html#OrderService.create`.

How to read the page: each box is a class, each node a function. Solid arrows are real calls; dashed arrows go from an interface method to its implementation. Orange tags are HTTP endpoints (`@GetMapping`, `@PostMapping`, ...). A red border means the function writes a log. Clicking a function shows its parameters, return type, fields read and written, constants and log messages, annotations, calls, callers, library calls and source line.

`target/` is normally ignored by git, so the map is not committed. If it is not ignored, write it to a folder that is.

## Step 3: Use the map to answer the question

Read `target/callgraph.json` (only if the repository is cleared, Step 0). Each entry in `functions` has: `cls`, `label`, `header`, `source`, `line`, `annotations`, `params`, `returns`, `fields_read`, `fields_written`, `constants`, `calls`, `called_by`, `external` (library calls), `logs`, `endpoint`. `implements` links interface methods to implementations.

Answer the developer's question from the map, and always give `File.java:line` so they can check. Typical questions:

| Question | How to answer from the map |
| --- | --- |
| What does endpoint X touch? | Start at the function whose `endpoint` matches; follow `calls` (and `implements`) to the leaves. List the chain and the fields and library calls on the way. |
| Who calls function Y? What breaks if I change it? | `called_by`, recursively up to endpoints, scheduled jobs and listeners. That is the blast radius. |
| Is there dead code? | Functions with empty `called_by` that are not endpoints, `@Bean`, `@Scheduled`, listeners, `main`, interface implementations or framework callbacks. Call them **candidates**: reflection, Spring and other frameworks can call code that the bytecode does not show. |
| Where do we log, and what? | `logs: true`, with the message in `constants`. Flag messages or parameters that look like personal data (phone, national ID, email, IBAN, name, free text). |
| Where is state changed? | `fields_written`, and calls to repositories or `save`. |
| Is this AI explanation right? | Check each claimed call, caller and value against the map. Report what matched and what did not. |

Optionally save a short summary to `work/<slug>/dev/dependency-map.md`: the question, the answer with file:line references, one Mermaid flowchart of the chain you traced (built from the map, not from memory), and the candidates to verify.

## What the map does not show

Say this when it matters for the answer:

- **Runtime wiring**: which implementation Spring injects when there are several, AOP proxies, `@Transactional` and `@Async` behaviour, reflection, and calls made by the framework (HTTP to controllers, listeners, schedulers). Endpoints and `@Bean` methods show "called by: nothing" for this reason.
- **Calls through other services**: HTTP clients, queues and databases appear only as library calls (`RestTemplate.exchange`, `KafkaTemplate.send`, `JdbcTemplate.query`).
- **Code that is not compiled**: generated sources not yet built, other modules, scripts and SQL.
- Lambdas and method references are folded into the function that contains them. Record getters, enums and `equals`/`hashCode`/`toString` are hidden to reduce noise.
- **Java only** (and other JVM languages compiled to `.class`, with less readable names).

## Step 4: Self-review and hand over

| Check | Result |
| --- | --- |
| The map was built by the script, not drawn from memory | ✅ |
| Every call or caller you mention has a `File.java:line` | |
| Dead-code findings are called candidates, with the framework caveat | |
| Personal data seen in log messages is reported by location, not copied in full | |
| The repository was cleared before you read the JSON | |

Then tell the developer:

- the answer in two or three lines, and the file to read first;
- one thing to check in the code themselves;
- the next step: `dev-legacy-explain` for the wider picture, `dev-unit-tests` to pin behaviour before changing a function with many callers, or `dev-story-plan` to plan the change.
