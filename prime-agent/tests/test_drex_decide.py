"""Unit tests for the drex-decide Prime Agent skill (stdlib only).

Run:  cd prime-agent && python3 -m unittest discover -s tests -v
"""

import asyncio
import json
import os
import sys
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "drex-decide" / "src"))
FIXTURES = HERE.parent.parent / "shared" / "fixtures"

import drex_decide  # noqa: E402

KEY = "test-key-not-real"


def fixture(name):
    return json.loads((FIXTURES / name).read_text())


class Stub:
    """Programmable stub server. `script` is a list of (status, headers, body|callable)."""

    def __init__(self):
        self.requests = []
        self.script = []
        self.default = None
        stub = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a):
                pass

            def do_POST(self):
                length = int(self.headers.get("Content-Length", 0))
                raw = self.rfile.read(length)
                stub.requests.append(
                    {"path": self.path, "headers": dict(self.headers), "body": json.loads(raw)}
                )
                status, headers, body = stub.script.pop(0) if stub.script else stub.default
                if callable(body):
                    body()
                    body = {"answers": {}}
                data = body if isinstance(body, bytes) else json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                for k, v in headers.items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(data)

        class Quiet(ThreadingHTTPServer):
            def handle_error(self, request, client_address):  # client resets are expected in tests
                pass

        self.server = Quiet(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=lambda: self.server.serve_forever(poll_interval=0.01), daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class Base(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.stub = Stub()
        self.env = {k: os.environ.pop(k, None) for k in ("DREX_API_KEY", "DREX_BASE_URL", "DREX_MODEL")}
        os.environ["DREX_API_KEY"] = KEY
        os.environ["DREX_BASE_URL"] = self.stub.url
        self.saved = (drex_decide.BACKOFF_S, drex_decide.TIMEOUT_S)
        drex_decide.BACKOFF_S = (0.02, 0.02)

    def tearDown(self):
        drex_decide.BACKOFF_S, drex_decide.TIMEOUT_S = self.saved
        for k, v in self.env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        for conns in drex_decide._POOL._idle.values():
            for conn in conns:
                conn.close()
        drex_decide._POOL._idle.clear()
        self.stub.close()


class FixtureTests(Base):
    async def check(self, name):
        req = fixture(f"{name}.request.json")
        resp = fixture(f"{name}.response.json")
        self.stub.default = (200, {}, resp)
        got = await drex_decide.run(req["state"], req["questions"], model=req["model"])
        self.assertEqual(got, resp)  # unchanged
        sent = self.stub.requests[-1]
        self.assertEqual(sent["path"], "/v1/systemone")
        self.assertEqual(sent["body"], req)
        h = {k.lower(): v for k, v in sent["headers"].items()}
        self.assertEqual(h["authorization"], f"Bearer {KEY}")
        self.assertEqual(h["x-nace-client"], "drex-prime-agent/0.1.0")
        self.assertEqual(h["user-agent"], "drex-prime-agent/0.1.0")

    async def test_noul(self):
        await self.check("noul")

    async def test_choice(self):
        await self.check("choice")

    async def test_score(self):
        await self.check("score")

    async def test_mixed(self):
        await self.check("mixed")

    async def test_mixed_summary_line(self):
        resp = fixture("mixed.response.json")
        self.assertEqual(
            drex_decide.summarize(resp),
            "is_urgent: noul 0.977 | route: choice billing (0.958) | severity: score 2.13 (high)",
        )

    async def test_model_precedence(self):
        req = fixture("noul.request.json")
        self.stub.default = (200, {}, fixture("noul.response.json"))
        await drex_decide.run(req["state"], req["questions"])
        self.assertEqual(self.stub.requests[-1]["body"]["model"], "drex-latest")
        os.environ["DREX_MODEL"] = "drex-max-v1.2"
        await drex_decide.run(req["state"], req["questions"])
        self.assertEqual(self.stub.requests[-1]["body"]["model"], "drex-max-v1.2")
        await drex_decide.run(req["state"], req["questions"], model="drex-latest")
        self.assertEqual(self.stub.requests[-1]["body"]["model"], "drex-latest")

    async def test_state_never_truncated(self):
        big = "x" * 300_000
        self.stub.default = (200, {}, {"answers": {}})
        await drex_decide.run(big, {"a": {"type": "noul", "instructions": "q?"}})
        self.assertEqual(self.stub.requests[-1]["body"]["state"], big)

    async def test_keep_alive_reuse(self):
        self.stub.default = (200, {}, {"answers": {}})
        q = {"a": {"type": "noul", "instructions": "q?"}}
        await drex_decide.run("s", q)
        await drex_decide.run("s", q)
        self.assertEqual(len(self.stub.requests), 2)
        self.assertEqual(sum(len(v) for v in drex_decide._POOL._idle.values()) >= 1, True)


class ValidationTests(Base):
    async def bad(self, state, questions, path):
        got = await drex_decide.run(state, questions)
        self.assertEqual(got["error"]["type"], "invalid_request_error")
        self.assertIn(path, [i["path"] for i in got["error"]["issues"]])
        self.assertIn(path, got["error"]["message"])
        self.assertEqual(self.stub.requests, [], "no network call for invalid input")

    async def test_empty_questions(self):
        await self.bad("s", {}, "questions")

    async def test_questions_not_object(self):
        await self.bad("s", [], "questions")

    async def test_empty_state(self):
        await self.bad("", {"a": {"type": "noul", "instructions": "q?"}}, "state")

    async def test_blank_state(self):
        await self.bad("   ", {"a": {"type": "noul", "instructions": "q?"}}, "state")

    async def test_non_string_state(self):
        await self.bad(None, {"a": {"type": "noul", "instructions": "q?"}}, "state")

    async def test_choice_without_criteria(self):
        await self.bad("s", {"a": {"type": "choice", "instructions": "q?"}}, "questions.a.criteria")

    async def test_choice_empty_criteria(self):
        await self.bad("s", {"a": {"type": "choice", "instructions": "q?", "criteria": {}}}, "questions.a.criteria")

    async def test_choice_criteria_as_list(self):
        await self.bad("s", {"a": {"type": "choice", "instructions": "q?", "criteria": ["x"]}}, "questions.a.criteria")

    async def test_score_without_criteria(self):
        await self.bad("s", {"a": {"type": "score", "instructions": "q?"}}, "questions.a.criteria")

    async def test_score_empty_criteria(self):
        await self.bad("s", {"a": {"type": "score", "instructions": "q?", "criteria": []}}, "questions.a.criteria")

    async def test_score_criteria_as_object(self):
        await self.bad("s", {"a": {"type": "score", "instructions": "q?", "criteria": {"0": "x"}}}, "questions.a.criteria")

    async def test_unknown_type(self):
        await self.bad("s", {"a": {"type": "rank", "instructions": "q?"}}, "questions.a.type")

    async def test_missing_instructions(self):
        await self.bad("s", {"a": {"type": "noul"}}, "questions.a.instructions")

    async def test_reports_every_issue(self):
        got = await drex_decide.run("", {"a": {"type": "choice", "instructions": "q?"}})
        self.assertEqual({i["path"] for i in got["error"]["issues"]}, {"state", "questions.a.criteria"})


class FailureTests(Base):
    Q = {"a": {"type": "noul", "instructions": "q?"}}

    async def test_missing_key(self):
        os.environ.pop("DREX_API_KEY")
        got = await drex_decide.run("s", self.Q)
        self.assertEqual(got["error"]["type"], "configuration_error")
        self.assertIn("DREX_API_KEY", got["error"]["message"])
        self.assertEqual(self.stub.requests, [])
        self.assertNotIn("nace" + "_sk_", json.dumps(got))

    async def test_blank_key_is_missing(self):
        os.environ["DREX_API_KEY"] = "  "
        got = await drex_decide.run("s", self.Q)
        self.assertIn("DREX_API_KEY", got["error"]["message"])

    async def test_key_never_in_error(self):
        self.stub.default = (401, {}, {"error": {"type": "authentication_error", "message": "bad"}})
        got = await drex_decide.run("s", self.Q)
        self.assertNotIn(KEY, json.dumps(got))

    async def test_401_no_retry(self):
        self.stub.default = (401, {}, {"error": {"type": "authentication_error", "message": "nope"}, "request_id": "r1"})
        got = await drex_decide.run("s", self.Q)
        self.assertEqual(got["error"]["type"], "authentication_error")
        self.assertIn("Drex rejected the API key", got["error"]["message"])
        self.assertEqual(got["request_id"], "r1")
        self.assertEqual(len(self.stub.requests), 1)

    async def test_422_passes_message_through(self):
        body = {
            "error": {
                "type": "invalid_request_error",
                "message": "questions: must contain at least one question",
                "issues": [{"path": "questions", "message": "must contain at least one question"}],
            },
            "request_id": "r2",
        }
        self.stub.default = (422, {}, body)
        got = await drex_decide.run("s", self.Q)
        self.assertEqual(got["error"]["message"], body["error"]["message"])
        self.assertEqual(got["error"]["issues"], body["error"]["issues"])
        self.assertEqual(len(self.stub.requests), 1)

    async def test_503_then_success(self):
        ok = fixture("noul.response.json")
        self.stub.script = [(503, {}, {"error": {"message": "busy"}}), (200, {}, ok)]
        got = await drex_decide.run("s", self.Q)
        self.assertEqual(got, ok)
        self.assertEqual(len(self.stub.requests), 2)

    async def test_5xx_gives_up_after_two_retries(self):
        self.stub.default = (500, {}, {"error": {"type": "server_error", "message": "boom"}})
        got = await drex_decide.run("s", self.Q)
        self.assertEqual(got["error"]["type"], "server_error")
        self.assertEqual(got["error"]["attempts"], 3)
        self.assertEqual(len(self.stub.requests), 3)

    async def test_429_honours_retry_after(self):
        ok = fixture("noul.response.json")
        self.stub.script = [(429, {"Retry-After": "1"}, {"error": {"message": "slow down"}}), (200, {}, ok)]
        t = time.monotonic()
        got = await drex_decide.run("s", self.Q)
        self.assertEqual(got, ok)
        self.assertGreaterEqual(time.monotonic() - t, 0.95)

    async def test_429_gives_up(self):
        self.stub.default = (429, {"Retry-After": "0"}, {"error": {"message": "slow down"}})
        got = await drex_decide.run("s", self.Q)
        self.assertEqual(got["error"]["type"], "rate_limit_error")
        self.assertEqual(len(self.stub.requests), 3)

    async def test_network_error_retried_then_reported(self):
        os.environ["DREX_BASE_URL"] = "http://127.0.0.1:1"  # nothing listens
        got = await drex_decide.run("s", self.Q)
        self.assertEqual(got["error"]["type"], "network_error")
        self.assertEqual(got["error"]["attempts"], 3)
        self.assertIn("127.0.0.1:1", got["error"]["message"])

    async def test_timeout(self):
        drex_decide.TIMEOUT_S = 0.2
        self.stub.default = (200, {}, lambda: time.sleep(0.6))
        t = time.monotonic()
        got = await drex_decide.run("s", self.Q)
        self.assertEqual(got["error"]["type"], "timeout")
        self.assertEqual(got["error"]["attempts"], 3)
        self.assertLess(time.monotonic() - t, 3)

    async def test_non_json_success_is_error(self):
        self.stub.default = (200, {}, b"<html>")
        got = await drex_decide.run("s", self.Q)
        self.assertEqual(got["error"]["type"], "server_error")

    async def test_bad_base_url(self):
        os.environ["DREX_BASE_URL"] = "console.nace.ai"
        got = await drex_decide.run("s", self.Q)
        self.assertEqual(got["error"]["type"], "configuration_error")
        self.assertIn("DREX_BASE_URL", got["error"]["message"])

    async def test_base_url_with_path_prefix(self):
        self.stub.default = (200, {}, {"answers": {}})
        os.environ["DREX_BASE_URL"] = self.stub.url + "/"
        await drex_decide.run("s", self.Q)
        self.assertEqual(self.stub.requests[-1]["path"], "/v1/systemone")


class CancellationTests(Base):
    async def test_cancel_aborts_and_kernel_survives(self):
        started = threading.Event()
        self.stub.default = (200, {}, lambda: (started.set(), time.sleep(1.5)))
        q = {"a": {"type": "noul", "instructions": "q?"}}
        task = asyncio.ensure_future(drex_decide.run("s", q))
        await asyncio.get_running_loop().run_in_executor(None, started.wait, 5)
        t = time.monotonic()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertLess(time.monotonic() - t, 0.5)
        # The next call still works.
        self.stub.default = (200, {}, {"answers": {}})
        self.assertEqual(await drex_decide.run("s", q), {"answers": {}})


class AliasTests(unittest.TestCase):
    def test_from_import_form(self):
        from drex_decide import drex_decide as fn

        self.assertIs(fn, drex_decide.run)


class SummaryTests(unittest.TestCase):
    def test_error_summary(self):
        self.assertEqual(
            drex_decide.summarize({"error": {"type": "timeout", "message": "slow"}}), "error: timeout: slow"
        )

    def test_score_clamped(self):
        r = {"answers": {"s": {"type": "score", "score": 9.0, "legend": ["a", "b"]}}}
        self.assertEqual(drex_decide.summarize(r), "s: score 9.00 (b)")


class ClientNameTest(unittest.TestCase):
    def test_client_names_prime_agent_and_the_package_version(self):
        # The package is the generic drex-decide; the Traffic channel needs the agent's name.
        import re

        # tomllib is 3.11+ and the skill supports 3.10, so read the one line directly.
        pyproject = (HERE.parent / "drex-decide" / "pyproject.toml").read_text()
        version = re.search(r'^version = "([^"]+)"$', pyproject, re.M).group(1)
        self.assertEqual(drex_decide.CLIENT, f"drex-prime-agent/{version}")


if __name__ == "__main__":
    unittest.main()
