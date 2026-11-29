# dev-dependency-map: install and use

A skill for **Claude Code** (and GitHub Copilot agent mode, which reads the same `.claude/skills/` folder). It builds an exact, function-level dependency map of a Java project from the compiled classes, opens it as an interactive page, and lets the AI answer questions from it: who calls this, what does this endpoint touch, what is dead, where do we log personal data.

**Needs:** a JDK 17+ (for `javap`) and Python 3.9+. No other installs; the page works offline. The tool sends nothing anywhere.

## Install

| For | Do this |
| --- | --- |
| **One project, the whole team** | Copy this folder into the project as `.claude/skills/dev-dependency-map/` and commit it. Everyone who clones the repo has it. |
| **Just you, every project** | Copy this folder to `~/.claude/skills/dev-dependency-map/` (Windows: `%USERPROFILE%\.claude\skills\dev-dependency-map\`). |
| From the zip | Unzip `dev-dependency-map.zip` into one of the two places above. |

Restart Claude Code after installing. Check with `/skills` (or type `/dev-dependency-map`).

## Use

In Claude Code, in a Java project:

- `/dev-dependency-map`, or just ask: *"Show me the dependency map for this project"*, *"Who calls OrderService.cancel?"*, *"What does POST /v1/orders touch?"*, *"Which functions are never called, and which write logs?"*

Without AI, from any terminal:

```bash
./mvnw -q compile        # or: mvn -q compile / ./gradlew classes
python3 ~/.claude/skills/dev-dependency-map/scripts/callgraph.py --classes target/classes
open target/callgraph.html          # Windows: start target\callgraph.html
```

Add `--json target/callgraph.json` for the machine-readable version, `--package com.example.orders` to focus on one package, and `#Class.method` to the page URL to open with a function selected.

## Data rules

Running the script on code you are allowed to have is fine: it reads `.class` files on your laptop and sends nothing. **Letting the AI read the map or the code is AI use**: only for repositories that are green or amber with the client's approval recorded.

## Limits

The map shows calls in the compiled code. It does not show Spring's runtime wiring (which implementation is injected, proxies, framework calls into controllers and listeners), reflection, or calls to other services (these appear as library calls such as `RestTemplate.exchange`). Dead-code results are candidates to check, not facts.
