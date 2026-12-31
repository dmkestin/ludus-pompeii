# Ludus v2.0 · Start here

**Local handoff · 31 December 2026.** The application is frozen at `3954aba`. The later handoff commit contains the experiment, findings and project instructions. Use the complete checkpoint for future work. The changes are local on `development-v2`. Nothing was pushed, merged or released. V3 is a [proposal](ROADMAP.md).

## First five minutes

1. Read [AGENTS.md](AGENTS.md), [PROJECT.md](PROJECT.md) and [DECISIONS.md](DECISIONS.md). Verify the actual checkout and local changes before editing. The v2 folder is `ludus-pompeii-v2` on port 8758. The adjacent v1 folder is on `main` at `b15f0c0`, port 8756. Leave it alone. A source ZIP has no Git metadata or personal schools.
2. Double-click [Start Pompeii.cmd](Start%20Pompeii.cmd). Choose **Schools → New school → Hybrid → Persistent memory**. Use Gemma locally or Rules only for a free demonstration. View **Games** and a fighter's **Explore memory archive**. Old schools and the bundled trial retain their rules. No migration.
3. Read the [14-day findings](experiments/2026-12-31-memory.md). [Replay](experiments/README.md) is offline. Keep the ignored private traces if exact replay matters. Keep school folders, exports, credentials and the shared usage ledger private. Back up the entire saves directory with the app closed. The ledger includes spending by the disposable schools.

## Result and limits

Two disposable 14-day Hybrid schools ran on GPT-6.2 Sol with the Original Twelve, seed 70 and reflections off. Including eight matched follow-ups, 1,063 requests cost an estimated $2.904560, with nothing still reserved. Memory on cost $0.21 more for the cycle. All twelve fighters used “clean bout” with memory on, versus six with it off. Removing older entries changed none of four matched actions. One pair of schools cannot establish tactical improvement or a social norm. Only memory-on fighters received the extra selection notice.

The earlier eight-request smoke check and this comparison used separate approvals. Both are complete. **Ask again before any paid test.** The normal shared spending limit was unchanged. No further live run is scheduled.

## Verification

- 48 application tests and three experiment tests passed offline. JavaScript syntax passed. The experiment tests cover concurrent limits, stopping after a failure and detecting a tampered recall record. The [journal](docs/research-journal.md) retains prior Classic compatibility, privacy, parallel recovery and Gemma checks.
- On disposable port 8759, the browser ran two Rules only days with a Hybrid Blank Slate cast. The same 30 archive entries returned after resume, with five bout entries matching the result list. Checked the mobile filter, memory estimate and disabled payment confirmation. Parallel options appeared only for a Hybrid cloud Run. The prior test marker was restored and that server closed.
- Verified both final states and the older entries at every turn by offline replay. The model's interpretation of the entries remains unknown.

## Next decision

Review the findings and decide whether to approve a separate v3 prototype for improvised actions. Preserve this comparison unchanged. Keep Python in charge of outcomes and leave fighters' intentions open. A separate referee model is a design option.

## Repository context

As checked on 31 December, the local tracking reference for `origin/development-v2` was `56d2f93`. [#5](https://github.com/dmkestin/ludus-pompeii/pull/5) closed unmerged. The open proposals form a separate chain from `main` through [#4 · uv](https://github.com/dmkestin/ludus-pompeii/pull/4), [#2 · Unix launcher](https://github.com/dmkestin/ludus-pompeii/pull/2) and [#3 · configurable Ollama](https://github.com/dmkestin/ludus-pompeii/pull/3). None targets v2. Recheck dependencies, port isolation, saved model handling and endpoint privacy before considering integration. Get owner approval before pushing, merging or publishing.
