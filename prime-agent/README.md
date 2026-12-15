# drex_decide for Prime Agent

Your Prime Agent can ask Drex to make a decision: yes/no, pick one option, or score on a scale. The answer comes back with probabilities, and the agent uses it in its next step.

Tested with Prime Agent 0.10.8 on macOS (Apple silicon).

## Install

1. Install Prime Agent: `curl -fsSL https://app.primeintellect.ai/prime-agent/install.sh | sh`
2. Install the skill into your user skills folder, `~/.prime/agent/skills/drex-decide` (or under `$PRIME_AGENT_CODING_AGENT_DIR` when you set it):

```bash
uvx drex-prime-agent install
```

   Without [uv](https://docs.astral.sh/uv/): `pipx run drex-prime-agent install`. From a checkout of this repository: `cp -R drex-decide ~/.prime/agent/skills/`.

3. Export your Drex key in the shell that starts Prime Agent, then start a new session. Get a key by signing in at https://console.nace.ai/dashboard and creating one under **API Keys**.

```bash
export DREX_API_KEY=...   # your Drex key
prime-agent
```

Prime Agent installs the skill into its Python kernel when a new session starts. Check that it was found with `prime-agent skills`: the `drex-decide` line should say `active`.

To update, run `uvx drex-prime-agent@latest install --force`. Without `--force` the installer leaves a skill folder that differs from its own version alone.

Two places make Prime Agent load only the skill's instructions and not its Python, and `prime-agent skills` then says `active as markdown (project Python code is not loaded)`:

- a project's `.prime/agent/skills/`: keep the skill in the user folder;
- your home folder as the working directory, where the user folder is also the project's: start Prime Agent in a project folder.

## Configure

Environment variables only. The key is never part of the tool call.

| Variable | Default | Meaning |
|---|---|---|
| `DREX_API_KEY` | none (required) | Your Drex API key |
| `DREX_BASE_URL` | `https://console.nace.ai` | API address |
| `DREX_MODEL` | `drex-latest` | Model, unless the call passes one |

## Use

Ask the agent in plain words, for example "route this ticket with Drex". It calls this from its Python kernel:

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
print(drex_decide.summarize(result))
# is_urgent: noul 0.977 | route: choice billing (0.958) | severity: score 2.13 (high)
```

`result` is the full Drex response, unchanged: `answers`, `usage`, `model`, `request_id`, `evaluation_time_ms`.

## When something goes wrong

The call never raises, so the kernel keeps running. A failure comes back as `{"error": {"type": ..., "message": ...}}`, and the agent checks `"error" in result`.

| Problem | What comes back |
|---|---|
| Bad request (empty question list, `choice` without options, empty text) | `invalid_request_error` naming each bad path, such as `questions.route.criteria`. No network call is made. |
| No `DREX_API_KEY` | `configuration_error` naming the variable. |
| Wrong key (HTTP 401) | `authentication_error`: Drex rejected the API key. No retry. |
| Drex refuses the request (HTTP 422) | `invalid_request_error` with Drex's own message. No retry. |
| Rate limit (429), server error (5xx), network failure, timeout | Retried up to 2 times (waits `Retry-After` for 429, otherwise 1 s then 2 s), then the error is returned with `attempts`. |

Each attempt times out after 60 seconds, so a stalled server gives an answer after about 3 minutes. Cancelling the call closes the connection. There is no proxy support.

## Tests

```bash
cd prime-agent && python3 -m unittest discover -s tests -v
```

They cover the installer and the five shared fixtures, local validation, a missing key, retries, timeouts and cancellation against a stub server. They need no network and no key.

`evidence/` holds transcripts from real sessions: the agent finds the skill, calls Drex, and writes a routing file from the answer.

## Release

The installer is published to PyPI as [`drex-prime-agent`](https://pypi.org/project/drex-prime-agent/) by trusted publishing, so no token is stored.

1. Bump `version` in both `pyproject.toml` and `drex-decide/pyproject.toml`, and `CLIENT` in `drex-decide/src/drex_decide/__init__.py`. The tests check that the three match.
2. Merge to `main`, then create a GitHub release tagged `drex-prime-agent-v<version>`. `.github/workflows/publish-prime-agent.yml` checks the tag, runs the tests, builds and publishes.
