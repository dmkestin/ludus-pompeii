"""Two independent Hybrid cycles. Default is an offline rehearsal, never a paid run."""
import argparse
import copy
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
import secrets
import socket
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pompeii"))
import cloud
import school as g
import serve

MODEL = "gpt-6.2-sol"
SEED = 70
CAP = 5_000_000  # millionths of a dollar, across both arms and probes
MAX_REQUESTS = 1400


class ExperimentMeter(cloud.Meter):
    def __init__(self, folder, keys):
        super().__init__(folder, serve.put)
        self.keys = keys
        self.gate = threading.Lock()
        self.stopped = threading.Event()
        if self.error or not self.path.exists() or any(k in self.rows for k in keys):
            raise RuntimeError("Check the existing usage ledger before starting.")
        self.credential()
        for key in keys:
            self.register(key)
            self.authorize(key, self.limit)

    def adjust(self, key, **changes):
        # Serialize the additional experiment ceiling and the normal shared reservation.
        with self.gate:
            if changes.get("held", 0) > 0:
                rows = [self.rows[k] for k in self.keys]
                total = sum(r["spent"] + r["held"] for r in rows)
                if (self.stopped.is_set() or key not in self.keys
                        or sum(r["requests"] for r in rows) >= MAX_REQUESTS
                        or total + changes["held"] > CAP):
                    raise RuntimeError("Experiment halted or budget reached.")
            super().adjust(key, **changes)

    def request(self, key, role, ctx, fields):
        try:
            return self.ask(key, MODEL, role, ctx, fields)
        except Exception:
            self.stopped.set()
            raise


def run_cycle(folder, arm, request, stopped):
    s = g.fresh(SEED, MODEL if request else "Rules", rules="Hybrid", persistent=arm == "on")
    rng = random.Random(SEED)
    probes = []
    with (folder / (arm + ".jsonl")).open("x", encoding="utf8") as trace:
        def ask(role, ctx, fields):
            if stopped.is_set():
                raise RuntimeError("Other request failed. Stopping.")
            if request:
                return request(role, ctx, fields)
            return {k: rng.choice(v["enum"]) if "enum" in v else "" for k, v in fields.items()}

        while s["day"] <= 14:
            if stopped.is_set():
                raise RuntimeError("Other request failed. Stopping.")
            day = s["day"]
            if g.next_actor(s) is None:
                g.advance(s)
            else:
                # A combat pair sees the same snapshot. Commit in fixture order.
                d = s["duel"]
                if d and request:
                    jobs = dict(serve.independent_requests(s, d["ids"], ask))
                    choices = [jobs[i].result() for i in d["ids"]]
                else:
                    choices = [g.infer(s, ask)]
                for choice in choices:
                    i = g.next_actor(s)
                    _, ctx, _, _ = g.brief(s)
                    row = dict(day=day, turn=s["turn"], actor=i, phase=s["phase"],
                               kind=d["kind"] if d else "Reply" if "offer" in s["queue"][0] else "Daily",
                               recall=ctx.get("earlier_memories", []), choice=choice)
                    if arm == "on" and row["recall"]:
                        # First two unselected morning actors on day 10 and the
                        # first listed fighter in each arena opening on day 14.
                        cutoff = (day == 10 and row["kind"] == "Daily" and s["phase"] < 2
                                  and not ctx["selected_this_cycle"] and len(probes) < 2)
                        opening = day == 14 and d and not d["moves"] and d["sealed"] is None
                        if cutoff or opening:
                            probes.append((copy.deepcopy(s), choice))
                    g.advance(s, choice)
                    trace.write(json.dumps(row, ensure_ascii=False) + "\n")
                    trace.flush()
            if s["day"] != day:
                serve.put(folder / (arm + ".json"), s)
                print(arm, "day", day, "decisions", s["calls"], "bouts", len(s["results"]), flush=True)
    return probes


def experiment(folder, meter=None):
    keys = [folder.name + "-" + arm for arm in ("off", "on", "probe")]
    stop = meter.stopped if meter else threading.Event()

    def cycle(arm, key):
        try:
            def request(*args):
                return meter.request(key, *args)
            return run_cycle(folder, arm, request if meter else None, stop)
        except Exception:
            stop.set()
            raise

    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(cycle, arm, key) for arm, key in zip(("off", "on"), keys)]
        for job in jobs:
            job.result()
    probes = []
    for index, (state, original) in enumerate(jobs[1].result()):
        item = dict(day=state["day"], actor=g.next_actor(state), original=original)
        for omit in (bool(index % 2), not bool(index % 2)):
            def followup(role, ctx, fields):
                if omit:
                    ctx.pop("earlier_memories")
                if meter:
                    return meter.request(keys[2], role, ctx, fields)
                return {k: v.get("enum", [""])[0] for k, v in fields.items()}
            item["without" if omit else "repeat"] = g.infer(state, followup)
        probes.append(item)
    serve.put(folder / "probes.json", probes)
    print("Matched decisions", len(probes), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approved-sol", action="store_true",
                        help="Requires new owner approval. Up to 1400 requests and $5 in local estimates.")
    live = parser.parse_args().approved_sol
    label = ("sol" if live else "offline") + time.strftime("-%Y%m%d-%H%M%S-") + secrets.token_hex(2)
    folder = ROOT / "experiments" / "private" / label
    folder.mkdir(parents=True)
    print(label, flush=True)
    if not live:
        return experiment(folder)
    # Hold the school port for exclusive access to the production spending ledger.
    with socket.socket() as guard:
        guard.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        guard.bind(("127.0.0.1", serve.PORT))
        keys = [label + "-" + arm for arm in ("off", "on", "probe")]
        meter = ExperimentMeter(serve.HOME / "saves", keys)
        try:
            experiment(folder, meter)
        finally:
            usage = {key: meter.info(key)["school"] for key in keys}
            serve.put(folder / "usage.json", usage)
            print(usage, flush=True)


if __name__ == "__main__":
    main()
