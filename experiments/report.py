"""Verify both cycles locally and emit aggregate results. No model calls."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

from memory_cycle import CAP, MAX_REQUESTS, MODEL, SEED, g


def read(folder, name):
    return json.loads((folder / name).read_text(encoding="utf8"))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def replay(folder, arm, model):
    state = g.fresh(SEED, model, rules="Hybrid", persistent=arm == "on")
    seen = set()
    counts = Counter()
    actions = Counter()
    matched = []
    phrase = "clean bout"
    exposure = {}
    for source in ("neither", "older_only", "other_only", "both"):
        exposure[source] = dict(decisions=0, uses=0)
    speakers = set()
    dates = set()
    first_uses = []
    with (folder / (arm + ".jsonl")).open(encoding="utf8") as trace:
        while state["day"] <= 14:
            actor = g.next_actor(state)
            if actor is None:
                g.advance(state)
                continue
            day, phase = state["day"], state["phase"]
            row = json.loads(next(trace, "null"))
            duel = state["duel"]
            kind = duel["kind"] if duel else "Reply" if "offer" in state["queue"][0] else "Daily"
            _, ctx, legal, peers = g.brief(state)
            recall = ctx.get("earlier_memories", [])
            expected = dict(actor=actor, day=day, phase=phase, turn=state["turn"], kind=kind, recall=recall)
            require(row and all(row[k] == v for k, v in expected.items()),
                    f"{arm} trace or recall mismatch at turn {state['turn']}")
            choice = row["choice"]
            action, target, words = choice[:3]
            actions[action] += 1
            # Exploratory check chosen after noticing the phrase during the run.
            older = phrase in json.dumps(recall).casefold()
            other = phrase in json.dumps({k: v for k, v in ctx.items()
                                          if k != "earlier_memories"}).casefold()
            source = ("neither", "older_only", "other_only", "both")[older + 2 * other]
            exposure[source]["decisions"] += 1
            if action != "Listen" and phrase in words.casefold():
                exposure[source]["uses"] += 1
                speakers.add(actor)
                dates.add(day)
                if len(first_uses) < 3 and (duel or action == "Speak"):
                    first_uses.append(dict(day=day, speaker=g.school_names(state)[actor],
                                           source=source))
            if kind == "Daily":
                counts["daily"] += 1
                if day < 10:
                    counts["early_speak"] += int(action == "Speak")
                    counts["early_whisper"] += int(action == "Whisper")
            if recall:
                counts["with_recall"] += 1
                if any(int(item.split()[0][1:]) < day for item in recall):
                    counts["with_prior_day"] += 1
                if ((day == 10 and kind == "Daily" and phase < 2
                     and not ctx["selected_this_cycle"] and len(matched) < 2)
                        or (day == 14 and duel and not duel["moves"] and duel["sealed"] is None)):
                    matched.append((day, actor, choice, legal, peers))
            if duel:
                if duel["log"] and "Feint" in legal:
                    previous = duel["log"][-1][1 - duel["ids"].index(actor)]
                    group = "after_guard" if previous == "Guard" else "after_other"
                    counts[group] += 1
                    counts["feints_" + group] += int(action == "Feint")
            elif kind == "Daily":
                if "Study" in legal:
                    future = sorted((f["day"], f["phase"], f["ids"]) for f in state["fixtures"]
                                    if actor in f["ids"] and (f["day"], f["phase"]) > (day, phase))
                    if future:
                        opponent = next(i for i in future[0][2] if i != actor)
                        if opponent in peers:
                            counts["could_study_next"] += 1
                            counts["studied_next"] += int(action == "Study" and target == opponent)
                if action == "Whisper" and "?" in words:
                    key = (actor, target, tuple(re.findall(r"\w+", words.casefold())))
                    counts["whisper_questions"] += 1
                    counts["repeat_questions"] += int(key in seen)
                    seen.add(key)
                    if day >= 10:
                        counts["late_questions"] += 1
                        names = g.school_names(state)
                        counts["late_titus_to_felix"] += int(names[actor] == "Titus" and names[target] == "Felix")
            g.advance(state, choice)
        require(not trace.read().strip(), "Unexpected extra decisions")
    require(json.loads(json.dumps(state)) == read(folder, arm + ".json"), f"{arm} final state mismatch")
    bouts = state["results"]
    pairs = Counter(tuple(sorted(b["ids"])) for b in bouts)
    names = g.school_names(state)
    highlights = [dict(day=b["day"], fighters=[names[i] for i in b["ids"]],
                       score=b["score"], reason=b["reason"]) for b in bouts
                  if b["kind"] == "Arena" or pairs[tuple(sorted(b["ids"]))] > 1]
    occurrences = sum(row["uses"] for row in exposure.values())
    require(occurrences == sum(phrase in e["quote"].casefold() for e in state["events"]),
            "Phrase count differs from recorded speech")
    return dict(decisions=state["calls"], archive=len(state.get("memories", [])),
                clean_bout=dict(uses=occurrences, speakers=len(speakers), days=sorted(dates),
                                exposure=exposure, first_arena_sparring_or_speak=first_uses),
                bouts=dict(Counter(b["kind"] for b in bouts)),
                rematches=len(bouts) - len(pairs), arena_and_rematched_bouts=highlights,
                actions=dict(actions), counts=dict(counts)), matched


def report(folder):
    live = folder.name.startswith("sol-")
    model = MODEL if live else "Rules"
    result = dict(model=model if live else "offline rehearsal", seed=SEED, days=14)
    for arm in ("off", "on"):
        result[arm], matched = replay(folder, arm, model)
    probes = read(folder, "probes.json")
    require(len(probes) == len(matched) == 4, "Incomplete matched decisions")
    result["probes"] = []
    for item, (day, actor, choice, legal, peers) in zip(probes, matched):
        require((day, actor, choice) == (item["day"], item["actor"], item["original"]), "Probe mismatch")
        for key in ("repeat", "without"):
            require(item[key][0] in legal and item[key][1] in (peers or [None]), "Illegal probe")
        result["probes"].append(dict(day=day, original=choice[0], repeat=item["repeat"][0],
                                     without=item["without"][0]))
    if live:
        usage = read(folder, "usage.json")
        rows = {k: usage[folder.name + "-" + k] for k in ("off", "on", "probe")}
        for key, row in rows.items():
            expected = len(probes) * 2 if key == "probe" else result[key]["decisions"]
            require(row["requests"] == expected and row["held"] == 0, "Unsettled usage")
        rows["total"] = {k: sum(row[k] for row in rows.values()) for k in
                         ("requests", "inputs", "outputs", "spent", "held")}
        require(rows["total"]["spent"] <= CAP and rows["total"]["requests"] <= MAX_REQUESTS,
                "Experiment exceeded limits")
        result["usage"] = rows
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", help="Directory name printed by memory_cycle.py")
    label = parser.parse_args().run
    if not re.fullmatch(r"(sol|offline)-\d{8}-\d{6}-[a-f0-9]{4}", label):
        parser.error("Invalid run name")
    print(json.dumps(report(Path(__file__).resolve().parent / "private" / label), indent=2))
