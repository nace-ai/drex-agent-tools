# Drex API error shapes (verified 15 Nov 2026, POST /v1/systemone)

| Case | HTTP | `error.type` |
|---|---|---|
| No questions | 422 | `invalid_request_error` (`questions: must contain at least one question`) |
| `choice` with no `criteria` object | 422 | `invalid_request_error` (`questions.a.criteria: must be an object with options`) |
| Unknown model | 422 | `invalid_request_error` (lists `drex-v2.0`, `drex-max-v1.1`, `drex-max-finance`, `drex-latest`) |
| Missing or bad key | 401 | `authentication_error` |

Body shape: `{"error": {"type", "message", "issues": [{"path","message"}]}, "request_id"}`.
