# Missing key: the agent keeps running

Agent: Oh My Pi v18.20.2, model anthropic/claude-haiku-5-5, extension loaded with `-e oh-my-pi/index.ts`, tools limited to `drex_decide,bash`.

Prompt: call drex_decide with DREX_API_KEY unset

## Tool call: drex_decide
```json
{
 "state": "refund wanted",
 "questions": {
  "is_refund": {
   "type": "noul",
   "instructions": "Is this a refund request?"
  }
 }
}
```
## Tool result: drex_decide (isError=True)
```
DREX_API_KEY is not set. Set it in the environment that starts the agent.
```
## Agent reply

The Drex call failed with: `DREX_API_KEY is not set. Set it in the environment that starts the agent.`

