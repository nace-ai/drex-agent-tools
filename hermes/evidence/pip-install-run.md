# Pip-route proof: drex-hermes 0.1.0 in a real `hermes chat` run

Date: 15 Nov 2026. Hermes Agent v0.23.0+667.g8b21635 (2026.9.24). Temp `HERMES_HOME`, real `~/.hermes` untouched.

## What was installed

Wheel built with `uv build` from `hermes/`: `drex_hermes-0.1.0-py3-none-any.whl` (and the sdist). It was installed into the Python environment of the temp Hermes home, with no plugin directory in `$HERMES_HOME/plugins/`:

```text
uv pip install --python <temp-home hermes env>/bin/python drex_hermes-0.1.0-py3-none-any.whl
 + drex-hermes==0.1.0
```

Entry point seen by Python: `[('drex-decide', 'drex_hermes:register')]`

`hermes plugins list` row (source column is `entrypoint`, not `user`):

```text
│ drex-decide │ enabled │ 0.1.0 │ Hermes Agent │ entrypoint │
```

Register check from inside that environment (the bundled skill ships as package data):

```text
tool drex_decide drex
skill drex-decide True True
```

## The run

`hermes chat --max-turns 6 --query-file prompt.txt` with the model `google/gemma-4-31B-it` driving the agent. The prompt:

> You are triaging a support ticket. Ticket text: "Our checkout page returns a 500 error for every customer and nobody can pay." Use the drex_decide tool exactly once, with two questions in one call: a noul question "Does this convey urgency?" (id is_urgent), and a score question "How severe is the incident?" (id severity; levels low, medium, high, critical). Then, using the numbers Drex returned, write a two-line note: whether to page on-call, and the severity level, quoting the Drex values you relied on.

The agent's own `tool_call` for `drex_decide`:

```json
{
 "calls": [
  {
   "arguments": {
    "questions": {
     "is_urgent": {
      "instructions": "Does this convey urgency?",
      "type": "noul"
     },
     "severity": {
      "criteria": [
       "low",
       "medium",
       "high",
       "critical"
      ],
      "instructions": "How severe is the incident?",
      "type": "score"
     }
    },
    "state": "Our checkout page returns a 500 error for every customer and nobody can pay."
   },
   "name": "drex_decide"
  }
 ]
}
```

The tool result (live Drex, unchanged JSON):

```json
{
 "model": "drex-max-v1.1",
 "answers": {
  "is_urgent": {
   "type": "noul",
   "noul": 0.9770824672615676,
   "confidence": 0.9770824672615676
  },
  "severity": {
   "type": "score",
   "score": 2.952687598746322,
   "legend": [
    "low",
    "medium",
    "high",
    "critical"
   ],
   "probabilities": {
    "0": 0.003024561817726776,
    "1": 0.005568580704335504,
    "2": 0.02710155439182677,
    "3": 0.964305303086111
   },
   "confidence": 0.9526875987463219
  }
 },
 "usage": {
  "input_tokens": 132,
  "output_tokens": 217
 },
 "evaluation_time_ms": 200.2,
 "request_id": "req_3da7869fd80ec924395dbd7fce6e2cb1"
}
```

The agent's final answer, written from those numbers:

> Page on-call (is_urgent: 0.977)
Severity: critical (severity: 2.953)

## Hermes chat output

```text
Query: You are triaging a support ticket. Ticket text: "Our checkout page 
returns a 500 error for every customer and nobody can pay."
Use the drex_decide tool exactly once, with two questions in one call: a noul 
question "Does this convey urgency?" (id is_urgent), and a score question "How 
severe is the incident?" (id severity; levels low, medium, high, critical). 
Then, using the numbers Drex returned, write a two-line note: whether to page 
on-call, and the severity level, quoting the Drex values you relied on.


────────────────────────────────────────
The user wants me to triage a support ticket.
Ticket text: "Our checkout page returns a 500 error for every customer and nobody
 can pay."

Steps:
1. Use `drex_decide` once.
2. Ask two questions in that call:
    - A noul (binary/yes-no) question: "Does this convey urgency?" (id `is_urgent
`)
    - A score question: "How severe is the incident?" (id `severity`; levels: low
, medium, high, critical)
3. Based on the response, write a two-line note:
    - Line 1: Whether to page on-call.
    - Line 2: The severity level.
    - Quote the specific Drex values used.

First, I need to find the `drex_decide` tool. It's in the deferred tool catalog. I
'll use `tool_search` to find it, `tool_describe` to get the schema, and then `tool
_call` to invoke it. Actually, `drex_decide` is listed in the `tool_search` description
 as a deferred tool.

Wait, the prompt says "Use the drex_decide tool exactly once". I should first get
 the schema for `drex_decide` since it's not in my primary tool list.
∴ Thought for 10s
────────────────────────────────────────

📖 Reading tool details · 1 tool

────────────────────────────────────────
Now I have the schema.
- `state`: "Our checkout page returns a 500 error for every customer and nobody can
 pay."
- `questions`:
    - `is_urgent`: `{"type": "noul", "instructions": "Does this convey urgency?"}`

    - `severity`: `{"type": "score", "instructions": "How severe is the incident?",
 "criteria": ["low", "medium", "high", "critical"]}`

I will call `tool_call` with these parameters.
∴ Thought for 3s
────────────────────────────────────────

⚡ Drex_decide  0.8s

────────────────────────────────────────
Drex returned:
- `is_urgent`: `noul` = 0.977... (which is very high, effectively "Yes").
- `severity`: `score` = 2.952... (indices are 0: low, 1: medium, 2: high, 3: criti
cal). 2.95 is very close to 3, which is "critical".

The user wants a two-line note:
Line 1: Whether to page on-call.
Line 2: Severity level.
Quote the Drex values.

Line 1: Page on-call (is_urgent: 0.977).
Line 2: Severity: critical (severity: 2.953).
∴ Thought for 11s
────────────────────────────────────────

────────────────────────────────────────
☤ Hermes
Page on-call (is_urgent: 0.977)Severity: critical (severity: 2.953)
────────────────────────────────────────

Resume this session with:
  hermes --resume local-c77cf63ecbf09434b9587ef2599e93cd6065002ef124fdba870a00f6dced814d
  hermes -c "Triage checkout page 500 error"

Session:        local-c77cf63ecbf09434b9587ef2599e93cd6065002ef124fdba870a00f6dced814d
Title:          Triage checkout page 500 error
Duration:       46s
Messages:       6 (1 user, 4 tool calls)
```
