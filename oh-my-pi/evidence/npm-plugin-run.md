# Run from the installed package

Oh My Pi 18.20.2, model `anthropic/claude-haiku-5-5`, tools `drex_decide,bash`. The package was published to a throwaway local registry (verdaccio on `127.0.0.1`, nothing sent to npmjs) and installed with `omp plugin install drex-oh-my-pi` into a fresh profile. No `-e` flag and no copied files.

Prompt: a customer wrote "My payouts have been failing for 3 days and I am losing customers." Use `drex_decide` once for urgency (noul) and team (choice), then write `team=<choice>` to `routed.txt`.

## Tool call: drex_decide
```json
{
 "state": "Customer message: \"My payouts have been failing for 3 days and I am losing customers.\" Channel: customer support. Payouts are failing for 3 consecutive days and the customer reports ongoing business loss.",
 "questions": {
  "urgent": {
   "type": "noul",
   "instructions": "Is this support request urgent, meaning it needs same-day handling?"
  },
  "team": {
   "type": "choice",
   "instructions": "Which team should handle this request first?",
   "criteria": {
    "billing": "Charges, invoices, refunds, payout account balances or payment amounts.",
    "tech": "Software faults, failed API or integration calls, errors or outages in the product.",
    "sales": "Pre-sales questions, plan upgrades, pricing, or contract changes."
   }
  }
 }
}
```
## Tool result
```
urgent: noul 0.991 | team: choice billing (0.331)
{
  "model": "drex-max-v1.1",
  "answers": {
    "urgent": {
      "type": "noul",
      "noul": 0.9910057949257124,
      "confidence": 0.9910057949257124
    },
    "team": {
      "type": "choice",
      "choice": "billing",
      "confidence": 0.3306695040874579,
      "probabilities": {
        "billing": 0.5537796693916386,
        "tech": 0.44173148891513453,
        "sales": 0.0044888416932268305
      }
    }
  },
  "usage": {
    "input_tokens": 208,
    "output_tokens": 149
  },
  "evaluation_time_ms": 319.3,
  "request_id": "req_b28c997c9bf54a1aa6b1659b3ff8f1a6"
}
```
## Next step: bash
```
printf 'team=billing\n' > routed.txt && cat routed.txt
```

Result: `routed.txt` contains `team=billing`.
