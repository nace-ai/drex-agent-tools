"""drex_decide: ask Nace Drex for calibrated decisions from the Prime Agent kernel.

Standard library only. Prime Agent wraps this module so that
``await drex_decide(state, questions)`` calls :func:`run`.
"""

from __future__ import annotations

import asyncio
import http.client
import json
import os
import threading
from typing import Any
from urllib.parse import urlsplit

__all__ = ["run", "drex_decide", "summarize"]

CLIENT = "drex-agent-tools/prime-agent"
DEFAULT_BASE_URL = "https://console.nace.ai"
DEFAULT_MODEL = "drex-latest"
PATH = "/v1/systemone"
TIMEOUT_S = 60.0
MAX_RETRIES = 2
BACKOFF_S = (1.0, 2.0)
MAX_RETRY_AFTER_S = 30.0
QUESTION_TYPES = ("noul", "choice", "score")


# --------------------------------------------------------------------------
# Errors are returned, never raised.
# --------------------------------------------------------------------------


def _error(type_: str, message: str, **extra: Any) -> dict[str, Any]:
    error: dict[str, Any] = {"type": type_, "message": message}
    issues = extra.pop("issues", None)
    if issues:
        error["issues"] = issues
    result: dict[str, Any] = {"error": error}
    result.update({k: v for k, v in extra.items() if v is not None})
    return result


# --------------------------------------------------------------------------
# Local validation (no network).
# --------------------------------------------------------------------------


def _nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and value.strip() != ""


def _validate(state: Any, questions: Any) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []

    def bad(path: str, message: str) -> None:
        issues.append({"path": path, "message": message})

    if not _nonempty_str(state):
        bad("state", "must be a non-empty string")
    if not isinstance(questions, dict) or not questions:
        bad("questions", 'must be an object mapping question id to question, with at least one question, e.g. {"is_urgent": {"type": "noul", "instructions": "Is this urgent?"}}')
        return issues
    for qid, question in questions.items():
        path = f"questions.{qid}"
        if not isinstance(question, dict):
            bad(path, 'must be an object like {"type": "noul", "instructions": "..."}')
            continue
        qtype = question.get("type")
        if qtype not in QUESTION_TYPES:
            bad(f"{path}.type", "must be one of noul (yes/no), choice (pick one option), score (rate on a scale)")
            continue
        if not _nonempty_str(question.get("instructions")):
            bad(f"{path}.instructions", "must be a non-empty string")
        if qtype == "choice":
            criteria = question.get("criteria")
            if not isinstance(criteria, dict) or not criteria:
                bad(f"{path}.criteria", "must be a non-empty object of options, e.g. {\"billing\": \"Billing or payouts\", \"tech\": \"Technical bug\"}")
        elif qtype == "score":
            criteria = question.get("criteria")
            if not isinstance(criteria, list) or not criteria:
                bad(f"{path}.criteria", "must be a non-empty array of level descriptions, e.g. [\"low\", \"medium\", \"high\"]")
    return issues


# --------------------------------------------------------------------------
# HTTP: stdlib http.client in a worker thread, small keep-alive pool.
# --------------------------------------------------------------------------


class _Pool:
    """Idle keep-alive connections, keyed by (scheme, host, port)."""

    def __init__(self, limit: int = 4) -> None:
        self._idle: dict[tuple[str, str, int], list[http.client.HTTPConnection]] = {}
        self._lock = threading.Lock()
        self._limit = limit

    def acquire(self, scheme: str, host: str, port: int) -> tuple[http.client.HTTPConnection, bool]:
        key = (scheme, host, port)
        with self._lock:
            idle = self._idle.get(key)
            if idle:
                return idle.pop(), True
        cls = http.client.HTTPSConnection if scheme == "https" else http.client.HTTPConnection
        return cls(host, port, timeout=TIMEOUT_S), False

    def release(self, scheme: str, host: str, port: int, conn: http.client.HTTPConnection) -> None:
        key = (scheme, host, port)
        with self._lock:
            idle = self._idle.setdefault(key, [])
            if len(idle) < self._limit:
                idle.append(conn)
                return
        conn.close()


_POOL = _Pool()


class _Transport(Exception):
    """A network-level failure (DNS, refused, reset, bad TLS, malformed reply)."""


