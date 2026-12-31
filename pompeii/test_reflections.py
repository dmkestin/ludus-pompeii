"""Offline checks using disposable schools and invented model replies."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import school as g
import serve
from histories import BLANK, GENERATED
from reflections import reflect, read_night


class ReflectionTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.clock = serve.Clock(Path(folder.name))

    def night(self):
        c = self.clock
        c.create(70, g.MODEL, 28, reflections=True)
        while c.s["phase"] != 7:
            actions, peers = g.choice_set(c.s)
            g.advance(c.s, ("Speak", peers[0] if peers else None, ""))
        serve.put(c.folder / c.key / "state.json", c.s)
        return c

    def test_off_by_default_and_rules_never_request_reflections(self):
        c = self.clock
        self.assertNotIn("reflections", c.s)
        for mode, value in [("Rules", True), (g.MODEL, "false"), (g.MODEL, 1)]:
            with self.assertRaises(ValueError):
                c.command(dict(op="new", seed=70, mode=mode, interval=28, reflections=value))
        c.create(70, "Rules", 28, BLANK)
        while c.s["phase"] != 7:
            g.advance(c.s)
        with patch("serve.reflect") as request:
            self.assertFalse(c.observe_one())
            request.assert_not_called()

    def test_individual_perspective(self):
        for population in (BLANK, GENERATED):
            s = g.fresh(70, population=population)
            for n in range(7):
                g.event(s, "School", f"detail-{n}")
            g.event(s, "Private", "whisper", [0, 1], [0, 1], quote="secret", private=True)
            with patch.object(g, "ask_gemma", return_value={"words": ""}) as request:
                for p in s["people"]:
                    reflect(1, p)
                    role, ctx, fields, _ = request.call_args.args
                    self.assertIn(p["name"], role)
                    self.assertEqual(list(fields), ["words"])
                    self.assertEqual(len(ctx["witnessed"]), 6)
                    self.assertNotIn("detail-0", str(ctx))
                    self.assertEqual("secret" in str(ctx), p["id"] in (0, 1))
                    self.assertEqual(ctx.get("private_history_at_entry"), p.get("history"))
                    if population == BLANK:
                        self.assertNotIn("private_history_at_entry", ctx)

    def test_silence_restart_and_inactive_fighters(self):
        c = self.night()
        c.s["people"][1]["status"] = "Dead"
        c.s["people"][2]["status"] = "Released"
        serve.put(c.folder / c.key / "state.json", c.s)
        with patch.object(g, "ask_gemma", return_value={"words": "  "}) as request:
            self.assertTrue(c.observe_one())
            c = serve.Clock(c.folder)
            self.assertEqual(c.night, [{"id": 0, "words": ""}])
            for _ in range(9):
                self.assertTrue(c.observe_one())
            self.assertFalse(c.observe_one())
            self.assertEqual(request.call_count, 10)
            self.assertEqual([row["id"] for row in c.night], [0, *range(3, 12)])
            self.assertEqual(c.night, read_night(c.folder / c.key, 1))
            key = c.key
            c.create(70, g.MODEL, 28, reflections=True)
            self.assertEqual(c.night, [])
            c.command(dict(op="resume", key=key))
            self.assertFalse(c.observe_one())

    def test_invalid_reply_does_not_become_silence(self):
        c = self.night()
        with patch.object(g.http.client, "HTTPConnection") as http:
            response = http.return_value.getresponse.return_value
            response.status = 200
            response.read.return_value = b'{"message":{"content":"{}"}}'
            with self.assertRaisesRegex(RuntimeError, "reflection"):
                c.observe_one()
            self.assertEqual(c.night, [])
            self.assertEqual(read_night(c.folder / c.key, 1), [])
            response.read.return_value = json.dumps({"message": {"content": '{"words":"retry"}'}}).encode()
            self.assertTrue(c.observe_one())
            self.assertEqual(c.night, [{"id": 0, "words": "retry"}])

    def test_no_feedback_or_export(self):
        c = self.night()
        control = copy.deepcopy(c.s)
        with patch.object(g, "ask_gemma", return_value={"words": "only-the-observer"}) as request:
            for _ in range(12):
                self.assertTrue(c.observe_one())
                self.assertNotIn("only-the-observer", str(request.call_args))
        self.assertEqual(c.s, control)
        view = Mock()
        view.valid.return_value = True
        with patch.object(serve, "clock", c, create=True):
            for path in ("/state", "/journal", "/schools", "/export"):
                view.path = path
                serve.View.do_GET(view)
                self.assertNotIn("only-the-observer", str(view.send.call_args))
            view.path = "/reflections?another-school&1"
            serve.View.do_GET(view)
            view.send_error.assert_called_once_with(404)
            view.path = f"/reflections?{c.key}&1"
            serve.View.do_GET(view)
            self.assertIn("only-the-observer", str(view.send.call_args))
        del control["reflections"]
        for s in (control, c.s):
            g.advance(s)
        self.assertEqual(g.brief(control), g.brief(c.s))
        self.assertFalse(c.observe_one())
