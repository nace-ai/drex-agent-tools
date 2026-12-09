# Pi 1.4.0: extension loading and live calls

Date: 9 Dec 2026, macOS. Pi `@earendil-works/pi-coding-agent` 1.4.0 (`pi --version`).

## Pi loads the extension

A probe extension loaded next to drex-pi printed the tool as Pi registered it at `session_start` (`pi --mode rpc --no-session -ne -e <path> -e probe.ts`):

```text
PROBE drex_decide={"exposure":"direct","annotations":{"readOnlyHint":true,"destructiveHint":false,"openWorldHint":true},"active":true}
```

The output was the same for both routes: `-e pi/index.ts` (the file) and `-e pi` (the folder, read through the `pi` manifest in `package.json`, the way `pi install` reads it). `npm pack` contains `index.ts`, `drex-client.ts`, `package.json`, `README.md` and `LICENSE`.

`index.ts` typechecks against Pi 1.4.0's own declarations (`tsc --strict`, `ExtensionAPI` and `AgentToolResult`).

## Live calls to production

`DREX_API_KEY` was set and `DREX_BASE_URL` unset, so the default `https://console.nace.ai` was used. Output of `bun live-check.ts`:

```text
noul    ok    557 ms  is_refund: noul 0.988
choice  ok    278 ms  next: choice retry (0.382)
score   ok    236 ms  severity: score 2.948 (critical)
mixed   ok    246 ms  is_urgent: noul 0.979 | route: choice billing (0.969) | severity: score 2.142 (high)
```

The extension's `execute()` was then loaded the way Pi loads it and called with `mixed.request.json`. It returned `isError: false`, the summary line `is_urgent: noul 0.979 | route: choice billing (0.969) | severity: score 2.142 (high)` and `details.model` `drex-max-v1.2`.

## A full Pi session

Pi 1.4.0 in print mode (`pi -p --mode json --no-session -ne -e pi/ --model openrouter/anthropic/claude-haiku-4.5`), in an empty folder, with only drex-pi loaded. `DREX_API_KEY` and `OPENROUTER_API_KEY` were set for this one process. Neither key appears in the output: a grep for each key's prefix over the run's stdout and stderr finds nothing.

Prompt:

> A support ticket just came in: "My payouts have been failing for 3 days and I am losing customers." Use the drex_decide tool once to get a decision from Drex on three things: whether it is urgent (noul), which team should handle it (choice over billing, tech, sales), and how severe it is (score over low, medium, high, critical). Then create a file triage.txt in the current directory with one line "team: <team>", one line "urgent: <yes or no>" and one line "severity: <label>". Finally say in one sentence what you wrote.

The model's `drex_decide` call:

```json
{
 "state": "Support ticket: \"My payouts have been failing for 3 days and I am losing customers.\"",
 "questions": {
  "urgent": {
   "type": "noul",
   "instructions": "Is this support ticket urgent?"
  },
  "team": {
   "type": "choice",
   "instructions": "Which team should handle this issue?",
   "criteria": {
    "billing": "Handles payment and payout systems",
    "tech": "Handles technical infrastructure and debugging",
    "sales": "Handles customer relationships and retention"
   }
  },
  "severity": {
   "type": "score",
   "instructions": "How severe is this issue?",
   "criteria": [
    "low",
    "medium",
    "high",
    "critical"
   ]
  }
 }
}
```

What the tool returned (first line, then the start of the JSON):

```text
urgent: noul 0.989 | team: choice billing (0.992) | severity: score 2.452 (high)
{
  "model": "drex-max-v1.2",
  "answers": {
    "urgent": {
      "type": "noul",
...
```

Then the model called `write` with `'team: billing\nurgent: yes\nseverity: high\n'` for `triage.txt`, and ended with:

> I've triaged the ticket as urgent and high severity for the billing team to handle immediately due to critical impact on customer revenue and retention.

`triage.txt`:

```text
team: billing
urgent: yes
severity: high
```
