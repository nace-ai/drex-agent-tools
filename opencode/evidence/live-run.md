# Live run: OpenCode calls drex_decide, then uses the answer

- OpenCode: 1.18.34 (`~/.opencode/bin/opencode`), `opencode run --format json`
- Model that decided to call the tool: `deepinfra/deepseek-ai/DeepSeek-V4-Flash` (OpenCode's own LLM; the `opencode/*` zen models failed with HTTP 402 "Insufficient balance" on this Mac, so DeepInfra was used)
- Project: fresh temp dir with only `.opencode/` copied in (the README install commands); temp XDG_DATA_HOME/XDG_CONFIG_HOME/XDG_CACHE_HOME; the real ~/.config/opencode was not used
- Drex: `POST https://drex.nace.ai/v1/systemone`, model `drex-latest` (served as `drex-max-v1.1`), one call
- DREX_API_KEY was exported into this one process only; nothing in this folder contains it (a grep for the key prefix over `opencode/` prints nothing)

Prompt given to `opencode run`:

> A support ticket just came in: "My payouts have been failing for 3 days and I am losing customers." Use the drex_decide tool to get a decision from Drex on three things: whether it is urgent (yes/no), which team should handle it (billing, tech or sales), and how severe it is (a score over low, medium, high, critical). Then, based on what Drex returned, create a file triage.txt in the current directory with one line "team: <team>", one line "urgent: <yes or no>" and one line "severity: <label>". Finally say in one sentence what you wrote.

What happened, in order: the model called `drex_decide`, got the answer below, then called OpenCode's `write` tool with `team: billing / urgent: yes / severity: critical` (Drex: billing 0.981, urgent 0.991, severity score 2.50 whose top level is "critical", p=0.54). Final file `triage.txt`:

```
team: billing
urgent: yes
severity: critical
```

Raw events: `live-run.events.jsonl` (unedited `--format json` output).

---

### Tool call: drex_decide (completed)

Input:
```json
{
  "state": "A support ticket just came in: \"My payouts have been failing for 3 days and I am losing customers.\"",
  "questions": {
    "urgent": {
      "type": "noul",
      "instructions": "Is this issue urgent?"
    },
    "team": {
      "type": "choice",
      "instructions": "Which team should handle this?",
      "criteria": {
        "billing": "A payment/billing system issue that the billing team handles",
        "tech": "A technical/infrastructure issue that the tech team handles",
        "sales": "A customer/account issue that the sales team handles"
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
Output returned to the model:
```
urgent: noul 0.991 | team: choice billing (0.972) | severity: score 2.50 (critical)
{"model":"drex-max-v1.1","answers":{"urgent":{"type":"noul","noul":0.9910057903109819,"confidence":0.9910057903109819},"team":{"type":"choice","choice":"billing","confidence":0.9719318863771704,"probabilities":{"billing":0.9812879242514471,"tech":0.010199766273617912,"sales":0.008512309474934981}},"severity":{"type":"score","score":2.5043650391149432,"legend":["low","medium","high","critical"],"probabilities":{"0":0.008443124702390047,"1":0.019487837583599357,"2":0.43132991161068784,"3":0.5407391261033228},"confidence":0.5043650391149432}},"usage":{"input_tokens":200,"output_tokens":332},"evaluation_time_ms":166,"request_id":"req_3b14f5a51f9a479a5fa84599b038b08f"}
```

### Tool call: write (completed)

Input:
```json
{
  "content": "team: billing\nurgent: yes\nseverity: critical",
  "filePath": "/private/tmp/oc-drex-e2e/proj/triage.txt"
}
```
Output returned to the model:
```
Wrote file successfully.
```

### Model text

Wrote `triage.txt` with Drex's decision: billing team, urgent, critical severity.
