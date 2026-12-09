# drex_decide: shared behaviour

Every adapter exposes one tool, `drex_decide`, with the same inputs, request mapping, output and failure rules.

## Inputs (model-visible)

| Field | Type | Notes |
|---|---|---|
| `state` | string | What to decide about. Never truncated. |
| `questions` | object | Question id to question. At least one. |
| `model` | string, optional | Defaults to `DREX_MODEL`, then `drex-latest`. |

A question is one of:
- `{"type":"noul","instructions":"yes/no question"}`
- `{"type":"choice","instructions":"...","criteria":{"option":"what it means", ...}}`
- `{"type":"score","instructions":"...","criteria":["level 0","level 1", ...]}`

## Configuration (environment, never model-visible)

`DREX_API_KEY` (required), `DREX_BASE_URL` (default `https://console.nace.ai`), `DREX_MODEL` (default `drex-latest`).
The request goes to `POST {DREX_BASE_URL}/v1/systemone` with `Authorization: Bearer <key>`.

## Output

Return the complete decoded API response (answers, usage, `model`, `request_id`, `evaluation_time_ms`) as JSON text, unchanged. Add nothing the API did not return, except a one-line summary above the JSON when the host shows a UI summary:
`is_urgent: noul 0.977 | route: choice billing (0.958) | severity: score 2.13 (high)`.
Keep the raw response in the host's structured-details slot if it has one.

## Failures (return an error result; the agent keeps running; never throw out of the tool)

- Validate locally before sending: `questions` non-empty; `choice` has a non-empty `criteria` object; `score` has a non-empty `criteria` array; `state` is a non-empty string. Name the offending path.
- Missing `DREX_API_KEY`: error text names the variable and says nothing else about it. Never echo the key.
- HTTP 401: "Drex rejected the API key". HTTP 422: pass through `error.message`. HTTP 429: honour `Retry-After`, retry at most 2 times, then report. 5xx and network errors: retry at most 2 times with 1 s then 2 s backoff, then report.
- Timeout 60 s per attempt. Cancellation (where the host gives a signal) aborts the in-flight request.
- Send header `X-Nace-Client: <package>/<version>` (`drex-opencode`, `drex-pi`, `drex-oh-my-pi`, `drex-hermes` or `drex-prime-agent`) and a matching `User-Agent`, so the Traffic page counts each agent on its own channel.

## Tests every adapter ships

1. The five fixtures in `shared/fixtures/` (noul, choice, score, mixed, errors) pass through a stub HTTP server unchanged.
2. Local validation rejects each bad input above without a network call.
3. Missing key returns the error result.
4. Retry on 503 then success; 401 does not retry.
5. Cancellation (where supported).

## Evidence

One real call from inside the agent against `drex-latest`, with the transcript or log in `<agent>/evidence/` (key redacted by never printing it; check with grep for `nace_sk_` before committing).

## Decisions made while building the four adapters

- Each question needs a non-empty `instructions`; an unknown `type` is rejected locally. Both errors name the path.
- A host with no error flag on tool results (OpenCode) returns text starting `drex_decide error:` and sets `metadata.error`. A host with a JSON-only result (Hermes) returns `{"error": "..."}`.
- Hosts with no summary slot (Hermes) return the response JSON only, with no summary line.
- A timeout counts as a retryable network error. Other 4xx statuses are reported with the API message and not retried. A 429 `Retry-After` wait is capped (30 s in Oh My Pi and Prime Agent, 60 s in Hermes and OpenCode).
- Score summary label is `legend[round(score)]`, clamped to the legend. The OpenRouter route returns `legend` as an object, the Drex route as an array.
- Cancellation is supported where the host passes a signal (Oh My Pi, OpenCode); Hermes gives handlers none.
