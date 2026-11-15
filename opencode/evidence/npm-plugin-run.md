# Live run: drex_decide installed as the `drex-opencode` npm plugin

Proves the packaged plugin: `"plugin": ["drex-opencode"]` in `opencode.json`, installed by OpenCode itself, then a real model calls `drex_decide` against the live Drex API and uses the answer in its next step.

## Setup

- OpenCode 1.18.34 (`~/.opencode/bin/opencode`), `opencode run --format json`
- Package: `drex-opencode@0.1.0`, built by `npm pack` (`drex-opencode-0.1.0.tgz`, 6 files, `dist/*.js` built from the TypeScript, sha1 `ad1576e5cac218c7ec980a7f6750e1ef9b0d90a0`)
- The name is not on npmjs (HTTP 404 at the time of the run) and nothing was published there. To exercise the real install path, the tarball was published to a throwaway local registry (verdaccio on 127.0.0.1:4873) and OpenCode was started with `npm_config_registry=http://127.0.0.1:4873/`. OpenCode then fetched `drex-opencode` and its peer `@opencode-ai/plugin` (1.19.5) into its own cache, with no copied files.
- `"plugin": ["file:///...tgz"]` does not work: OpenCode ignores it without an error. Only registry names resolve.
- Project: fresh temp dir containing only `opencode.json` with `{"plugin":["drex-opencode"]}` (no `.opencode/` directory); temp XDG_DATA_HOME, XDG_CONFIG_HOME and XDG_CACHE_HOME; the real `~/.config/opencode` was not used. Only the provider auth entry was copied, never printed.
- Model that decided to call the tool: `deepinfra/deepseek-ai/DeepSeek-V4-Flash`
- Drex: `POST https://drex.nace.ai/v1/systemone`, model `drex-latest` (served as `drex-max-v1.1`), one call. `DREX_API_KEY` was exported into this one process only; a grep for the key prefix over `run.jsonl`, `run.err` and this folder prints nothing.

Prompt given to `opencode run`:

> A support ticket just came in: "My payouts have been failing for 3 days and I am losing customers." Use the drex_decide tool to get a decision from Drex on three things: whether it is urgent (yes/no), which team should handle it (billing, tech or sales), and how severe it is (a score over low, medium, high, critical). Then, based on what Drex returned, create a file triage.txt in the current directory with one line "team: <team>", one line "urgent: <yes or no>" and one line "severity: <label>". Finally say in one sentence what you wrote.

## Result

The model called `drex_decide`, got the answer below (billing 0.994, urgent 0.985, severity score 2.32 on its own scale labels), then called OpenCode's `write` tool. Final `triage.txt`:

```
team: billing
urgent: yes
severity: High severity
```

The final tarball differs from the one used for this live run only in `README.md` (`dist/` files are identical; checked with `diff -rq`). After republishing the final tarball to the local registry, a run without `DREX_API_KEY` showed the tool loaded and returned `drex_decide error: DREX_API_KEY is not set in the environment OpenCode was started from.`

Raw events: `npm-plugin-run.events.jsonl` (unedited `--format json` output).

---

### Tool call: drex_decide (completed)

Input:
```json
{
  "state": "A support ticket just came in: \"My payouts have been failing for 3 days and I am losing customers.\"",
  "questions": {
    "is_urgent": {
      "type": "noul",
      "instructions": "Is this ticket urgent?"
    },
    "team": {
      "type": "choice",
      "instructions": "Which team should handle this ticket?",
      "criteria": {
        "billing": "Billing/payments team handles payout issues",
        "tech": "Technical engineering team handles system bugs",
        "sales": "Sales/customer success team handles account issues"
      }
    },
    "severity": {
      "type": "score",
      "instructions": "How severe is this ticket?",
      "criteria": [
        "Low severity",
        "Medium severity",
        "High severity",
        "Critical severity"
      ]
    }
  }
}
```
Output returned to the model:
```
is_urgent: noul 0.985 | team: choice billing (0.994) | severity: score 2.32 (High severity)
{"model":"drex-max-v1.1","answers":{"is_urgent":{"type":"noul","noul":0.9846260208352735,"confidence":0.9846260208352735},"team":{"type":"choice","choice":"billing","confidence":0.9937122205482064,"probabilities":{"billing":0.9958081470321376,"tech":0.0026066385332597273,"sales":0.001585214434602717}},"severity":{"type":"score","score":2.320365918791715,"legend":["Low severity","Medium severity","High severity","Critical severity"],"probabilities":{"0":0.0089512027578614,"1":0.026493436971366476,"2":0.5997935989919677,"3":0.3647617612788044},"confidence":0.5908423962341063}},"usage":{"input_tokens":194,"output_tokens":335},"evaluation_time_ms":168.4,"request_id":"req_54b51bb0ebc67b2f199efaf12a08e4c3"}
```

### Tool call: write (completed)

Input:
```json
{
  "content": "team: billing\nurgent: yes\nseverity: High severity",
  "filePath": "/private/tmp/oc-plugin-e2e/proj/triage.txt"
}
```
Output returned to the model:
```
Wrote file successfully.
```

### Model text

Wrote `triage.txt` with Drex's verdict: billing team, urgent (98.5%), high severity.
