"""Dated evidence for Hybrid fighters. No model calls or inferred relationships."""
import json
import re

BUDGET = 850  # UTF-8 bytes of added context, roughly 300 tokens for typical entries.
KINDS = ("Bout", "Round", "Conversation", "Exchange", "Care", "Selection", "Priority")
STOP = set("the and for you your that from this with about what have will could want would".split())


def remember(s, event, seen, memory_kind):
    """Store each fact once, together with the IDs that actually witnessed it."""
    kind, text, who = memory_kind or event["kind"], event["text"], event["who"]
    if event["action"] == "Instruct":
        kind = "Exchange"
    elif kind not in KINDS and event["quote"].strip(" …"):
        kind = "Conversation"
    if kind not in KINDS:
        return
    if event["quote"] and who:
        speaker = s["people"][who[0]]["name"]
        text += f" {speaker} said “{event['quote']}”"
    s["memories"].append(dict(day=s["day"], time=event["time"], source=event["id"],
                              kind=kind, text=text, who=who, seen=sorted(seen),
                              private=event["private"]))


def priority(s, p, value, time):
    if value == p["priority"]:
        return
    i = p["id"]
    text = "My priority then: " + value if value else "I cleared my priority."
    s["memories"].append(dict(day=s["day"], time=time, source=None, kind="Priority",
                              text=text, who=[i], seen=[i], private=True))


def words(text):
    return set(re.findall(r"[a-z]{4,}", text.lower())) - STOP


def line(row):
    return f"D{row['day']} {row['time']} {row['kind']} · {row['text']}"


def retrieve(s, p):
    """Use only this fighter's evidence, with a limit per category and per turn."""
    i = p["id"]
    d = s["duel"]
    focus = set()
    cues = words(p["priority"])
    if d:
        focus.update(d["ids"])
    else:
        task = s["queue"][0]
        if "from" in task:
            focus.add(task["from"])
            if p["memory"]:
                cues.update(words(p["memory"][-1]["quote"]))
        if p["study"] is not None:
            focus.add(p["study"])
        for f in s["fixtures"]:
            if i in f["ids"] and (f["day"], f["phase"]) > (s["day"], s["phase"]):
                focus.update(f["ids"])
                break
    focus.discard(i)
    recent = {e["id"] for e in p["memory"][-6:]}
    candidates = []
    for row in reversed(s["memories"]):
        if i not in row["seen"] or row["source"] in recent:
            continue
        kind = row["kind"]
        direct = i in row["who"]
        related = bool(focus.intersection(row["who"]))
        if not direct and not related and kind != "Selection":
            continue
        if kind == "Priority" and row["text"] == "My priority then: " + p["priority"]:
            continue
        score = 4 * direct + 5 * related
        if d:
            score += 6 * (kind in ("Round", "Bout"))
        elif kind in ("Conversation", "Exchange"):
            score += 3
        if kind == "Selection":
            if row["day"] != s["games"] - 4 or d:
                continue
            score += 7
        if cues:
            score += 2 * min(3, len(cues & words(row["text"])))
        candidates.append((score, row))
    # The sort is stable, so equally relevant entries favor the most recent.
    chosen, counts, used = [], {}, set()
    for _, row in sorted(candidates, key=lambda entry: -entry[0]):
        kind = row["kind"]
        if counts.get(kind, 0) >= (2 if kind in ("Round", "Conversation", "Bout") else 1):
            continue
        if row["text"] in used:
            continue
        item = line(row)
        if len(json.dumps(chosen + [item], ensure_ascii=False).encode()) > BUDGET:
            continue
        chosen.append(item)
        used.add(row["text"])
        counts[kind] = counts.get(kind, 0) + 1
        if len(chosen) == 6:
            break
    return chosen
