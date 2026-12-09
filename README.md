# drex-agent-tools

Tools that let a coding agent ask [Drex](https://www.nace.ai/) for a decision in the middle of a task. The agent sends a `state` (the situation) and typed questions, and Drex answers with a probability for every option: yes/no (`noul`), pick one (`choice`) or a score on ordered levels (`score`). The agent then branches on those numbers instead of guessing.

This is the development repo. Each published tool is released from its own public repo:

| Agent | Install | Public repo | Source here |
|---|---|---|---|
| [OpenCode](https://opencode.ai) | `"plugin": ["@nace-ai/drex-opencode"]` in `opencode.json` | [nace-ai/drex-opencode](https://github.com/nace-ai/drex-opencode) | [`opencode/`](opencode/) |
| [Pi](https://github.com/earendil-works/pi) | `pi install npm:@nace-ai/drex-pi` | [nace-ai/drex-pi](https://github.com/nace-ai/drex-pi) | [`pi/`](pi/) |
| [Hermes Agent](https://github.com/NousResearch/hermes-agent) | `uvx drex-hermes install` | [nace-ai/drex-hermes](https://github.com/nace-ai/drex-hermes) | [`hermes/`](hermes/) |
| Prime Agent | copy [`prime-agent/drex-decide`](prime-agent/drex-decide/) into `~/.prime/agent/skills/` | not published | [`prime-agent/`](prime-agent/) |

[`oh-my-pi/`](oh-my-pi/) is archived: Oh My Pi has Drex built in as its judge model, and the Pi adapter replaces it.

A change here reaches users only when it is copied to the public repo and released there, with the version bumped in both places.

Each folder has the full install steps, usage and tests. Every tool reads `DREX_API_KEY` from the environment; get a key at <https://console.nace.ai>. `DREX_BASE_URL` (default `https://console.nace.ai`) and `DREX_MODEL` (default `drex-latest`) are optional.

## Example

From a real Hermes run. The agent got a support ticket, "My payouts have been failing for 3 days and I am losing customers.", and made one `drex_decide` call with three questions. Drex returned `is_urgent` 0.989, `route` billing (0.967) and `severity` 2.13 on a four-level scale (high). The agent wrote its triage note from those numbers:

```text
Route to Billing (route: billing). Page on-call (is_urgent: 0.98875, severity: 2.1278).
```

The transcript is in [`hermes/evidence/`](hermes/evidence/). Each folder has a real run like it.

## Shared behavior

[`SPEC.md`](SPEC.md) defines the tool's inputs, output and failure behavior, and [`shared/fixtures/`](shared/fixtures/) holds real API requests and responses that every tool's tests replay. Every tool validates input before sending a request, never throws, and retries 429, 5xx and network errors twice.

## Tested with

macOS, against the live Drex API:

- Pi 1.4.0 with Claude Haiku 4.5 through OpenRouter (see [`pi/evidence/`](pi/evidence/))
- Oh My Pi 18.20.2 with Bun 1.4.4
- Hermes Agent 0.23.0
- OpenCode 1.18.34
- Prime Agent 0.10.3

## License

[Apache-2.0](LICENSE)
