"""Offline only. Never read the user's credential or connect to OpenAI."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import cloud
import school as g
import serve
from histories import BLANK, GENERATED


MODEL = "gpt-6.2-sol"
SECRET = "sk-fictional-credential-for-unit-tests"


class CloudTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.c = serve.Clock(self.folder)
        self.key = self.enterContext(patch("cloud.cloud_key.read", return_value=SECRET))
        self.http = self.enterContext(patch("cloud.http.client.HTTPSConnection"))
        self.conn = self.http.return_value
        self.response = self.conn.getresponse.return_value
        self.response.status = 200

    def enable_fake(self):
        self.c.meter.offline = False

    def approval(self, **kwargs):
        body = dict(op="step", cloudSchool=self.c.key, cloudModel=self.c.s["mode"], limit=1000)
        self.c.command({**body, **kwargs})

    def answer(self, obj):
        self.response.read.return_value = json.dumps({
            "status": "completed", "usage": {"input_tokens": 1100, "output_tokens": 80},
            "output": [{"type": "reasoning"}, {"type": "message", "content": [
                {"type": "output_text", "text": json.dumps(obj)}]}]
        }).encode()

    def test_defaults_test_server_and_consent(self):
        self.assertIsNone(self.c.cloud_request())
        self.assertFalse(self.c.meter.path.exists())
        with self.assertRaises(ValueError):
            self.c.create(70, "other", 28)
        self.c.create(70, MODEL, 28)
        with self.assertRaisesRegex(ValueError, "Test schools"):
            self.approval()
        self.enable_fake()
        for invalid in [dict(cloudSchool="other"), dict(cloudModel="other"),
                        dict(limit=0), dict(limit=True), dict(limit=1.5)]:
            with self.assertRaises(ValueError):
                self.approval(**invalid)
        self.key.assert_not_called()
        self.key.return_value = None
        with self.assertRaisesRegex(ValueError, "Set up OpenAI"):
            self.approval()
        self.assertFalse(self.c.ticket)
        self.http.assert_not_called()

    def test_request_is_one_perspective_and_only_to_openai(self):
        self.enable_fake()
        for model in cloud.MODELS:
            self.c.create(70, model, 28, GENERATED, 99)
            self.approval()
            self.c.ticket = 0
            s = self.c.s
            role, ctx, actions, peers = g.brief(s)
            name = g.school_names(s)[peers[0]]
            self.answer(dict(words="Hello.", action="Whisper", target=name))
            choice = g.infer(s, self.c.cloud_request())
            self.assertEqual(choice, ("Whisper", peers[0], "Hello."))
            self.http.assert_called_with("api.openai.com", timeout=120)
            method, path, raw, headers = self.conn.request.call_args.args
            self.assertEqual((method, path), ("POST", "/v1/responses"))
            self.assertEqual(headers["Authorization"], "Bearer " + SECRET)
            body = json.loads(raw)
            self.assertEqual(body["instructions"], role)
            self.assertEqual(json.loads(body["input"]), ctx)
            self.assertEqual(body["model"], model)
            self.assertIs(body["store"], False)
            self.assertNotIn("previous_response_id", body)
            fmt = body["text"]["format"]
            self.assertTrue(fmt["strict"])
            self.assertFalse(fmt["schema"]["additionalProperties"])
            self.assertEqual(fmt["schema"]["properties"]["action"]["enum"], actions)
            g.advance(s, choice)
            self.assertNotIn(SECRET, json.dumps(self.c.data(None)))
        for path in self.folder.rglob("*.json"):
            self.assertNotIn(SECRET, path.read_text(encoding="utf8"))

    def test_hybrid_one_request_per_decision_and_sealed_choices(self):
        self.enable_fake()
        self.c.create(70, MODEL, 14, rules="Hybrid")
        self.approval()
        self.c.ticket = 0
        s = self.c.s
        first = g.next_actor(s)
        while not s["results"]:
            _, context, _, peers = g.brief(s)
            obj = dict(words="", target=g.school_names(s)[peers[0]], action="Listen")
            if s["duel"]:
                obj.update(action="Guard", words="sealed-choice" if not s["duel"]["sealed"] else "")
                if s["duel"]["sealed"] and not s["duel"]["moves"]:
                    self.assertNotIn("sealed-choice", str(context))
            else:
                obj.update(priority="own-aim" if g.next_actor(s) == first else "")
            if g.next_actor(s) != first:
                self.assertNotIn("own-aim", str(context))
            self.answer(obj)
            g.advance(s, g.infer(s, self.c.cloud_request()))
        self.assertEqual(self.conn.request.call_count, 18)
        self.assertEqual(self.c.info()["cloud"]["school"]["requests"], s["calls"])
        self.assertNotIn("own-aim", str(self.c.history()))

    def test_night_and_shared_limit_across_schools_and_restart(self):
        self.enable_fake()
        c = self.c
        c.create(70, MODEL, 28, BLANK, reflections=True)
        self.approval(limit=2)
        c.s["phase"] = 7
        self.answer({"words": "observer only"})
        self.assertTrue(c.observe_one())
        self.assertNotIn("observer only", str(c.s))
        raw = self.conn.request.call_args.args[2]
        self.assertNotIn(b"private_history_at_entry", raw)
        self.assertNotIn(b"observer only", raw)
        self.assertEqual(c.info()["cloud"]["spent"], 3000)
        c.create(70, MODEL, 28)
        other = serve.Clock(self.folder)
        other.meter.offline = False
        self.assertEqual(other.info()["cloud"]["limit"], 2)
        self.assertEqual(other.info()["cloud"]["spent"], 3000)
        self.assertEqual(other.info()["cloud"]["school"]["spent"], 0)
        with self.assertRaisesRegex(RuntimeError, "paused"):
            g.infer(other.s, other.cloud_request())
        self.assertEqual(self.conn.request.call_count, 1)

    def test_failure_and_incomplete_usage(self):
        self.enable_fake()
        c = self.c
        c.create(70, MODEL, 28)
        self.approval()
        self.response.status = 401
        self.response.read.return_value = SECRET.encode()
        with self.assertRaisesRegex(RuntimeError, "401. Authentication failed") as ex:
            g.infer(c.s, c.cloud_request())
        self.assertNotIn(SECRET, str(ex.exception))
        self.assertEqual(c.info()["cloud"]["held"], 0)
        self.response.status = 200
        self.answer({"words": "illegal", "target": "Unknown", "action": "Fly"})
        with self.assertRaisesRegex(RuntimeError, "incomplete"):
            g.infer(c.s, c.cloud_request())
        self.assertEqual(c.info()["cloud"]["spent"], 3000)
        self.conn.getresponse.side_effect = TimeoutError(SECRET)
        with self.assertRaisesRegex(RuntimeError, "reserved") as ex:
            g.infer(c.s, c.cloud_request())
        self.assertNotIn(SECRET, str(ex.exception))
        restarted = serve.Clock(self.folder)
        self.assertGreater(restarted.info()["cloud"]["held"], 0)
        self.assertEqual(restarted.s["turn"], 0)
        self.assertEqual(self.conn.request.call_count, 3)

    def test_rejection_reasons_only_use_safe_text(self):
        cases = [
            (401, "invalid_api_key", "Incorrect API key provided", "invalid API key"),
            (401, "invalid_api_key", "This API key has expired", "key expired"),
            (401, "api_key_revoked", "", "key revoked"),
            (401, None, "You must be a member of an organization", "Organization access"),
            (401, "invalid_project", "", "Project access"),
            (401, None, "IP not authorized", "Network address blocked"),
            (401, None, "You didn't provide an API key", "did not receive"),
            (401, None, "Missing scopes: model.request", "model.request"),
            (403, "insufficient_permissions", "", "Missing permission"),
            (404, "model_not_found", "", "Model unavailable"),
            (429, "credit_balance_exhausted", "", "credits exhausted"),
            (429, "insufficient_quota", "", "quota exhausted"),
            (429, "api_key_spend_limit_exceeded", "", "Monthly key limit"),
            (429, "project_spend_limit_exceeded", "", "Project spending limit"),
            (429, "organization_spend_limit_exceeded", "", "Organization spending limit"),
            (429, "rate_limit_exceeded", "", "Wait before trying"),
            (429, None, "", "Wait before trying"),
        ]
        self.response.getheader.return_value = "req_" + SECRET
        for status, code, message, expected in cases:
            with self.subTest(status=status, code=code, message=message):
                self.response.status = status
                error = dict(code=code, type="rate_limit_error" if status == 429 else SECRET,
                             message=message + " " + SECRET, param=SECRET)
                self.response.read.return_value = json.dumps({"error": error}).encode()
                result = cloud.rejection_message(self.response)
                self.assertIn(expected, result)
                self.assertNotIn(SECRET, result)

    def test_unreadable_rejection_keeps_status_without_guessing(self):
        self.enable_fake()
        c = self.c
        c.create(70, MODEL, 28)
        self.approval()
        self.response.status = 401
        self.response.read.side_effect = [
            TimeoutError(SECRET), b"<html>Proxy error</html>", b'{"error":null}',
            json.dumps({"error": dict(code=SECRET, type=[], message={})}).encode(),
            json.dumps({"error": dict(code="unknown", message=SECRET)}).encode()
        ]
        for _ in range(5):
            with self.assertRaises(RuntimeError) as ex:
                g.infer(c.s, c.cloud_request())
            self.assertEqual(str(ex.exception), "OpenAI 401. " + cloud.REJECTIONS[401])
            self.assertEqual(c.info()["cloud"]["held"], 0)
        self.assertEqual(self.conn.request.call_count, 5)

    def test_permission_failure_pauses_clock_and_redacts_console_and_browser(self):
        self.enable_fake()
        c = self.c
        c.create(70, MODEL, 28)
        self.approval(op="run")
        self.response.status = 401
        request_id = "req_" + "0123456789abcdef" * 2
        self.response.getheader.return_value = request_id
        self.response.read.return_value = json.dumps({"error": {
            "code": None, "type": "invalid_request_error",
            "message": f"Missing scopes: api.responses.write. {SECRET} private-whisper"
        }}).encode()
        with patch("serve.time.sleep", side_effect=[None, StopIteration]), \
                patch("builtins.print") as output, self.assertRaises(StopIteration):
            c.loop()
        self.assertIn("Responses → Write", c.error)
        self.assertIn(request_id, c.error)
        self.response.read.assert_called_once_with(16384)
        self.assertFalse(c.running or c.busy)
        self.assertEqual(c.s, c.load(c.key))
        self.assertEqual(self.conn.request.call_count, 1)
        self.assertEqual(c.info()["cloud"]["held"], 0)
        self.assertEqual(c.info()["cloud"]["spent"], 0)
        for surface in (str(output.call_args), json.dumps(c.data(None)),
                        c.meter.path.read_text(encoding="utf8")):
            self.assertNotIn(SECRET, surface)
            self.assertNotIn("private-whisper", surface)

    def test_clock_charges_one_full_day_and_keeps_reflections_separate(self):
        self.enable_fake()
        c = self.c
        c.create(70, MODEL, 28, reflections=True)
        c.command(dict(op="speed", speed=4))
        self.approval(op="run", days=1)

        def respond(method, path, body, headers):
            self.assertNotIn(b"private-night", body)
            fields = json.loads(body)["text"]["format"]["schema"]["properties"]
            if "action" in fields:
                self.answer(dict(words="Good day.", action="Speak", target=fields["target"]["enum"][0]))
            else:
                self.answer({"words": "private-night"})

        class ClockDone(Exception):
            pass

        def tick(_):
            if not c.running or self.conn.request.call_count > 24:
                raise ClockDone()

        self.conn.request.side_effect = respond
        with patch("serve.time.sleep", side_effect=tick), self.assertRaises(ClockDone):
            c.loop()
        self.assertFalse(c.error)
        self.assertEqual((c.s["day"], c.s["calls"]), (2, 12))
        self.assertFalse(c.running)
        self.assertEqual(self.conn.request.call_count, 24)
        self.assertNotIn("private-night", str(c.history()))
        self.assertNotIn("private-night", str(c.s))
        resumed = serve.Clock(self.folder)
        self.assertEqual(resumed.s, c.s)
        self.assertEqual(resumed.info()["cloud"]["school"],
                         dict(requests=24, held=0, spent=72000, inputs=26400, outputs=1920))
        self.assertEqual(len(serve.read_night(c.folder / c.key, 1)), 12)

    def test_unreadable_usage_cannot_reset_limit(self):
        self.c.create(70, MODEL, 28)
        for contents in ("{}", "not-json"):
            self.c.meter.path.write_text(contents)
            self.c = serve.Clock(self.folder)
            self.enable_fake()
            with self.assertRaisesRegex(ValueError, "usage record"):
                self.approval()
            self.assertEqual(self.c.meter.path.read_text(), contents)
        self.http.assert_not_called()
