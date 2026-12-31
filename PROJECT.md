# Ludus · Pompeii, AD 70

**What happens when twelve gladiators must live together, train together and compete for a chance at freedom?** The school requires competition. Each fighter decides what matters to him. We want to see whether fighters adapt to opponents and how repeated contests shape social choices.

The owner watches the school and chooses what to investigate. A useful result could be a pattern that repeats, a surprising exception, or evidence that a suspected bond was simply a consequence of who happened to be nearby.

## Pick up the project

Open the existing **ludus-pompeii-v3** folder in Codex. Start with [current status](STATUS.md). You can open a new chat with the following request.

> Read the Ludus handoff and check the current files. Explain where we left off and recommend one next step. Wait for my approval before changing anything.

| When you want to know… | Read |
| --- | --- |
| What works now and what needs a decision | [Status](STATUS.md) |
| How to run the simulation | [README](README.md) and [field guide](pompeii/Pompeii%20guide.txt) |
| How Codex should work on the project | [Working instructions](AGENTS.md) |
| Why we chose this design | [Decisions](DECISIONS.md) |
| What we might build next | [Roadmap](ROADMAP.md) |
| What changed between versions | [Change log](CHANGELOG.md) |
| What happened with memory on and off | [Findings](experiments/2026-12-31-memory.md) and [replay instructions](experiments/README.md) |
| How to compare schools and record evidence | [Research journal](docs/research-journal.md) |

## How the school works

In v3 a fighter can describe a maneuver during practice and select a fallback. The [practice referee](pompeii/referee.py) receives one attempt at a time. The [design decisions](DECISIONS.md#practice-referee--v3) explain allowed effects, privacy, spending and recovery. [Referee tests](pompeii/test_referee.py) include a complete simulated cycle, out-of-order moves and resuming a partially reviewed round.

The school opens on 1 April AD 70. New Hybrid schools have two regular choices per fighter per day, responses and simultaneous combat rounds. Classic schools keep one regular choice, the ration lottery and the original arena schedule. One model plays all twelve men with separate perspectives. Gemma runs locally through Ollama by default. New schools can opt into a paid OpenAI model on Windows. Hybrid cloud runs can request both sides of a round concurrently, or up to four independent reflections. Python prepares each perspective, checks each action, resolves the outcome and saves the school. The browser lets the observer inspect events, including whispers.

A biography is a private account of life before arrival. An observation is something a fighter experienced or witnessed at school. A spoken claim can be inaccurate. For evidence of an exchange, check what the referee recorded and who had an opportunity to act.

## What belongs where

- [Hybrid competition](pompeii/hybrid.py) handles the calendar, ratings, private priorities, prompts, recall, bouts and recruits. [School rules and decisions](pompeii/school.py) include shared actions, model requests and Classic rules. [Hybrid tests](pompeii/test_hybrid.py) cover the new experiment.
- [Fixed biographies](pompeii/originals.json) and [population generator](pompeii/histories.py) supply the backgrounds for new schools.
- [Persistent memory](pompeii/memories.py) records witnessed facts and selects a bounded set of older entries for new Hybrid schools with memory on. [Memory tests](pompeii/test_memories.py) cover privacy, selection and restart.
- [Local server](pompeii/serve.py) manages the clock, school selection, saves, exports and optional parallel requests. [Parallel tests](pompeii/test_parallel.py) cover reversed arrivals, reservations and partial failures.
- [Observer reflections](pompeii/reflections.py) use a separate lights-out request for each active fighter in schools that opt in. [Reflection tests](pompeii/test_reflections.py) check privacy and recovery.
- [Optional OpenAI client and meter](pompeii/cloud.py), [Windows credential helper](pompeii/cloud_key.py) and [offline cloud checks](pompeii/test_cloud.py) support new cloud schools. See [setup](README.md#optional-openai-setup-on-windows).
- [Browser behavior](pompeii/app.js), [page structure](pompeii/index.html) and [appearance](pompeii/style.css) make up the observer interface.
- [Simulation tests](pompeii/test_school.py) and [history tests](pompeii/test_histories.py) check the rules without running Gemma.
- [Experiment runner](experiments/memory_cycle.py), [offline replay](experiments/report.py) and [study tests](experiments/test_experiment.py) are separate from the launcher. [Aggregate results](experiments/results/2026-12-31-memory.json) travel with the source. Private evidence stays under `experiments/private/`.

The three local folders share Git history. Each keeps separate schools. Git ignores `pompeii/saves/`, so a GitHub release cannot recover a personal run. For a private backup, pause the school, let the current turn finish, and copy the entire saves folder outside the repository. Include the daily records and the current-school marker.
