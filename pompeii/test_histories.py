"""No model or player saves needed for these tests."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import school as g
from histories import BLANK, GENERATED, ORIGINAL, roster
from serve import Clock


class HistoryTests(unittest.TestCase):
    def test_originals(self):
        s = g.fresh(70)
        self.assertEqual(s["population"], ORIGINAL)
        self.assertEqual(g.school_names(s), g.NAMES)
        self.assertEqual([p["style"] for p in s["people"]], g.CLASSES)
        self.assertEqual([p["history"]["age"] for p in s["people"]],
                         [26, 32, 29, 23, 30, 34, 19, 36, 25, 24, 28, 31])
        self.assertIn("kilns", s["people"][0]["history"]["story"])
        self.assertIn("fullery", s["people"][11]["history"]["story"])
        self.assertEqual(s["ties"], {})
        self.assertEqual(roster(ORIGINAL, 1), roster(ORIGINAL, 2))

    def test_generated_roster_is_independent_of_school_randomness(self):
        def cast(seed, number):
            s = g.fresh(seed, "Rules", population=GENERATED, roster_seed=number)
            return [(p["name"], p["history"]) for p in s["people"]]
        self.assertEqual(cast(70, 0), cast(71, 0))
        self.assertNotEqual(cast(70, 0), cast(70, 1))
        for number in range(50):
            people = cast(12, number)
            self.assertEqual(len({name for name, _ in people}), 12)
            self.assertEqual(sum(h["status"] == "Enslaved" for _, h in people), 8)
            self.assertTrue(all(19 <= h["age"] <= 36 and h["story"] for _, h in people))

    def test_private_history_on_all_turn_types(self):
        for population in (ORIGINAL, GENERATED):
            s = g.fresh(70, "Rules", population=population)
            for p in s["people"]:
                p["history"]["story"] = f"private-{p['id']}-detail"
            seen = set()
            while s["day"] <= 3:
                i = g.next_actor(s)
                if i is None:
                    g.advance(s)
                    continue
                kind = "arena" if s["duel"] else "response" if "offer" in s["queue"][0] else "daily"
                seen.add(kind)
                role, context, actions, peers = g.brief(s)
                self.assertEqual(context["private_history_at_entry"], s["people"][i]["history"])
                self.assertEqual((role + json.dumps(context)).count("private-"), 1)
                if s["turn"] == 0:
                    g.advance(s, ("Whisper", peers[0], "Good morning."))
                else:
                    g.advance(s)
            self.assertEqual(seen, {"daily", "response", "arena"})
            self.assertNotIn("private-", json.dumps(s["events"]))
            self.assertNotIn("private-", json.dumps([p["memory"] for p in s["people"]]))

    def test_generated_names_in_model_exchange(self):
        s = g.fresh(70, population=GENERATED, roster_seed=51)
        names = g.school_names(s)
        actor = g.next_actor(s)
        target = g.choice_set(s)[1][0]
        with patch.object(g.http.client, "HTTPConnection") as http:
            reply = http.return_value.getresponse.return_value
            reply.status = 200
            choice = dict(target=names[target], action="Whisper", words="Listen.")
            reply.read.return_value = json.dumps({"message":{"content":json.dumps(choice)}}).encode()
            g.advance(s)
            payload = json.loads(http.return_value.request.call_args.args[2])
            self.assertIn(names[target], payload["format"]["properties"]["target"]["enum"])
        role, context, _, _ = g.brief(s)
        self.assertIn("Answer " + names[actor], role)
        self.assertEqual(context["prior_contacts"][0][:2], [names[actor], names[target]])
        self.assertEqual(context["bill"], [names[k] for k in s["pair"]])
        g.advance(s, ("Reply", actor, "I hear you."))
        self.assertIn(names[actor], s["events"][-1]["text"])

    def test_rules_only_and_blank_slate(self):
        blank = g.fresh(70, "Rules", population=BLANK)
        fixed = g.fresh(70, "Rules", population=ORIGINAL)
        generated = g.fresh(70, "Rules", population=GENERATED, roster_seed=1)
        while blank["day"] < 31:
            if g.next_actor(blank) is not None:
                self.assertNotIn("private_history_at_entry", g.brief(blank)[1])
                self.assertEqual(g.choice_set(blank), g.choice_set(generated))
            for s in (blank, fixed, generated):
                g.advance(s)
        self.assertEqual(blank["results"], generated["results"])
        self.assertEqual(blank["ties"], generated["ties"])
        for p in fixed["people"]:
            del p["history"]
        fixed["population"] = BLANK
        self.assertEqual(blank, fixed)

    def test_earlier_trial_has_no_invented_biographies(self):
        path = next((Path(__file__).parent / "examples").glob("School-*/state.json"))
        s = json.loads(path.read_text(encoding="utf8"))
        self.assertNotIn("population", s)
        self.assertNotIn("private_history_at_entry", g.brief(s)[1])
        self.assertFalse(any("history" in p for p in s["people"]))

    def test_resume_and_validate(self):
        with tempfile.TemporaryDirectory() as folder:
            clock = Clock(Path(folder))
            cmd = dict(op="new", mode="Rules", seed=70, interval=28, population=GENERATED)
            clock.command(dict(cmd, roster_seed=0))
            saved = clock.key
            expected = clock.s
            self.assertEqual(Clock(Path(folder)).s, expected)
            clock.command(dict(cmd, population=BLANK))
            for invalid in (dict(population="unknown"), dict(roster_seed=-1),
                            dict(roster_seed=10_000_000), dict(roster_seed=True)):
                with self.assertRaises(ValueError):
                    clock.command(dict(cmd, **invalid))
            self.assertEqual(len(clock.archive()), 3)
            clock.command(dict(op="resume", key=saved))
            self.assertEqual(clock.s, expected)
            rows = {row["key"]: row for row in clock.archive()}
            self.assertEqual(rows[saved]["roster_seed"], 0)
            self.assertEqual(rows[saved]["population"], GENERATED)
