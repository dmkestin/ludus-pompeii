# Ludus v3 · Practice referee prototype

**Development handoff · 31 December 2026.** Work in `ludus-pompeii-v3` on `development-v3`, branched from the complete v2.0 checkpoint `9a88cbe`. Check `git log -1 --oneline` for the current tip. GitHub tracks the [v3 prototype](https://github.com/dmkestin/ludus-pompeii/tree/development-v3) separately from the [v2.0 release](https://github.com/dmkestin/ludus-pompeii/releases/tag/v2.0). V3 has no official release. Check `git status -sb` before resuming. The v2 and v1 folders remain separate and runnable.

## Start here

1. Read [AGENTS.md](AGENTS.md), [PROJECT.md](PROJECT.md), [DECISIONS.md](DECISIONS.md) and the [research journal](docs/research-journal.md). The owner wants to observe intelligent competition and unscripted social behavior.
2. Double-click [Start Pompeii.cmd](Start%20Pompeii.cmd) in **v3**. Use **Schools → New school → Hybrid** with Gemma or a confirmed cloud model. Leave **Practice referee** checked. Open **Games** during a ranked match or expand a result. Check **Chronicle → Referee** for outcomes. Clear the box in a new school for the v2 comparison.
3. The v3 server uses port 8760, with test mode on 8761 and separate save and test directories. V2 stays on 8758 and v1 on 8756. No personal schools were copied or converted. The bundled Classic trial retains its rules.
4. The v3 meter is independent of v2. Its initial $10 limit covers all v3 cloud requests, including reviews. V3 reads its own Windows key first and can use the existing v2 key read-only. Changing credentials with the v3 helper affects v3 only. Removing a v3 key restores fallback if a v2 key exists. Ask before any further paid tests.

## What the prototype does

Fighters can improvise once each per ranked bout or accepted challenge. Both moves stay sealed. A separate request to the same model classifies each eligible attempt. Python validates it and decides costs, rolls, gear, scores and witnesses. Qualifiers and arena fights retain ordinary moves. Unsupported attempts fall back to the fighter's chosen action. A provider error pauses the school with completed choices saved. See [design limits](DECISIONS.md#practice-referee--v3).

## Verification and uncertainty

All 56 school tests and three experiment tests passed offline. JavaScript syntax passed. The mobile and desktop check used the v3 test server, inspected a staged ruling and verified the Chronicle filter, estimates, disabled payment, opt-out, Blank Slate and resume. The test server was closed. With the referee off, a seed 70 comparison against the v2 checkout matched all prompts and final states in three 14-day Rules runs.

Local Gemma and paid Sol both completed isolated checks. Sol used four requests for an estimated $0.006044 with zero held. Its two fighter choices were ordinary. The separate two Sol rulings came from supplied attempts. The authorization was used for that check. See the [test record](docs/research-journal.md). No full live v3 cycle yet. Frequency, balance and tactical learning remain open.

## Next decision

Consider a [short observation with Gemma](ROADMAP.md). Keep the v2 memory study available as historical evidence. Its original private traces are only in v2. Never include private data or usage ledgers in a commit.

## Repository context

The previous v2 handoff listed [#4](https://github.com/dmkestin/ludus-pompeii/pull/4), [#2](https://github.com/dmkestin/ludus-pompeii/pull/2) and [#3](https://github.com/dmkestin/ludus-pompeii/pull/3) as a separate chain of proposals for setup, launchers and Ollama configuration. Recheck branches, dependencies, ports, provider endpoints and save isolation before any integration.
