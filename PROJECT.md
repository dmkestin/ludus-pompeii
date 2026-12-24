# Ludus · Pompeii, AD 70

**What happens when twelve gladiators share a school, limited resources and the possibility of facing each other in the arena?** We want to see whether repeated choices lead to recognizable social patterns over weeks and months.

The owner watches the school and chooses what to investigate. A useful result could be a pattern that repeats, a surprising exception, or evidence that a suspected bond was simply a consequence of who happened to be nearby.

## Pick up the project

Open the existing **ludus-pompeii-v2** folder in Codex. Start with [current status](STATUS.md). You can open a new chat with the following request.

> Read the Ludus handoff and check the current files. Explain where we left off and recommend one next step. Wait for my approval before changing anything.

| When you want to know… | Read |
| --- | --- |
| What works now and what needs a decision | [Status](STATUS.md) |
| How to run the simulation | [README](README.md) and [field guide](pompeii/Pompeii%20guide.txt) |
| How Codex should work on the project | [Working instructions](AGENTS.md) |
| Why we chose this design | [Decisions](DECISIONS.md) |
| What we might build next | [Roadmap](ROADMAP.md) |
| What changed between versions | [Change log](CHANGELOG.md) |
| How to compare schools and record evidence | [Research journal](docs/research-journal.md) |

## How the school works

The school opens on 1 April AD 70. The schedule determines who is present. Each active fighter normally gets one featured decision per day, plus responses and public bouts. One local language model plays all twelve men in turn. Ollama runs the model. Python prepares each perspective, checks each action, resolves the outcome and saves the school. The browser lets the observer inspect events, including whispers.

A biography is a private account of life before arrival. An observation is something a fighter experienced or witnessed at school. A spoken claim can be inaccurate. For evidence of an exchange, check what the referee recorded and who had an opportunity to act.

## What belongs where

- [School rules and decisions](pompeii/school.py) include the turn sequence, memory window, legal actions, model instructions and arena.
- [Fixed biographies](pompeii/originals.json) and [population generator](pompeii/histories.py) supply the backgrounds for new schools.
- [Local server](pompeii/serve.py) manages the clock, school selection, saves and exports.
- [Browser behavior](pompeii/app.js), [page structure](pompeii/index.html) and [appearance](pompeii/style.css) make up the observer interface.
- [Simulation tests](pompeii/test_school.py) and [history tests](pompeii/test_histories.py) check the rules without running Gemma.

The two local folders share Git history. Each keeps separate schools. Git ignores `pompeii/saves/`, so a GitHub release cannot recover a personal run. For a private backup, pause the school, let the current turn finish, and copy the entire saves folder outside the repository. Include the daily records and the current-school marker.
