# drex_decide for Pi

A [Pi](https://github.com/earendil-works/pi) extension that gives the agent a `drex_decide` tool. The agent passes a `state` and typed questions to [Drex](https://www.nace.ai/) and gets a probability for every option back, then uses them in its next step.

## Install

```bash
pi install npm:@nace-ai/drex-pi
export DREX_API_KEY=<your key>
```

Get a key at <https://console.nace.ai>. Start Pi from a shell where `DREX_API_KEY` is set.

To try the extension for one session without installing it, load it from a clone of this repo:

```bash
pi -e /path/to/drex-agent-tools/pi
```

To load it in every session without npm, copy `index.ts` and `drex-client.ts` into `~/.pi/agent/extensions/drex/`. Pi supplies `typebox`, the only import.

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

The tool is marked read-only and not destructive (`annotations`), so a permission extension that confirms risky calls does not have to stop it. It does send `state` to the Drex API.

## Errors

The tool never throws. It returns an error result (`isError: true`) and the agent keeps working.

- A missing `DREX_API_KEY`, an empty `questions` object or a `choice` without `criteria` fail before any request is sent.
- HTTP 401 and 422 are reported once, with the API message for 422.
- HTTP 429, 5xx and network errors are retried twice, honoring `Retry-After`. The timeout is 60 seconds per attempt.
- Cancelling the tool call cancels the request.

Requests carry `X-Nace-Client: drex-pi/<version>`.

## Tests

```bash
bun install
bun test                # 26 tests against a stub server and the shared fixtures
bun live-check.ts       # one live call per fixture, with latency (needs DREX_API_KEY)
```

A full Pi 1.4.0 session, and what else was checked, is in [`evidence/pi-load-and-live.md`](evidence/pi-load-and-live.md).

## Coming from Oh My Pi

This is a port of the [`oh-my-pi/`](../oh-my-pi/) extension. The Drex client is the same file. The differences are Pi's API: the import comes from `@earendil-works/pi-coding-agent`, parameters are a TypeBox schema instead of `pi.zod`, errors return `isError: true`, and the package declares a `pi` manifest for `pi install`.
