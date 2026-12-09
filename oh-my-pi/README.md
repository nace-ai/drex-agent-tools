# drex_decide for Oh My Pi (archived)

> [!NOTE]
> Archived on 9 Dec 2026 and never published. Oh My Pi has Drex built in as its `judge` model role (see [Oh My Pi](https://console.nace.ai/docs/integrations/oh-my-pi) in the Drex docs), and the Pi coding agent's adapter is [`pi/`](../pi/), released as `@nace-ai/drex-pi`. The code stays here for reference and is not maintained.

An [Oh My Pi](https://github.com/can1357/oh-my-pi) extension that gives the agent a `drex_decide` tool. The agent passes a `state` and typed questions to [Drex](https://www.nace.ai/) and gets a probability for every option back, then uses them in its next step.

## Install

```bash
omp plugin install drex-oh-my-pi
export DREX_API_KEY=<your key>
```

To try the extension without installing it, load the file from a clone of this repo:

```bash
omp -e /path/to/drex-agent-tools/oh-my-pi/index.ts
```

To load it from a plain folder in every session, copy `index.ts` and `drex-client.ts` into `~/.omp/agent/extensions/drex/`.

Optional settings: `DREX_BASE_URL` (default `https://console.nace.ai`) and `DREX_MODEL` (default `drex-latest`).

## Usage

The tool takes a `state`, a `questions` object and an optional `model`. There are three question types:

| Type | Fields | Result |
|---|---|---|
| `noul` | `instructions` | Probability of yes |
| `choice` | `instructions`, `criteria` (option to meaning) | Chosen option and a probability per option |
| `score` | `instructions`, `criteria` (ordered levels) | Expected level and a probability per level |

Several questions can share one `state`. The tool returns a one-line summary followed by the full API response as JSON. The same response is in the tool's `details`.

Example prompt:

```text
A customer wrote: "My payouts have been failing for 3 days." Ask Drex whether it is urgent and
which team (billing, tech, sales) should handle it, then write the team to routed.txt.
```

A real run of that prompt is in [`evidence/success.md`](evidence/success.md). A run from the packaged plugin is in [`evidence/npm-plugin-run.md`](evidence/npm-plugin-run.md).

## Errors

The tool never throws. It returns an error result and the agent keeps working.

- A missing `DREX_API_KEY`, an empty `questions` object or a `choice` without `criteria` fail before any request is sent.
- HTTP 401 and 422 are reported once, with the API message for 422.
- HTTP 429, 5xx and network errors are retried twice, honoring `Retry-After`. The timeout is 60 seconds per attempt.
- Cancelling the tool call cancels the request.

## Tests

```bash
bun test                # 20 tests against a stub server and the shared fixtures
bun live-check.ts       # one live call per fixture, with latency
```

Tested with Oh My Pi 18.20.2 and Bun 1.4.4.
