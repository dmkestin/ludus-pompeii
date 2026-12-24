"""Offline checks. From the pompeii folder run py -B -m unittest -v."""
from pathlib import Path
import tempfile
import unittest
import json
import random
import school as g
from serve import Clock

class SchoolTests(unittest.TestCase):
    def test_whisper(self):
        s=g.fresh(70)
        i=g.next_actor(s)
        b=g.choice_set(s)[1][0]
        g.advance(s,("Whisper",b,"A private test."))
        self.assertEqual(g.next_actor(s),b)
        self.assertIn("A private test.",str(g.brief(s)))
        g.advance(s,("Reply",i,"A quiet answer."))
        for p in s["people"]:
            self.assertEqual("A quiet answer." in str(p["memory"]),p["id"] in [i,b])
            self.assertEqual("A private test." in str(p["memory"]),p["id"] in [i,b])

    def test_choice_integrity(self):
        s=g.fresh(70)
        snapshot=json.dumps(s)
        for move in (("Whisper",99,"No"),("Win",None,"Victory"),("Speak",0,23)):
            with self.assertRaises(ValueError): g.advance(s,move)
            self.assertEqual(snapshot,json.dumps(s))

    def test_consent(self):
        for answer in ("Accept","Decline"):
            s=g.fresh(2)
            i=g.next_actor(s)
            b=g.choice_set(s)[1][0]
            g.advance(s,("Offer bread",b,"Would you like some?"))
            self.assertEqual(s["people"][i]["bread"],2)
            g.advance(s,(answer,i,""))
            self.assertEqual(s["people"][i]["bread"],2-int(answer=="Accept"))
            self.assertEqual(s["people"][b]["bread"],2+int(answer=="Accept"))

    def test_equal_guard_draw(self):
        s=g.fresh(70,"Rules")
        while not s["duel"]:g.advance(s)
        while s["duel"]:
            g.advance(s,("Guard",g.choice_set(s)[1][0],""))
        self.assertEqual(s["results"][0]["reason"],"draw")
        self.assertEqual(sum(p["wins"] for p in s["people"]),0)

    def test_yield_and_rudis(self):
        s=g.fresh(5,"Rules")
        while not s["duel"]:g.advance(s)
        j=g.choice_set(s)[1][0]
        s["people"][j].update(wins=3,renown=9)
        g.advance(s,("Yield",j,"I yield."))
        self.assertEqual(s["people"][j]["status"],"Released")
        self.assertEqual(s["results"][0]["reason"],"surrender")
        self.assertNotIn(j,[x["actor"] for x in s["queue"]])

    def test_day_clock(self):
        s=g.fresh(70,"Rules")
        visited=[]
        while s["day"]==1:
            if s["queue"] and "offer" not in s["queue"][0]:visited.append(g.next_actor(s))
            g.advance(s)
        self.assertEqual(sorted(visited),list(range(12)))

    def test_archive_and_resume(self):
        with tempfile.TemporaryDirectory() as folder:
            c=Clock(Path(folder))
            original=c.key
            c.command(dict(op="new",mode="Rules",seed=90,interval=7))
            self.assertEqual(Clock(Path(folder)).key,c.key)
            self.assertEqual(len(c.archive()),2)
            c.command(dict(op="resume",key=original))
            self.assertEqual(Clock(Path(folder)).s,c.s)
            c.command(dict(op="run",days=2))
            with self.assertRaises(ValueError):c.command(dict(op="resume",key=original))

    def test_annual_runs(self):
        for seed in range(6):
            s=g.fresh(seed,"Rules",7 if seed%2 else 28)
            while s["day"]<366 and not s["closed"]:
                i=g.next_actor(s)
                if i is not None:self.assertEqual(s['people'][i]['status'],'Active')
                if s["duel"]:
                    self.assertIn({s["people"][j]["style"] for j in s["duel"]["ids"]},g.PAIRS)
                g.advance(s)
                for p in s["people"]:
                    self.assertTrue(0<=p["energy"]<=100 and 0<=p["hp"]<=100 and p["bread"]>=0)
                if s["phase"]==7:s["events"].clear()
            self.assertGreater(len(s["results"]),1)
            self.assertEqual(s["results"][0]["day"],3)

    def test_replay(self):
        a=g.fresh(70,"Rules")
        for _ in range(56):g.advance(a)
        b=json.loads(json.dumps(a))
        for _ in range(33):g.advance(a);g.advance(b)
        self.assertEqual(a,b)
if __name__=="__main__":unittest.main()

