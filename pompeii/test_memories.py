"""Memory checks on disposable schools only."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import hybrid
import memories
import school as g
import serve
from histories import BLANK


def school():
    return g.fresh(70, "Rules", population=BLANK, rules="Hybrid", persistent=True)


class MemoryTests(unittest.TestCase):
    def test_private_recall_after_recent_events_expire(self):
        s = school()
        a = g.next_actor(s)
        b = g.choice_set(s)[1][0]
        g.advance(s, ("Whisper", b, "a-private-request", "old-private-aim"))
        g.advance(s, ("Reply", a, "a-private-reply"))
        for k in range(30):
            g.event(s, "School", f"Passing time {k}")
        s["people"][a]["priority"] = "a new aim"
        for p in s["people"]:
            s["queue"] = [dict(actor=p["id"])]
            ctx = g.brief(s)[1]
            self.assertNotIn("private-request", str(ctx["witnessed"]))
            self.assertNotIn("private_history_at_entry", ctx)
            self.assertEqual("a-private-request" in str(ctx), p["id"] in (a, b))
            self.assertEqual("a-private-reply" in str(ctx), p["id"] in (a, b))
            self.assertEqual("old-private-aim" in str(ctx), p["id"] == a)
        self.assertNotIn("old-private-aim", str(s["events"]))

    def test_budget_relevance_recent_duplicates_and_eligibility(self):
        s = school()
        i = g.next_actor(s)
        p = s["people"][i]
        other = g.choice_set(s)[1][0]
        p["priority"] = "Locate the messenger from Capua"
        g.event(s, "Private", "A promise.", [other, i], [other, i],
                quote="I can ask the messenger from Capua.", private=True)
        for k in range(60):
            g.event(s, "Private", "Another claim.", [other, i], [other, i],
                    quote=f"Test {k} " + "a" * 100, private=True)
        g.event(s, "Private", "Yesterday.", [other], [other],
                quote="secret messenger in Capua", private=True)
        g.event(s, "Voices", "Only just spoken.", [i], quote="recent news")
        recalled = memories.retrieve(s, p)
        self.assertIn("messenger from Capua", recalled[0])
        self.assertNotIn("recent news", str(recalled))
        self.assertNotIn("secret messenger", str(recalled))
        self.assertLessEqual(len(recalled), 6)
        self.assertLessEqual(len(json.dumps(recalled, ensure_ascii=False).encode()), memories.BUDGET)
        self.assertEqual(recalled, g.brief(s)[1]["earlier_memories"])
        g.advance(s, ("Listen", other, ""))
        self.assertEqual(p["last_recall"]["items"], recalled)

    def test_recruit_access_to_earlier_records(self):
        s = school()
        g.event(s, "Games", "previous-bout", [0, 1], memory_kind="Bout")
        self.assertEqual(s["memories"][-1]["kind"], "Bout")
        s["people"][0]["status"] = "Released"
        s["day"] = 15
        hybrid.open_cycle(s)
        p = s["people"][-1]
        s["queue"] = [dict(actor=p["id"])]
        p["study"] = 1
        self.assertNotIn("previous-bout", str(g.brief(s)))
        self.assertFalse(any(p["id"] in row["seen"] for row in s["memories"]))

    def test_disk_restart_archive_and_observer_boundaries(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        c = serve.Clock(root)
        c.command(dict(op="new", seed=70, mode="Rules", interval=14, rules="Hybrid", persistent=True))
        i = g.next_actor(c.s)
        other = g.choice_set(c.s)[1][0]
        c.commit(("Whisper", other, "earlier-words", "archive-only"))
        c.commit(("Reply", i, "a-reply"))
        while c.s["day"] < 3:
            c.commit(None)
        resumed = serve.Clock(root)
        self.assertEqual(c.s, resumed.s)
        self.assertTrue(next(row for row in resumed.archive() if row["key"] == c.key)["persistent"])
        self.assertTrue((root/c.key/"memory-00001.json").exists())
        self.assertNotIn("memories", resumed.data(None)["state"])
        self.assertNotIn("archive-only", str(resumed.history()))
        self.assertEqual(g.brief(c.s), g.brief(resumed.s))
        with patch.object(serve, "clock", resumed, create=True):
            def get(path):
                view = Mock(path=path)
                view.valid.return_value = True
                serve.View.do_GET(view)
                return view
            get("/memories?wrong&0").send_error.assert_called_once_with(404)
            get(f"/memories?{c.key}&9999").send_error.assert_called_once_with(404)
            for k in range(12):
                rows = get(f"/memories?{c.key}&{k}").send.call_args.args[0]
                self.assertEqual("earlier-words" in str(rows), k in (i, other))
                self.assertEqual("archive-only" in str(rows), k == i)
                self.assertFalse(any("seen" in row for row in rows))
            self.assertNotIn("archive-only", str(get("/export").send.call_args))

    def test_control_and_selection_across_cycles(self):
        with self.assertRaises(ValueError):
            g.fresh(70, persistent=True)
        a = school()
        b = g.fresh(70, "Rules", population=BLANK, rules="Hybrid")
        while a["day"] <= 15:
            if g.next_actor(a) is not None:
                self.assertNotIn("earlier_memories", g.brief(b)[1])
                if a["day"] == 10:
                    ctx = g.brief(a)[1]
                    self.assertEqual(ctx["next_selection_day"], 24)
                    self.assertEqual(ctx["selected_this_cycle"],
                                     any(g.next_actor(a) in pair for pair in a["qualifying"]))
            for s in (a, b):
                g.advance(s)
        self.assertEqual(a["results"], b["results"])
        self.assertEqual(a["events"], b["events"])
        self.assertEqual(a["calls"], b["calls"])
        self.assertNotIn("memories", b)
        self.assertTrue(any(r["kind"] == "Round" for r in a["memories"]))
