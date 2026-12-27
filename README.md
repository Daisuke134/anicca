<!-- startup-context-version: 2026-10-20.1 -->
<!-- startup-context-digest: cbcf7c4e74781a0f459aa6811e755b0e56959a34e3a610b6b277d15384a0564a -->
# Anicca

**Anicca** is a Buddhist company. Our mission is to ease the suffering that comes from clinging. We make an iPhone app for practicing letting go.

We share our product code, research, and evaluations here. Credentials, raw operations records, and customer data stay private.

**Work with Anicca** — [Compare two messages in simulation and plan an optional, consent-based test](https://aniccaai.com/enterprise?utm_source=github&utm_medium=referral&utm_campaign=paid_services&utm_content=readme_en#simulation-diagnostic). [Compare your current AI with two alternatives](https://aniccaai.com/managerbench?utm_source=github&utm_medium=referral&utm_campaign=paid_services&utm_content=readme_en#compare). For an ontology quote, use the same contact and tell us which event you want to link to which outcome. Please leave personal and confidential data out of your inquiry.

- **[Anicca for iPhone](https://apps.apple.com/us/app/id6755129214)** — Ask Anicca a question about what’s on your mind and explore Buddhist teachings. [Browse the iOS code](apps/mobile/anicca-ios/).
- **Research** — [Manager](https://huggingface.co/anicca-agent/manager-v0) is a research model for predicting how people respond to messages. [ManagerBench](benchmarks/managerbench/README.md) compares model predictions with observed responses.

**Start here**: [START-HERE.md](START-HERE.md) · Research: [aniccaai.com/blog](https://aniccaai.com/blog) · Live company numbers: [aniccaai.com/open](https://aniccaai.com/open) · License: MIT ([LICENSE](LICENSE))

---

## Life Manager

Life Manager is a project for automating work. The installation steps below cover the local Mac edition. Life Manager Cloud development is part of the Anicca mobile app project. We use Maritime for simulation.

[日本語](README.ja.md) · [Local setup guide](docs/getting-started.md) · [Agent catalog](docs/agents.md)

## Examples of work

| Business | Revenue model |
|---|---|
| Contract work | Paid projects on Coconala, Lancers, CrowdWorks, and Mercor. |
| Mobile apps | App sales and subscriptions. |
| Affiliate & CPA | Referral commissions and campaigns paid per customer action. |
| Writing | Paid articles, newsletters, and commissioned writing. |
| Digital products | Prompts, eBooks, and LINE stickers. |
| AI services | Paid AI skills, subscriptions, and APIs. |
| Investing | Configured stock-trading strategies. |

## Local edition requirements

- **ChatGPT Plus or higher.** Sign in with ChatGPT; no separate OpenAI API key is required.
- **A Mac that stays awake**, internet access, and at least 12 GiB of free disk space. A Mac mini works well for always-on use.

Each business needs its service accounts; some services may cost extra.

## Install the local edition

Run this in Terminal:

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Daisuke134/life-manager/main/scripts/bootstrap.sh)" life-manager local
```

Sign in with your ChatGPT account through the official Codex login flow. Then follow the setup guide to connect accounts for the businesses you choose. Docker is not required.

See the [setup guide](docs/getting-started.md) for installation, keeping your Mac awake, and checking agent status.

- [Report an issue](https://github.com/Daisuke134/life-manager/issues)
- **License:** [MIT](LICENSE)
