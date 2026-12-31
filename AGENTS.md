# Working on Ludus

Ludus is an observer-run experiment in tactical adaptation and social behavior at a fictional gladiator school in Pompeii around AD 70. Competition is compulsory. Fighters choose their own motivations. The owner chooses the research questions and reviews the results. Explain tradeoffs and test results in plain English. Handle the technical work for them.

## Start a session

1. Read [STATUS.md](STATUS.md) for the handoff and [PROJECT.md](PROJECT.md) for the design. Check [DECISIONS.md](DECISIONS.md) for relevant choices. For research, read the [journal](docs/research-journal.md).
2. Check the actual folder, branch, latest commit and local changes with `git worktree list`, `git status -sb` and `git log -1 --oneline`. The owner's development folder is `ludus-pompeii-v3` on `development-v3`. Preserve both adjacent folders, `ludus-pompeii-v2` on `development-v2` and `ludus-pompeii` on `main`. Check GitHub for current proposals when relevant.
3. Reconcile differences between the handoff and the files before editing. Respect local work. When asked to resume, summarize where things stand and recommend one next step. Plans and research questions are proposals until approved.

## Work with the owner

- Discuss significant changes before implementation. If the owner asks for advice or review, stay in discussion until they approve the work. Carry out approved work within scope.
- Keep the Windows double-click launcher simple. Preserve local operation with Python, Ollama and Gemma 3 12B.
- Give fighters opportunities to act. Avoid scripts for relationships, emotions or social outcomes. Keep Python responsible for consequences and give every model acting as a fighter only the acting fighter's allowed perspective.
- Keep changes small enough to compare behavior across versions. Explain any impact on existing saves, model inputs or experimental comparisons.
- Ask the owner before every paid GPT test. State the model, data, request and spending caps. Previous permissions have been used. Preserve the shared meter and keep credentials out of code and logs. [Experiment instructions](experiments/README.md) cover free replay, offline rehearsal and private data.
- The owner approved a separate v3 practice referee prototype. Keep simultaneous moves sealed and allowlist the facts in each independent review. Python owns all effects. The referee uses the school's model. V3 has its own meter, launcher, ports and saves. Do not edit v2 or its ledger.
- Keep real schools and exports private. Use disposable schools for tests. Preserve legacy saves and the bundled trial. Back up before any approved migration.
- Review collaborator work for dependencies and overlapping edits. Get explicit approval before pushing, merging, publishing a release or changing GitHub settings.

## Verify and hand off

For code changes, run `py -3 -B -m unittest discover -s pompeii -v` from the v3 root on Windows. Use `python3` elsewhere. Check modified JavaScript with `node --check pompeii/app.js` when available. For UI changes, use `py -3 -B pompeii/serve.py --test` on port 8761 with `pompeii/test-data/`. Close only your test instance. Verify privacy, old saves and the Blank Slate control when affected. Distinguish offline checks from live model tests.

For experiment changes, also run `py -3 -B -m unittest discover -s experiments -v`. A source-only copy has no private traces. Use the offline rehearsal there.

After substantive work, refresh [STATUS.md](STATUS.md) with the result, verification, remaining uncertainty, publication state and next decision. Update only the other documents affected by the work. Use the [project index](PROJECT.md) to choose them. Check the final diff and report what changed, what stayed local and how the owner can try it.
