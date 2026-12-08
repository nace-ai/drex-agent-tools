---
name: drex-decide
description: >-
  Ask Nace Drex for a calibrated decision about a piece of text, with probabilities
  and confidence instead of a guess. Use to classify, route, triage or rate something.
  In the Python kernel call await drex_decide(state, questions). It is already loaded,
  so do not import it. state is a plain string. questions is a dict of question id to
  a question object with "type" (noul, choice or score), "instructions", and for
  choice and score a "criteria" (choice: dict of option to meaning; score: list of
  level descriptions). noul is a yes/no question and needs no criteria. The call
  never raises; check for "error" in the result.
---

# drex_decide

Drex answers structured questions about a `state` (the text to decide about) and returns probabilities. Use it for decisions that should be measured, not guessed: urgency, routing, severity, refund or not.

## Call

`drex_decide` is already loaded in the kernel as an async callable. Do not import it. `await drex_decide(...)` and `await drex_decide.run(...)` are the same call; `drex_decide.summarize` is on the same object.

```python
result = await drex_decide(
    state="My payouts have been failing for 3 days and I am losing customers.",
    questions={
        "is_urgent": {"type": "noul", "instructions": "Does this convey urgency?"},
        "route": {"type": "choice", "instructions": "Which team should handle this?",
                  "criteria": {"billing": "Billing or payouts", "tech": "Technical bug", "sales": "Sales inquiry"}},
        "severity": {"type": "score", "instructions": "How severe is the issue?",
                     "criteria": ["low", "medium", "high", "critical"]},
    },
)
```

Arguments:

- `state` (str, required): the text to decide about. A plain string, passed whole; do not shorten it.
- `questions` (dict, required, at least one): question id to question object (not a list of strings). A question is one of:
  - `{"type": "noul", "instructions": "yes/no question"}`
  - `{"type": "choice", "instructions": "...", "criteria": {"option": "what it means", ...}}`
  - `{"type": "score", "instructions": "...", "criteria": ["level 0", "level 1", ...]}`
- `model` (str, optional): defaults to `DREX_MODEL`, then `drex-latest`.

## Result

`result` is the full decoded API response, unchanged: `answers` (one entry per question id), `usage`, `model`, `request_id`, `evaluation_time_ms`.

- `noul`: `answers[id]["noul"]` is the probability of yes.
- `choice`: `answers[id]["choice"]` is the winning option; `probabilities` has all options.
- `score`: `answers[id]["score"]` is a number from 0 to len(criteria)-1 (round it to pick a level); `legend` repeats the criteria.
- `confidence` is on every answer.

`print(drex_decide.summarize(result))` gives a one-line view per question.

## Errors

The call never raises. On failure it returns `{"error": {"type": ..., "message": ...}}` (and `request_id`, `http_status` when the API answered). Always check `"error" in result` before reading `answers`. Fix what the message says and call again; the kernel is unaffected.

- `DREX_API_KEY is not set`: ask the user to export `DREX_API_KEY` in the shell that starts `prime-agent` and start a new session. Never ask them to paste the key into the chat.
- `invalid_request_error`: the request was wrong; `issues` names each bad path (for example `questions.route.criteria`). Fix it and retry.
- `authentication_error`: Drex rejected the API key.
- `rate_limit_error`, `server_error`, `network_error`, `timeout`: already retried up to 2 times; tell the user, or try again later.

Configuration is environment only: `DREX_API_KEY` (required), `DREX_BASE_URL` (default `https://console.nace.ai`), `DREX_MODEL` (default `drex-latest`).
