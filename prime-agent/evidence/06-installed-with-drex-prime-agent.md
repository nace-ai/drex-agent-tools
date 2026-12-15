<!-- Prime Agent 0.10.8 in a clean scratch HOME on macOS. Skill installed by `drex-prime-agent install` from the built 0.1.0 wheel; model anthropic/claude-haiku-5.5 through OpenRouter; live Drex. Run as `prime-agent -p` from a project folder. -->

# Installed with drex-prime-agent, Prime Agent 0.10.8

## install

```
$ uvx --from drex_prime_agent-0.1.0-py3-none-any.whl drex-prime-agent install
Installed the drex-decide skill to ~/.prime/agent/skills/drex-decide

Export your Drex key in the shell that starts Prime Agent (create one at https://console.nace.ai/dashboard,
under API Keys), then start a new session:
  export DREX_API_KEY=<your key>
  prime-agent
Check that Prime Agent found it: prime-agent skills | grep -A1 "^drex-decide"

$ prime-agent skills | grep -A1 '^drex-decide'
drex-decide  active
    ~/.prime/agent/skills/drex-decide/SKILL.md
```

At session start Prime Agent builds the skill into its kernel:

```
   Building drex-decide @ file://~/.prime/agent/skills/drex-decide
      Built drex-decide @ file://~/.prime/agent/skills/drex-decide
 + drex-decide==0.1.0 (from file://~/.prime/agent/skills/drex-decide)
```

## user

A support ticket just arrived: "My payouts have been failing for 3 days and I am losing customers." Use Drex to decide: is it urgent (yes/no), which team should handle it (billing, tech or sales), and how severe it is (low, medium, high, critical). Then write ticket-routing.json in the current directory with the team, the severity level, and a one-line next action chosen from the Drex result. Report the request_id from the response.

## assistant (final answer)

The ticket is urgent, goes to billing, and is critical. I wrote the result to `ticket-routing.json` in the current directory.

**Drex result, request_id `req_a89aaeab293d7fc2b270025efb8b1264`:**
- **Urgent:** yes. The probability of yes is 0.995.
- **Team:** billing, with 0.906 probability. Tech had 0.092 and sales 0.002.
- **Severity:** critical, with 0.968 probability.

**File contents:**
```json
{
  "urgent": true,
  "team": "billing",
  "severity": "critical",
  "next_action": "Investigate the payout failures from the past 3 days now, find the cause, and send the customer a fix status with a timeline.",
  "drex_request_id": "req_a89aaeab293d7fc2b270025efb8b1264"
}
```

**Assumptions and choices:**
- I read the `noul` answer as the probability of yes, as the Drex skill docs describe. A value of 0.5 or higher sets `urgent` to true.
- I used a `choice` question for severity, not a `score` question. Both work, and the `choice` answer gives the exact level name.
- The next action is my own wording, based on the billing team and critical result. Drex did not return a next action.

## Header check

The same build, with `DREX_BASE_URL` pointed at a local stub that recorded the request: `X-Nace-Client: drex-prime-agent/0.1.0` and `User-Agent: drex-prime-agent/0.1.0`.
