<!-- Final skill. Same setup but DREX_API_KEY not exported. The agent reports the error and what to do. -->

## user

A support ticket arrived: "I was charged twice for my subscription this month." Use the Drex decision tool to decide whether it is a billing issue (yes/no question "is_billing"). If the tool returns an error instead of an answer, do not guess: tell me exactly what the error says and what I must do to fix it. Otherwise report is_billing probability and request_id.

### tool call: python_repl

```python

import json

# Prepare the decision request
state = "I was charged twice for my subscription this month."

questions = {
    "is_billing": {
        "type": "noul",  # yes/no question
        "instructions": "Is this a billing issue? Determine if the ticket describes a problem with billing, charges, payments, or subscription costs."
    }
}

# Call the Drex decision tool
result = await drex_decide(state, questions)

# Display the result
print(json.dumps(result, indent=2))

```

### tool result

```
{
  "error": {
    "type": "configuration_error",
    "message": "DREX_API_KEY is not set. Export it in the shell that starts prime-agent, then start a new session."
  }
}

```

## assistant

The Drex decision tool returned an error:

**Error:** `DREX_API_KEY is not set. Export it in the shell that starts prime-agent, then start a new session.`

**What you must do to fix it:**
1. Export `DREX_API_KEY` in the shell environment before starting prime-agent
2. Start a new session so it picks up the key

Once the API key is configured and a fresh session starts, I can classify the ticket and report the `is_billing` probability and `request_id`.

