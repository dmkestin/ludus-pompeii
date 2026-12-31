# Ludus · Change log

Record changes that affect what the owner can observe, how a school runs or whether older saves still work. Keep unpublished work separate from released versions.

## v3.0 · Local prototype · 31 December 2026

- Forked v2.0 at `9a88cbe` into a separate worktree and ports 8760 and 8761. V3 has its own spending record. The v3 setup helper never changes the earlier Windows credential.
- Added an optional practice referee for new Hybrid model schools. Fighters can improvise once per practice bout. Python resolves the bounded effect or applies the fallback. Moves and partial reviews survive a restart.
- Games shows attempts and outcomes. Chronicle can filter referee events. See the [research journal](docs/research-journal.md) for the live and offline evidence.

## v2.0 · Local checkpoint · 31 December 2026

The version includes the features below. The original v1 release and the bundled Classic trial remain available. No save conversion is needed. Check [STATUS.md](STATUS.md) for the current publication state.

### 31 December 2026 · Persistent memory and parallel decisions

- New Hybrid schools can retain dated personal memories. Added a searchable archive, previous priorities, last-turn recall, qualification reminders and a memory allowance in cloud estimates. Earlier schools keep their settings.
- Optional parallel Hybrid cloud runs let both opponents decide together and allow up to four independent observer reflections. Step, conversations and local models remain sequential. Each request uses the shared meter.
- Tested out-of-order completion, partial failures and restart offline. A limited approved Sol check used eight requests on a disposable school.

### 31 December 2026 · Hybrid competition

- New schools default to Hybrid. Existing schools and the trial keep Classic rules. No migration is needed.
- Added 14-day cycles, ratings, challenges, qualifiers, simultaneous combat, public bout recall, individual priorities and replacement recruits. Meals are automatic in Hybrid.
- Games shows standings, upcoming bouts and paired moves. Fighter profiles show current priorities. Paid estimates account for the additional decisions. No live paid requests were made for these changes.

### 31 December 2026 · OpenAI error reporting

- Distinguish recognized key, permission, project, organization, network and spending errors. An unexplained 401 no longer tells the owner to replace the key.
- Show safe guidance and a request ID when available. Keep raw errors out of the browser and console. Retry, cost accounting and saves are unchanged.

### 31 December 2026 · Optional OpenAI models

- New schools can choose GPT-6.1 Terra, GPT-6.2 Sol or GPT-6.3 Astra for decisions and optional reflections. Existing schools keep their models.
- Added Windows key setup, confirmation before cloud use, a cost estimate, usage tracking and an editable cumulative limit per saves folder.
- Tested with simulated API replies. Account access and live model behavior still need verification.

### 31 December 2026 · Observer reflections

- Added optional nightly reflections to new local Gemma schools. Read them by day in Records or from the school journal.
- Saved each reply separately from events. Silence is allowed. A paused school resumes with the next outstanding fighter.
- Kept decision inputs, memory, exports, Rules only, existing schools and the bundled trial unchanged.

### 24 December 2026 · Project continuity

Added [project guidance](AGENTS.md), a [project overview](PROJECT.md), a [session handoff](STATUS.md), the [design decisions](DECISIONS.md), a [roadmap](ROADMAP.md) and this change log. The [research journal](docs/research-journal.md) remains the record of experiments. Documentation only.

### 24 December 2026 · Personal histories · `adccdad`

- Added Original Twelve, Generated Twelve and Blank Slate. A separate roster number reproduces the generated cast within this version.
- Added private backgrounds to the acting fighter's information and expandable histories to observer profiles. Saved schools keep the biographies they started with.
- Kept earlier saves and the recorded trial on Blank Slate. School rules, combat and the memory window stayed the same.
- Added seven offline checks and a research journal for the first comparison.

### 24 December 2026 · Separate development copy · `a1027ac` and `ba4dc67`

- Gave v2 its own folder, launcher label and browser port 8758. Test sessions use port 8759.
- Made a second Windows launch reconnect to the running v2 school. The original launcher remains unchanged.

## [v1.0 · Original school](https://github.com/dmkestin/ludus-pompeii/releases/tag/v1.0) · 24 December 2026 · `b15f0c0`

The original release includes twelve fictional gladiators, local Gemma decisions or random legal actions, training, rations, whispers, arena contests, automatic saves, the observer interface, offline tests and the [three-day trial](docs/first-three-days.md).