def _send(
    conn: http.client.HTTPConnection, path: str, body: bytes, headers: dict[str, str]
) -> tuple[int, dict[str, str], bytes]:
    try:
        conn.request("POST", path, body=body, headers=headers)
        response = conn.getresponse()
        data = response.read()
        return response.status, {k.lower(): v for k, v in response.getheaders()}, data
    except (OSError, http.client.HTTPException) as exc:
        raise _Transport(f"{type(exc).__name__}: {exc}") from exc


def _abort(conn: http.client.HTTPConnection) -> None:
    try:
        sock = conn.sock
        if sock is not None:
            import socket

            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
        conn.close()
    except Exception:  # noqa: BLE001 - best effort, must not mask the real error
        pass


async def _attempt(
    scheme: str, host: str, port: int, path: str, body: bytes, headers: dict[str, str]
) -> tuple[int, dict[str, str], bytes]:
    """One HTTP attempt. Raises _Transport, asyncio.TimeoutError or CancelledError.

    A connection reused from the pool that the server already closed is replaced
    once, silently, without using up a retry.
    """
    for _ in range(2):
        conn, reused = _POOL.acquire(scheme, host, port)
        fut = asyncio.ensure_future(asyncio.to_thread(_send, conn, path, body, headers))
        swallow = lambda f: f.cancelled() or f.exception()  # noqa: E731 - retrieve, never log
        try:
            done, _ = await asyncio.wait({fut}, timeout=TIMEOUT_S)
        except asyncio.CancelledError:
            # Abort the socket so the worker thread stops; its error is not ours to report.
            _abort(conn)
            fut.add_done_callback(swallow)
            raise
        if not done:
            _abort(conn)
            fut.add_done_callback(swallow)
            raise asyncio.TimeoutError
        try:
            status, resp_headers, data = fut.result()
        except _Transport:
            _abort(conn)
            if reused:
                continue
            raise
        if resp_headers.get("connection", "").lower() == "close":
            conn.close()
        else:
            _POOL.release(scheme, host, port, conn)
        return status, resp_headers, data
    raise _Transport("connection closed by server")  # pragma: no cover


def _decode(data: bytes) -> Any:
    try:
        return json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return None


def _retry_after(headers: dict[str, str]) -> float:
    try:
        return min(max(float(headers.get("retry-after", "")), 0.0), MAX_RETRY_AFTER_S)
    except ValueError:
        return 1.0


def _api_error(status: int, payload: Any) -> dict[str, Any]:
    """Turn a non-2xx reply into an error result."""
    request_id = payload.get("request_id") if isinstance(payload, dict) else None
    err = payload.get("error") if isinstance(payload, dict) else None
    message = err.get("message") if isinstance(err, dict) else None
    if status == 401:
        return _error(
            "authentication_error",
            "Drex rejected the API key. Check DREX_API_KEY (and DREX_BASE_URL) and start a new session.",
            http_status=status,
            request_id=request_id,
        )
    if status == 422:
        issues = err.get("issues") if isinstance(err, dict) else None
        return _error(
            "invalid_request_error",
            message or "Drex rejected the request (422).",
            issues=issues if isinstance(issues, list) else None,
            http_status=status,
            request_id=request_id,
        )
    kind = "rate_limit_error" if status == 429 else "server_error" if status >= 500 else "api_error"
    return _error(
        kind,
        message or f"Drex answered HTTP {status}.",
        http_status=status,
        request_id=request_id,
    )


# --------------------------------------------------------------------------
# Public API.
# --------------------------------------------------------------------------


