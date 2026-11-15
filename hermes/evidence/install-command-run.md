# `drex-hermes install` proof: uvx, enable, real Hermes run

Date: 15 Nov 2026. Hermes Agent v0.23.0+667.g8b21635 (2026.9.24). Temp `HERMES_HOME`; the real `~/.hermes` was not touched (no `drex` plugin directory or config entry there afterwards).

The package was run straight from the built wheel (`uvx --from <wheel>`), with no copy of `drex-hermes` in the Hermes environment. This is the route for a managed Hermes install.

## Install and enable

```text
$ ls $HERMES_HOME/plugins   # before (no drex plugin)

$ hermes plugins list --plain | grep drex   # before
(none)

$ uvx --from drex_hermes-0.1.0-py3-none-any.whl drex-hermes install --hermes-home $HERMES_HOME
✓ Plugin drex-decide enabled.
Gateway reloaded plugins — deferred: tools (next session).
Installed the drex-decide plugin to /tmp/hermes-drex-home.gZKs/plugins/drex-decide
Running: HERMES_HOME=/tmp/hermes-drex-home.gZKs hermes plugins enable drex-decide

Set your Drex key (get one at https://console.nace.ai). Either export it in your shell:
  export DREX_API_KEY=<your key>
or add the line DREX_API_KEY=<your key> to /tmp/hermes-drex-home.gZKs/.env. Restart Hermes afterwards.

$ hermes plugins list --plain | grep drex   # after
enabled      user     0.1.0    drex-decide

$ ls -R $HERMES_HOME/plugins/drex-decide (without caches)
__init__.py
plugin.yaml
skills
__init__.cpython-314.pyc
./skills:
drex-decide
./skills/drex-decide:
SKILL.md
```

## Real `hermes chat` run

Agent model: `google/gemma-4-31B-it`. Prompt:

> A customer writes: "The deploy failed on the migration step with a timeout and our staging database is half migrated."
> Use the drex_decide tool exactly once with two questions in one call: a choice question "What should the agent do next?" (id next; options retry = Retry the migration, rollback = Roll back the deploy, escalate = Ask a human) and a noul question "Is customer data at risk?" (id data_risk). Then, using the numbers Drex returned, write a two-line recommendation: the action to take, and whether to alert the data team, quoting the Drex values you relied on.

The agent's own `tool_call`:

```json
{
 "calls": [
  {
   "arguments": {
    "questions": {
     "data_risk": {
      "instructions": "Is customer data at risk?",
      "type": "noul"
     },
     "next": {
      "criteria": {
       "escalate": "Ask a human",
       "retry": "Retry the migration",
       "rollback": "Roll back the deploy"
      },
      "instructions": "What should the agent do next?",
      "type": "choice"
     }
    },
    "state": "The deploy failed on the migration step with a timeout and our staging database is half migrated."
   },
   "name": "drex_decide"
  }
 ]
}
```

Live Drex result, unchanged JSON:

```json
{
 "model": "drex-max-v1.1",
 "answers": {
  "data_risk": {
   "type": "noul",
   "noul": 0.12032390296217871,
   "confidence": 0.879676097038
  },
  "next": {
   "type": "choice",
   "choice": "escalate",
   "confidence": 0.7828168988490187,
   "probabilities": {
    "escalate": 0.8552112658993459,
    "retry": 0.01674044706616967,
    "rollback": 0.12804828703448443
   }
  }
 },
 "usage": {
  "input_tokens": 143,
  "output_tokens": 152
 },
 "evaluation_time_ms": 180.3,
 "request_id": "req_414399e7a0cd5d72766de0f8ba7c55df"
}
```

Agent's final answer, written from those numbers:

> Action: Escalate to a human (next: escalate=0.855).
Alert data team: No, risk is low (data_risk=0.120).

## No double registration

With the wheel installed in the Hermes environment (so the `hermes_agent.plugins` entry point exists) and the directory plugin installed by `drex-hermes install`, Hermes loaded the plugin once, from the directory. The directory copy (source `user`) wins over the entry point because both use the key `drex-decide`. Output of a discovery run inside that environment:

```text
loaded drex plugins: [('drex-decide', 'user')]
drex_decide registered: True
names containing drex_decide in registry: 1
Parsed manifest: key=drex-decide name=drex-decide kind=standalone source=user ...
Plugin drex-decide registered tool: drex_decide
Plugin drex-decide registered skill: drex-decide:drex-decide
```

`hermes plugins list --plain` showed one row for it: `enabled      user     0.1.0    drex-decide`.

## Hermes chat output

```text
Query: A customer writes: "The deploy failed on the migration step with a 
timeout and our staging database is half migrated."
Use the drex_decide tool exactly once with two questions in one call: a choice 
question "What should the agent do next?" (id next; options retry = Retry the 
migration, rollback = Roll back the deploy, escalate = Ask a human) and a noul 
question "Is customer data at risk?" (id data_risk). Then, using the numbers 
Drex returned, write a two-line recommendation: the action to take, and whether 
to alert the data team, quoting the Drex values you relied on.


────────────────────────────────────────
The user wants to use the `drex_decide` tool to handle a customer complaint about
 a failed deploy and half-migrated staging database.
I need to call `drex_decide` once with two specific questions:
1. A choice question: "What should the agent do next?" (`id: next`, options: `retry
`, `rollback`, `escalate`).
2. A noul (no/unknown/likely) question: "Is customer data at risk?" (`id: data_risk
`).

After getting the response from Drex, I need to write a two-line recommendation based
 on the numbers returned.

Plan:
1. Use `tool_search` to find `drex_decide` (though it's already listed in the prompt
 as a deferred tool).
2. Use `tool_describe` to get the schema for `drex_decide`.
3. Use `tool_call` to invoke `drex_decide` with the requested questions.
4. Process the response and write the final two-line recommendation.
∴ Thought for 8s
────────────────────────────────────────

📖 Reading tool details · 1 tool

────────────────────────────────────────
I have the schema for `drex_decide`. Now I will make the call with the specified questions
.
State: "The deploy failed on the migration step with a timeout and our staging database
 is half migrated."
Questions:
- `next`: type `choice`, instructions "What should the agent do next?", criteria `
{"retry": "Retry the migration", "rollback": "Roll back the deploy", "escalate": "
Ask a human"}`
- `data_risk`: type `noul`, instructions "Is customer data at risk?"
∴ Thought for 3s
────────────────────────────────────────

⚡ Drex_decide  0.7s

────────────────────────────────────────
Drex results:
- `next`: "escalate" (probability 0.855)
- `data_risk`: 0.120 (NOUL, likely "no" as it's low)

Recommendation:
1. Action: Escalate to a human (Drex next: escalate=0.855).
2. Alert data team: No need to alert data team as risk is low (Drex data_risk=0.1
20).
∴ Thought for 4s
────────────────────────────────────────

────────────────────────────────────────
☤ Hermes
Action: Escalate to a human (next: escalate=0.855).Alert data team: No, risk is low (data_risk=0.120).
────────────────────────────────────────

Resume this session with:
  hermes --resume local-0b770bc00aa6269495bd92a198b874dab0a9903f0d251bfcca72ffcb5533a43e
  hermes -c "Handle failed migration with drex_decide"

Session:        local-0b770bc00aa6269495bd92a198b874dab0a9903f0d251bfcca72ffcb5533a43e
Title:          Handle failed migration with drex_decide
Duration:       35s
Messages:       6 (1 user, 4 tool calls)
```
