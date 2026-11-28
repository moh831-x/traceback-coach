import json
import os
import tempfile
import unittest
from http.client import HTTPConnection
from pathlib import Path
from threading import Thread
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
import coach

class Flow(unittest.TestCase):
    def setUp(self):
        d = self.enterContext(tempfile.TemporaryDirectory())
        self.env = self.enterContext(patch.dict(os.environ, {"TRACEBACK_USAGE_FILE": str(Path(d) / "usage.sqlite3"),
                                                           "MODEL_API_KEY": "", "META_MODEL_API_KEY": ""}))
        self.server = coach.server(0)
        self.worker = Thread(target=self.server.serve_forever, kwargs={"poll_interval": .025}, daemon=True)
        self.worker.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.worker.join)
        self.addCleanup(self.server.shutdown)

    def req(self, path, data=None, origin=None):
        conn = HTTPConnection("127.0.0.1", self.server.server_port, timeout=4)
        try:
            headers = {"Origin": origin or f"http://127.0.0.1:{self.server.server_port}", "Content-Type": "application/json"}
            conn.request("POST" if data is not None else "GET", path, json.dumps(data) if data is not None else None, headers)
            res = conn.getresponse()
            raw = res.read()
            return res.status, json.loads(raw) if res.getheader("Content-Type").startswith("application/json") else raw
        finally:
            conn.close()

    def test_get_and_offline_examples_never_contact_meta(self):
        with patch.object(coach, "live") as live:
            self.assertIn(b"Traceback Coach", self.req("/")[1])
            status = self.req("/api/status")[1]
            self.assertFalse(status["live"])
            for name in status["examples"]:
                response, card = self.req("/api/example", {"id": name})
                self.assertEqual(response, 200)
                self.assertEqual(card["source"], "Offline example")
                self.assertEqual(set(card["result"]), set(coach.LABELS))
            live.assert_not_called()
            self.assertFalse(coach.usage_path().exists())

    def test_preview_redacts_secrets_and_paths(self):
        r, p = self.req("/api/preview", {"trace": 'File "/Users/Amir/test.py", line 1\nBearer abc123\nKeyError',
                                         "code": 'api_key="abcdef"\nurl="https://me:secret@example.test/a"\nLLM_testcredential1234'})
        self.assertEqual(r, 200)
        actual = json.loads(p["payload"])
        self.assertIn('File "test.py"', actual["trace"])
        self.assertNotIn("Amir", p["payload"])
        for private in ("abc123", "abcdef", ":secret@", "LLM_testcredential1234"):
            self.assertNotIn(private, p["payload"])
        self.assertIn('[redacted]', actual["code"])

    def test_unconfigured_key_and_cross_origin(self):
        self.assertEqual(self.req("/api/analyze", {"token": "not-sent"})[0], 503)
        self.assertEqual(self.req("/api/preview", {"trace": "KeyError"}, "https://example.test")[0], 403)
        self.assertEqual(self.req("/api/preview", {"trace": ""})[0], 400)
        self.assertEqual(self.req("/api/preview", {"trace": "a"*6001})[0], 400)

    def test_live_http_flow_uses_the_exact_preview_once(self):
        data = {"trace": "ValueError: invalid input", "code": "int('abc')"}
        card = dict.fromkeys(coach.LABELS, "Test text.")
        self.env["MODEL_API_KEY"] = "test-only"
        with patch.object(coach, "live", return_value=(card, {"prompt_tokens": 10, "completion_tokens": 7})) as provider:
            first = self.req("/api/preview", data)[1]
            preview = self.req("/api/preview", data)[1]
            self.assertEqual(self.req("/api/analyze", {"token": first["token"]})[0], 409)
            r, result = self.req("/api/analyze", {"token": preview["token"], "trace": "change it"})
            self.assertEqual(r, 200)
            provider.assert_called_once_with(json.loads(preview["payload"]), "test-only")
            self.assertEqual(result["usage"], {"prompt_tokens": 10, "completion_tokens": 7})
            self.assertEqual(result["remaining"], 24)
            self.assertEqual(result["trace"]["request"], coach.model_request(data))
            self.assertEqual(result["trace"]["estimated_cost_usd"], .0000045)
            self.assertNotIn("test-only", json.dumps(result))
            self.assertEqual(self.req("/api/analyze", {"token": preview["token"]})[0], 409)

    def test_error_is_not_retried(self):
        self.env["MODEL_API_KEY"] = "test-only"
        with patch.object(coach, "live", side_effect=RuntimeError("No automatic retry was made.")) as provider:
            preview = self.req("/api/preview", {"trace": "KeyError"})[1]
            status, response = self.req("/api/analyze", {"token": preview["token"]})
            self.assertEqual(status, 502)
            self.assertEqual(response["remaining"], 24)
            provider.assert_called_once()

    def test_concurrent_budget_reservation_cannot_go_past_limit(self):
        coach.budget(True)
        def reserve(_):
            try:
                return coach.budget(True)
            except ValueError:
                return None
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(reserve, range(30)))
        self.assertEqual(sum(result is not None for result in results), 24)
        self.assertEqual(coach.budget(), 0)

    def test_model_payload_and_response_contract(self):
        data = {"trace": "KeyError", "code": ""}
        req = coach.model_request(data)
        self.assertEqual(req["model"], "muse-ember-1.0")
        self.assertFalse(req["store"])
        self.assertEqual(req["reasoning_effort"], "minimal")
        self.assertEqual(req["max_completion_tokens"], 600)
        self.assertEqual(json.loads(req["messages"][1]["content"]), data)
        answer = dict.fromkeys(coach.LABELS, "works")
        raw = {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(answer)}}]}
        self.assertEqual(coach.decode_response(raw), (answer, {}))
        raw["choices"][0]["finish_reason"] = "length"
        with self.assertRaises(ValueError):
            coach.decode_response(raw)

    def test_cost_receipt_handles_cache_and_missing_usage(self):
        source = {"trace": "KeyError", "code": ""}
        card = dict.fromkeys(coach.LABELS, "works")
        receipt = coach.evidence(source, card, {"prompt_tokens": 1000, "cached_tokens": 500, "completion_tokens": 200})
        self.assertEqual(receipt["estimated_cost_usd"], .000152)
        self.assertIsNone(coach.evidence(source, card, {})["estimated_cost_usd"])

if __name__ == "__main__":
    unittest.main()
