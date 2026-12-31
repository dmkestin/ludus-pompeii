# Reproduce the v2 memory comparison

**Historical v2 study.** Use the preserved v2 folder for the original local replay. V3 contains the source and aggregate results only. These tools exercise the v2 comparison with the practice referee off. The v3 tests for improvised actions are in [test_referee.py](../pompeii/test_referee.py).

Start with the [findings](2026-12-31-memory.md) and [aggregate counts](results/2026-12-31-memory.json). The school engine and prompts are at local commit `3954aba`. Use the complete v2 checkpoint containing this folder for analysis. Run commands from the project root. Python's standard library is sufficient.

## Verify the recorded decisions locally

On the original computer with the private run folder present, run the following command. It costs nothing and makes no network requests.

```powershell
py -3 -B experiments/report.py sol-20261231-142317-1ee1
```

The replay builds fresh schools and uses the decisions already made. It checks the turn, actor, phase, decision type, older memories, legal choices, complete final states, original probe choices and settled request counts. It then prints aggregate JSON. A mismatch stops the report. This checks what the engine would have presented and resolved. The raw HTTP bodies were never saved.

## Rehearse without a model

```powershell
py -3 -B -m unittest discover -s experiments -v
py -3 -B experiments/memory_cycle.py
```

Use the new `offline-…` identifier printed on the first line in place of the live identifier in the report command. Both rehearsals draw the same sequence of synthetic legal choices. The follow-ups return the first legal option. This exercises the machinery without measuring AI behavior.

## Data and permissions

- Each run writes a new ignored directory in `experiments/private/`. Each side has a JSONL decision log and a JSON school snapshot replaced at each dawn. The final snapshot is at dawn on day 15. The folder also holds matched decisions and, for a finished paid run, a usage summary. Keep this entire folder private. Back it up separately to preserve the ability to replay. A source archive or Git clone contains only the tools and aggregate findings.
- The runner defaults to offline. **Ask the owner before every paid run, including a retry.** The December authorization has been used. The explicit `--approved-sol` option requires Windows, the existing credential and shared usage ledger, and a free school port (8758 in v2, 8760 in v3). Close the normal app first. The experiment reserves the port until it exits. Never change the shared limit to fit a test.
- The paid path runs two disposable schools concurrently. Independent combat decisions run together, then commit in fixture order. Within each school other decisions remain sequential. Spending includes the follow-ups. The experiment checks both its own $5 and 1,400 request ceilings and the shared meter, including reservations. A failure stops new work. In-flight calls may finish. Preserve the ledger and partial records and check billing before considering any retry.
- In a report, `spent` and `held` are millionths of a US dollar. Missing action and counter keys mean zero. The app's usage ledger also contains unrelated runs. Only the three entries for this experiment belong in its totals.
- For a new comparison, preserve the original results and record the version, settings, design changes and costs under a new dated filename. Keep all private choices, priorities, key material and real saves out of Git.
