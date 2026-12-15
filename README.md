<p align="center">
  <a href="https://nace.ai"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/assets/nace-logo-white.svg"><img src="docs/assets/nace-logo-black.svg" alt="Nace" height="40"></picture></a>
</p>

<h1 align="center">Drex tools for coding agents</h1>

<p align="center"><b>Let your coding agent ask Drex for a decision and get a probability for every option.</b></p>

<p align="center">
  <a href="https://github.com/nace-ai/drex-agent-tools/actions/workflows/ci.yml"><img src="https://github.com/nace-ai/drex-agent-tools/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-blue.svg" alt="Apache-2.0 license"></a>
</p>

`drex_decide` is a tool a coding agent calls in the middle of a task when it needs a judgment: is this urgent, which team owns it, how severe is it. The agent describes the situation as `state` and asks one or more typed questions. [Drex](https://console.nace.ai/docs/drex), Nace's decision models, answers each with a probability for every option, and the agent branches on those numbers instead of guessing.

[Pick your agent](#pick-your-agent) · [How it works](#how-it-works) · [Example](#example) · [Specification](SPEC.md)

## Pick your agent

| Agent | Install | Package | Code | Docs |
|---|---|---|---|---|
| [OpenCode](https://opencode.ai) | `"plugin": ["@nace-ai/drex-opencode"]` in `opencode.json` | [![npm](https://img.shields.io/npm/v/@nace-ai/drex-opencode)](https://www.npmjs.com/package/@nace-ai/drex-opencode) | [drex-opencode](https://github.com/nace-ai/drex-opencode) | [Guide](https://console.nace.ai/docs/integrations/opencode) |
| [Pi](https://github.com/earendil-works/pi) | `pi install npm:@nace-ai/drex-pi` | [![npm](https://img.shields.io/npm/v/@nace-ai/drex-pi)](https://www.npmjs.com/package/@nace-ai/drex-pi) | [drex-pi](https://github.com/nace-ai/drex-pi) | [Guide](https://console.nace.ai/docs/integrations/pi) |
| [Hermes Agent](https://github.com/NousResearch/hermes-agent) | `uvx drex-hermes install` | [![PyPI](https://img.shields.io/pypi/v/drex-hermes)](https://pypi.org/project/drex-hermes/) | [drex-hermes](https://github.com/nace-ai/drex-hermes) | [Guide](https://console.nace.ai/docs/integrations/hermes) |
| [Gemini CLI](https://github.com/google-gemini/gemini-cli) | `gemini extensions install https://github.com/nace-ai/drex-gemini-cli` | [![release](https://img.shields.io/github/v/release/nace-ai/drex-gemini-cli)](https://github.com/nace-ai/drex-gemini-cli/releases) | [drex-gemini-cli](https://github.com/nace-ai/drex-gemini-cli) | [Guide](https://console.nace.ai/docs/integrations/gemini-cli) |
| [Antigravity CLI](https://github.com/google-antigravity/antigravity-cli) | `agy plugin install https://github.com/nace-ai/drex-antigravity` | [![release](https://img.shields.io/github/v/release/nace-ai/drex-antigravity)](https://github.com/nace-ai/drex-antigravity/releases) | [drex-antigravity](https://github.com/nace-ai/drex-antigravity) | [Guide](https://console.nace.ai/docs/integrations/antigravity) |
| [Factory Droid](https://factory.ai) | `droid plugin marketplace add nace-ai/drex-droid`, then `droid plugin install drex@drex-droid` | [![release](https://img.shields.io/github/v/release/nace-ai/drex-droid)](https://github.com/nace-ai/drex-droid/releases) | [drex-droid](https://github.com/nace-ai/drex-droid) | [Guide](https://console.nace.ai/docs/integrations/droid) |
| [Goose](https://github.com/aaif-goose/goose) | add the extension `npx -y @nace-ai/drex-goose` | [![npm](https://img.shields.io/npm/v/@nace-ai/drex-goose)](https://www.npmjs.com/package/@nace-ai/drex-goose) | [drex-goose](https://github.com/nace-ai/drex-goose) | [Guide](https://console.nace.ai/docs/integrations/goose) |
| [Freehand](https://github.com/microsoft/FreeHand) | `uvx drex-freehand install` | [![PyPI](https://img.shields.io/pypi/v/drex-freehand)](https://pypi.org/project/drex-freehand/) | [drex-freehand](https://github.com/nace-ai/drex-freehand) | [Guide](https://console.nace.ai/docs/integrations/freehand) |
| [Prime Agent](https://github.com/PrimeIntellect-ai/prime-agent) | `uvx drex-prime-agent install` | [![PyPI](https://img.shields.io/pypi/v/drex-prime-agent)](https://pypi.org/project/drex-prime-agent/) | [`prime-agent/`](prime-agent/) | [README](prime-agent/README.md) |
| [Oh My Pi](https://github.com/can1357/oh-my-pi) | built in: set its `judge` model role to Drex | none | upstream | [Guide](https://console.nace.ai/docs/integrations/oh-my-pi) |

For Claude Code, see the [Drex command gate](https://console.nace.ai/docs/integrations/claude-code-command-gate) and the skill in [nace-ai/drex-agent-skills](https://github.com/nace-ai/drex-agent-skills).

## Configure

Every tool reads its settings from the environment of the shell that starts the agent. The model never sees the key.

```sh
export DREX_API_KEY=...                        # required, from https://console.nace.ai
export DREX_MODEL=drex-latest                  # optional, this is the default
export DREX_BASE_URL=https://console.nace.ai   # optional, this is the default
```

## How it works

The agent calls `drex_decide` with a `state` and named questions. Each question has one of three types:

| Type | Asks | Drex returns |
|---|---|---|
| `noul` | a yes/no question | the probability of yes |
| `choice` | pick one of named options | a probability for each option |
| `score` | a level on an ordered scale | a probability for each level and the expected score |

The tool sends one `POST /v1/systemone` request and hands the full response back to the agent unchanged. Every tool behaves the same way, as set out in [SPEC.md](SPEC.md):

- It checks the input before sending, so a malformed question fails fast with the path that is wrong and costs nothing.
- It never throws. A failure comes back as an error result and the agent keeps running.
- It retries rate limits (honouring `Retry-After`), server errors and network errors twice, and gives up on each attempt after 60 seconds.
- It never echoes the API key.

## Example

From a real Hermes Agent run. The agent got a support ticket, "My payouts have been failing for 3 days and I am losing customers.", and made one `drex_decide` call with three questions:

```json
{
  "state": "My payouts have been failing for 3 days and I am losing customers.",
  "questions": {
    "is_urgent": { "type": "noul", "instructions": "Does this convey urgency?" },
    "route": {
      "type": "choice",
      "instructions": "Which team should handle this?",
      "criteria": { "billing": "Billing or payouts", "tech": "Technical bug", "sales": "Sales inquiry" }
    },
    "severity": {
      "type": "score",
      "instructions": "How severe is the issue?",
      "criteria": ["low", "medium", "high", "critical"]
    }
  }
}
```

Drex returned `is_urgent` 0.989, `route` billing (0.967) and `severity` 2.13 on the four-level scale (high). The agent wrote its triage note from those numbers:

```text
Route to Billing (route: billing). Page on-call (is_urgent: 0.98875, severity: 2.1278).
```

## What's in this repository

- [`SPEC.md`](SPEC.md): the behavior every `drex_decide` tool shares: inputs, request, output, failures and the tests each one ships.
- [`shared/fixtures/`](shared/fixtures/): real API requests and responses that every tool's tests replay.
- [`prime-agent/`](prime-agent/): the Prime Agent skill, its installer (published to PyPI as `drex-prime-agent`), its tests and transcripts of real sessions.

The OpenCode, Pi, Hermes, Gemini CLI, Antigravity, Droid, Goose and Freehand tools are developed and released from their own repositories, linked above.

## Development

```sh
git clone https://github.com/nace-ai/drex-agent-tools.git
cd drex-agent-tools/prime-agent
python3 -m unittest discover -s tests -v
```

The tests replay the shared fixtures against a local stub server. They need no network and no key.

## Support and contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Report bugs through [GitHub Issues](https://github.com/nace-ai/drex-agent-tools/issues) in the repository of the tool you use, with the agent and tool versions and a small example. Remove keys and private data from reports.

## License and trademarks

[Apache-2.0](LICENSE). Nace artwork belongs to Nace AI. The software license does not grant trademark rights.

These tools are maintained by Nace AI. Names of the agents describe compatibility, not sponsorship or endorsement by their owners.
