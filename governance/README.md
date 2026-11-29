# Data rules for AI tools (short version)

| Class | What it covers | AI use |
| --- | --- | --- |
| 🟢 **Green** | Internal, public, open-source or synthetic material. **This repository is green.** | Copilot and Claude Code with standard settings |
| 🟡 **Amber** | Client material without personal data, where the contract and the client allow processing outside the country | Approved tools only, client approval recorded, text masked with Presidio first |
| 🔴 **Red** | Personal data (national IDs, phone numbers, IBANs, customer records), credentials, production logs and databases, classified data | **No cloud AI** |

Before you open a repository with an AI tool:

1. It is green, or amber with the client's approval recorded.
2. No `.env` with real values, keys, certificates, dumps or production logs in the folder. Copilot content exclusion is **not** honoured in agent mode, so a clean repository is the only protection.
3. Fixtures and examples use synthetic data only.

Not sure? Treat it as the higher class and ask your delivery manager. Masking guide: [ai-data-safety-lab](https://github.com/sudoalgorithm/ai-data-safety-lab).
