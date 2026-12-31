"""Offline concurrency tests. All credentials, responses and schools are disposable."""
import copy
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

import cloud
import school as g
import serve

MODEL = "gpt-6.2-sol"


class ParallelTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.folder = Path(folder)
        self.c = serve.Clock(self.folder)
        self.c.create(70, MODEL, 14, rules="Hybrid", reflections=True, persistent=True)
        self.c.meter.offline = False
        self.enterContext(patch("cloud.cloud_key.read", return_value="fake"))
        self.http = self.enterContext(patch("cloud.http.client.HTTPSConnection"))

    def run_cloud(self, **kw):
        c = self.c
        c.command(dict(dict(op="run", cloudModel=MODEL, cloudSchool=c.key, limit=1000,
                            parallel=True, days=1), **kw))

    def tick(self):
        self.c.when = 0
        with patch("serve.time.sleep", side_effect=[None, StopIteration]), self.assertRaises(StopIteration):
            self.c.loop()

    def advance_until(self, condition):
        c = self.c
        while not condition(c.s):
            if g.next_actor(c.s) is None:
                c.commit(None)
            else:
                c.commit(("Guard" if c.s["duel"] else "Listen", g.choice_set(c.s)[1][0], ""))

    def test_control_scope_and_single_step(self):
        c = self.c
        with self.assertRaises(ValueError):
            self.run_cloud(op="step")
        with self.assertRaises(ValueError):
            self.run_cloud(parallel=8)
        self.advance_until(lambda s: s["duel"])
        self.run_cloud(op="step", parallel=False)
        with patch.object(c.meter, "ask", side_effect=lambda key, model, role, ctx, fields:
                          dict(action="Guard", target=ctx["company"][0], words="")) as ask:
            self.tick()
            self.assertEqual(ask.call_count, 1)
            self.assertIsNotNone(c.s["duel"]["sealed"])
            self.run_cloud()
            self.assertEqual(c.parallel_group(), [])
        c.command({"op": "pause"})
        for mode, rules in [(MODEL, "Classic"), (g.MODEL, "Hybrid"), ("Rules", "Hybrid")]:
            c.create(70, mode, 14, rules=rules)
            with self.assertRaises(ValueError):
                self.run_cloud()
        self.http.assert_not_called()

    def test_two_simultaneous_decisions_match_serial_in_reverse_order(self):
        c = self.c
        self.run_cloud()
        self.assertEqual(c.parallel_group(), [])
        self.advance_until(lambda s: s["duel"])
        first, second = c.s["duel"]["ids"]
        serial = copy.deepcopy(c.s)
        names = g.school_names(serial)
        prompts = {}
        for actor, action in [(first, "Strike"), (second, "Guard")]:
            role, ctx, _, peers = g.brief(serial)
            prompts[names[actor]] = (role, ctx)
            g.advance(serial, (action, peers[0], "secret-" + action))
        both = threading.Barrier(2, timeout=4)
        saved = threading.Event()
        commit = c.commit

        def record(result, actor):
            if actor == second:
                commit(result, actor)
                self.assertNotIn("secret-Guard", json.dumps(c.data(None)))
                self.assertEqual(c.s["duel"]["actor"], first)
                saved.set()
            else:
                commit(result, actor)

        def respond(key, model, role, ctx, fields):
            self.assertEqual((role, ctx), prompts[ctx["you"]])
            both.wait()
            if ctx["you"] == names[first]:
                self.assertTrue(saved.wait(4))
                action = "Strike"
            else:
                with c.lock:
                    c.command({"op": "pause"})
                action = "Guard"
            return dict(action=action, target=ctx["company"][0], words="secret-" + action)

        with patch.object(c, "commit", side_effect=record), patch.object(c.meter, "ask", side_effect=respond):
            self.tick()
        self.assertFalse(c.running or c.busy or c.error, c.error)
        self.assertEqual(c.s, serial)
        self.assertEqual(c.load(c.key), serial)

    def test_failed_first_fighter_restarts_without_repeating_success(self):
        self.advance_until(lambda s: s["duel"])
        c = self.c
        self.run_cloud()
        before = g.brief(c.s)
        second = c.s["duel"]["ids"][1]
        name = c.s["people"][second]["name"]

        def respond(key, model, role, ctx, fields):
            if ctx["you"] != name:
                raise RuntimeError("simulated failure")
            return dict(action="Strike", target=ctx["company"][0], words="unrevealed")

        with patch.object(c.meter, "ask", side_effect=respond), patch("builtins.print"):
            self.tick()
        self.assertFalse(c.running)
        self.assertIn("simulated failure", c.error)
        c = self.c = serve.Clock(self.folder)
        c.meter.offline = False
        self.assertEqual(g.brief(c.s), before)
        self.assertNotIn("unrevealed", json.dumps(c.data(None)))
        self.run_cloud()
        with patch.object(c.meter, "ask", return_value=dict(action="Guard", target=name, words="")) as ask:
            self.tick()
        self.assertEqual(ask.call_count, 1)
        self.assertEqual(c.s["duel"]["log"], [["Guard", "Strike"]])

    def test_four_reflections_save_successes_once_and_meter_all(self):
        self.advance_until(lambda s: s["phase"] == 7)
        c = self.c
        self.run_cloud()
        four = threading.Barrier(4, timeout=4)
        names = g.school_names(c.s)
        def connection(*args, **kwargs):
            client = Mock()
            def request(method, path, body, headers):
                ctx = json.loads(json.loads(body)["input"])
                self.assertNotIn("observer-only", str(ctx))
                self.assertNotIn("earlier_memories", ctx)
                four.wait()
                if ctx["name"] == names[1]:
                    raise TimeoutError()
                reply = client.getresponse.return_value
                reply.status = 200
                reply.read.return_value = json.dumps(dict(status="completed",
                    usage=dict(input_tokens=100, output_tokens=20),
                    output=[dict(type="message", content=[dict(type="output_text",
                            text=json.dumps(dict(words="observer-only")))])])).encode()
            client.request.side_effect = request
            return client
        self.http.side_effect = connection
        with patch("builtins.print"):
            self.tick()
        self.assertFalse(c.running)
        self.assertIn("uncertain", c.error)
        self.assertEqual(self.http.call_count, 4)
        self.assertNotIn("observer-only", str(c.data(None)))
        restored = serve.Clock(self.folder)
        self.assertEqual([row["id"] for row in restored.night], [0, 2, 3])
        self.assertEqual([p["id"] for p in restored.night_queue()][:4], [1, 4, 5, 6])
        totals = restored.info()["cloud"]["school"]
        self.assertEqual((totals["requests"], totals["spent"]), (4, 1200))
        self.assertGreater(totals["held"], 0)

    def test_reservations_share_limit(self):
        self.advance_until(lambda s: s["phase"] == 7)
        self.run_cloud(limit=2)
        self.http.return_value.request.side_effect = TimeoutError()
        with patch("builtins.print"):
            self.tick()
        totals = self.c.info()["cloud"]["school"]
        self.assertEqual(totals["requests"], 1)
        self.assertEqual(self.http.call_count, 1)
        self.assertLessEqual(totals["held"], 20000)
        self.assertFalse(self.c.running)
