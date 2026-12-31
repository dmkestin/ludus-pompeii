"""Disposable schools only. No service, credentials or saves are needed."""
import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

import hybrid
import school as g
from histories import BLANK, GENERATED
from reflections import reflect
from serve import Clock, put


def school(seed=70, **kw):
    return g.fresh(seed, mode="Rules", rules="Hybrid", **kw)


def until(s, predicate):
    for _ in range(2000):
        if predicate():
            return
        g.advance(s)
    raise AssertionError("School did not reach the expected turn")


def choose(s, action, words=""):
    g.advance(s, (action, g.choice_set(s)[1][0], words))


class HybridTests(unittest.TestCase):
    def test_calendar_and_legal_finals(self):
        for seed in range(12):
            s = school(seed)
            self.assertEqual([f["day"] for f in s["fixtures"]], sorted(list(range(1, 10)) * 2))
            self.assertEqual(Counter(i for f in s["fixtures"] for i in f["ids"]), {i: 3 for i in range(12)})
            self.assertEqual(len({tuple(sorted(f["ids"])) for f in s["fixtures"]}), 18)
            until(s, lambda: s["day"] == 10)
            field = [i for pair in s["qualifying"] for i in pair]
            self.assertEqual(len(set(field)), 8)
            self.assertEqual(sum(p["wins"] for p in s["people"]), 0)
            self.assertEqual(len(g.living(s)), 12)
            until(s, lambda: s["day"] == 14)
            finalists = s["finalists"][:]
            self.assertEqual(len(set(finalists)), 4)
            self.assertTrue(set(finalists) <= set(field))
            self.assertFalse(any(p["wins"] for p in s["people"]))
            until(s, lambda: s["day"] == 15)
            finals = [r for r in s["results"] if r["kind"] == "Arena"]
            self.assertEqual([i for r in finals for i in r["ids"]], finalists)
            for r in finals:
                self.assertIn({s["people"][i]["style"] for i in r["ids"]}, g.PAIRS)
            self.assertEqual(len(g.living(s)), 12)
            self.assertEqual(s["games"], 28)
            self.assertNotIn("bread", json.dumps(s["events"]).lower())

    def test_private_priority_and_whispers(self):
        s = school()
        actor, peer = g.next_actor(s), g.choice_set(s)[1][0]
        ask = Mock(return_value=dict(action="Whisper", target=g.school_names(s)[peer],
                                     words="visible-to-two", priority="visible-to-one"))
        g.advance(s, g.infer(s, ask))
        role, ctx, schema = ask.call_args.args
        self.assertIn("priority", schema)
        self.assertNotIn("You want to live", role)
        self.assertNotIn("bread", ctx)
        self.assertNotIn("visible-to-one", str(g.brief(s)))
        self.assertIn("visible-to-two", str(g.brief(s)))
        choose(s, "Reply", "reply-to-two")
        while s["day"] == 1:
            if g.next_actor(s) is not None:
                p = g.next_actor(s)
                brief = str(g.brief(s))
                self.assertEqual("visible-to-one" in brief, p == actor)
                if p not in (actor, peer):
                    self.assertNotIn("visible-to-two", brief)
                    self.assertNotIn("reply-to-two", brief)
                self.assertNotIn("Offer bread", brief)
                self.assertNotIn("Ask for food", brief)
            g.advance(s)
        self.assertNotIn("visible-to-one", str(s["events"]))
        until(s, lambda: g.next_actor(s) == actor and hybrid.morning_choice(s))
        self.assertEqual(g.brief(s)[1]["own_priority"], "visible-to-one")
        g.advance(s, ("Listen", g.choice_set(s)[1][0], "", ""))
        self.assertEqual(s["people"][actor]["priority"], "")
        ask = Mock(return_value={"words": ""})
        reflect(2, s["people"][actor], ask)
        self.assertNotIn("bread", ask.call_args.args[1])

    def test_sealed_round_pauses_and_resumes(self):
        with TemporaryDirectory() as folder:
            c = Clock(Path(folder))
            c.command(dict(op="new", rules="Hybrid", seed=70, interval=14, mode="Rules"))
            s = c.s
            until(s, lambda: s["duel"])
            alt = json.loads(json.dumps(s))
            choose(s, "Strike", "unrevealed")
            choose(alt, "Guard", "different")
            self.assertEqual(g.brief(s), g.brief(alt))
            self.assertNotIn("unrevealed", str(c.data(None)))
            self.assertNotIn("unrevealed", str(c.history()))
            put(c.folder/c.key/"state.json", s)
            restored = Clock(Path(folder)).s
            with self.assertRaises(ValueError):
                g.advance(restored, ("Win", 99, "bad"))
            self.assertEqual(restored, s)
            for state in (s, restored):
                choose(state, "Guard")
            self.assertEqual(restored, s)
            self.assertIn("unrevealed", str(s["events"]))

    def test_challenges_need_consent(self):
        for answer in ("Accept", "Decline"):
            s = school()
            until(s, lambda: s["phase"] == 6)
            choose(s, "Challenge")
            self.assertEqual(g.choice_set(s)[0], ["Accept", "Decline"])
            choose(s, answer)
            if answer == "Decline":
                self.assertIsNone(s["duel"])
                self.assertFalse(s["challenge_used"])
            else:
                self.assertEqual(s["duel"]["kind"], "Challenge")
                choose(s, "Guard")
                choose(s, "Yield")
                self.assertNotIn("Challenge", g.choice_set(s)[0])
                self.assertEqual(s["results"][-1]["kind"], "Challenge")

    def test_opponent_recall_and_ties(self):
        s = school()
        until(s, lambda: s["duel"])
        a, b = s["duel"]["ids"]
        for _ in range(6):
            choose(s, "Guard")
        self.assertIsNone(s["results"][0]["win"])
        self.assertIn("Guard, Guard, Guard", str(hybrid.recalled(s, s["people"][a], b)))
        until(s, lambda: s["day"] == 11 and s["duel"])
        first = s["duel"]["ids"][0]
        for _ in range(10):
            choose(s, "Guard")
        self.assertEqual(s["finalists"], [first])
        self.assertEqual(s["people"][first]["wins"], 0)

    def test_recruits_keep_distinct_ids_and_no_old_memories(self):
        s = school(population=BLANK)
        until(s, lambda: s["day"] == 14 and s["duel"])
        a, b = s["duel"]["ids"]
        veteran = s["people"][a]
        veteran["wins"] = 3
        choose(s, "Guard")
        choose(s, "Yield")
        self.assertEqual(veteran["status"], "Released")
        until(s, lambda: s["day"] == 15)
        new = s["people"][veteran["successor"]]
        self.assertNotEqual(new["name"], veteran["name"])
        self.assertEqual(new["style"], veteran["style"])
        self.assertNotIn("history", new)
        self.assertEqual(hybrid.recalled(s, new, b), [])
        self.assertEqual(new["wins"], 0)
        self.assertNotIn(a, s["order"])
        self.assertEqual(len(set(g.school_names(s))), len(s["people"]))

    def test_blank_control_and_generated_population(self):
        s = school(population=BLANK)
        other = school(population=GENERATED, roster_seed=99)
        while s["day"] < 16:
            if g.next_actor(s) is not None:
                self.assertNotIn("private_history_at_entry", g.brief(s)[1])
                self.assertEqual(g.choice_set(s), g.choice_set(other))
                p = other["people"][g.next_actor(other)]
                self.assertEqual(g.brief(other)[1]["private_history_at_entry"], p["history"])
            for state in [s, other]:
                g.advance(state)
        # Verdict text includes the winner's school name, which differs by cast.
        for a, b in zip(s["results"], other["results"], strict=True):
            self.assertEqual({**a, "verdict": ""}, {**b, "verdict": ""})
        self.assertIn("Offer bread", g.choice_set(g.fresh(70, population=BLANK))[0])
        with self.assertRaises(ValueError):
            g.fresh(70, rules="Unknown")