async def run(state: str, questions: dict[str, Any], model: str | None = None) -> dict[str, Any]:
    """Ask Drex to decide about `state`. Returns the complete decoded API response.

    Args:
        state: Text to decide about. Sent whole.
        questions: Question id to question. Each question is one of
            {"type": "noul", "instructions": "yes/no question"},
            {"type": "choice", "instructions": "...", "criteria": {"option": "meaning", ...}},
            {"type": "score", "instructions": "...", "criteria": ["level 0", "level 1", ...]}.
        model: Optional Drex model. Defaults to $DREX_MODEL, then "drex-latest".

    Returns:
        The decoded response (answers, usage, model, request_id, evaluation_time_ms)
        unchanged, or on failure {"error": {"type", "message", ...}}. Never raises
        (except asyncio.CancelledError when the call is cancelled).
        Configuration is environment only: DREX_API_KEY, DREX_BASE_URL, DREX_MODEL.
    """
    issues = _validate(state, questions)
    if issues:
        listed = "; ".join(f"{i['path']}: {i['message']}" for i in issues)
        return _error("invalid_request_error", f"Invalid drex_decide request. {listed}", issues=issues)

    api_key = os.environ.get("DREX_API_KEY", "").strip()
    if not api_key:
        return _error(
            "configuration_error",
            "DREX_API_KEY is not set. Export it in the shell that starts prime-agent, "
            "then start a new session.",
        )

    base_url = (os.environ.get("DREX_BASE_URL") or DEFAULT_BASE_URL).strip().rstrip("/")
    parts = urlsplit(base_url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return _error(
            "configuration_error",
            "DREX_BASE_URL must be an http(s) URL such as https://console.nace.ai.",
        )
    scheme = parts.scheme
    host = parts.hostname
    try:
        port = parts.port or (443 if scheme == "https" else 80)
    except ValueError:
        return _error("configuration_error", "DREX_BASE_URL has an invalid port.")
    path = f"{parts.path.rstrip('/')}{PATH}"

    chosen = model or os.environ.get("DREX_MODEL") or DEFAULT_MODEL
    body = json.dumps(
        {"model": chosen, "state": state, "questions": questions}, ensure_ascii=False
    ).encode("utf-8")
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-Nace-Client": CLIENT,
        "User-Agent": CLIENT,
    }

    attempts = 0
    while True:
        attempts += 1
        failure: dict[str, Any]
        wait = 0.0
        try:
            status, resp_headers, data = await _attempt(scheme, host, port, path, body, headers)
        except asyncio.TimeoutError:
            failure = _error(
                "timeout",
                f"Drex did not answer within {int(TIMEOUT_S)} s (attempt {attempts}). "
                "Try again, or check DREX_BASE_URL and your network.",
            )
        except _Transport as exc:
            failure = _error(
                "network_error",
                f"Could not reach {scheme}://{host}{':' + str(parts.port) if parts.port else ''}: {exc}. Check DREX_BASE_URL and your network.",
            )
        else:
            payload = _decode(data)
            if 200 <= status < 300:
                if isinstance(payload, dict):
                    return payload
                return _error(
                    "server_error",
                    "Drex returned a reply that is not a JSON object.",
                    http_status=status,
                )
            failure = _api_error(status, payload)
            if status == 429:
                wait = _retry_after(resp_headers)
            elif status < 500:
                return failure
        if attempts > MAX_RETRIES:
            failure["error"]["attempts"] = attempts
            return failure
        await asyncio.sleep(wait or BACKOFF_S[attempts - 1])


# Lets `from drex_decide import drex_decide` work too (the kernel already exposes the module as a callable).
drex_decide = run


def summarize(response: dict[str, Any]) -> str:
    """One line per answer: `is_urgent: noul 0.977 | route: choice billing (0.958) | severity: score 2.13 (high)`."""
    if not isinstance(response, dict):
        return ""
    if "error" in response:
        err = response["error"]
        return f"error: {err.get('type', 'error')}: {err.get('message', '')}" if isinstance(err, dict) else "error"
    parts = []
    answers = response.get("answers")
    for qid, ans in (answers.items() if isinstance(answers, dict) else []):
        if not isinstance(ans, dict):
            continue
        kind = ans.get("type")
        try:
            if kind == "noul":
                parts.append(f"{qid}: noul {float(ans['noul']):.3f}")
            elif kind == "choice":
                parts.append(f"{qid}: choice {ans['choice']} ({float(ans['confidence']):.3f})")
            elif kind == "score":
                score = float(ans["score"])
                legend = ans.get("legend") or []
                label = legend[min(max(round(score), 0), len(legend) - 1)] if legend else None
                parts.append(f"{qid}: score {score:.2f}" + (f" ({label})" if label is not None else ""))
            else:
                parts.append(f"{qid}: {kind}")
        except (KeyError, TypeError, ValueError):
            parts.append(f"{qid}: {kind}")
    return " | ".join(parts)
