# Ludus v2 development · Pompeii, AD 70

This branch starts with the original simulation rules. Use a separate folder for each version so each keeps its own saved schools. The [original version](https://github.com/dmkestin/ludus-pompeii/tree/b15f0c0e8670c9920461c76de4e46443be464543) runs on port 8756. This version runs on port 8758. Both can use the same local Ollama installation.

Twelve gladiators live together, train together and sometimes face each other in the arena. You watch. Each fighter chooses what to do with the food, energy and information he has. Nobody starts with a friend or a rival.

**[Read the first three days](docs/first-three-days.md)** · [Download the project](https://github.com/dmkestin/ludus-pompeii/archive/refs/heads/development-v2.zip) · [Field guide](pompeii/Pompeii%20guide.txt)

![The school at eight in the morning. Felix is deciding what to do while the roster and next bout are visible beside the courtyard.](docs/preview.png)

## Choose a population

Open **Schools → New school**. Choose **Original Twelve** for the approved biographies, **Generated Twelve** for a new cast, or **Blank Slate** for the original names without biographies. Older saves and the recorded trial continue as Blank Slate. Starting a new school keeps your other schools available.

Click a portrait and expand **Personal history** to read the fighter's account. Only his own history goes to Gemma on his turn. Histories are fictional and stay fixed as saved. Rules only ignores them. All three populations reuse the illustrations, equipment and starting stats.

To repeat a generated cast in this version, enter the same **Roster number**. The **School seed** controls the surrounding events. Find both under **Records**. See the [research journal](docs/research-journal.md) for the comparison plan and limits.

## What happened in the first run?

On day two, Varro gave Victor bread. That evening Victor gave a portion to Strabo. The next morning he fed Strabo again.

> **Victor** “Strabo, may your strength return quickly with rest.”

Was Victor choosing the same person because of their history, or was Strabo simply nearby? The trial gives you a question to investigate. Try several schools and compare repeat gifts with how often those fighters had the chance to meet.

## Try it with just Python

1. Install [Python 3.11 or newer](https://www.python.org/downloads/), download the project above and extract the ZIP. No extra Python packages are required.
2. On Windows, double-click **Start Pompeii.cmd**. On macOS or Linux, run `python3 -B pompeii/serve.py` from the extracted folder. Leave the terminal open. The page opens at [127.0.0.1:8758](http://127.0.0.1:8758).
3. Choose **Schools → First live trial**. It opens paused at dawn on day four. Look in **Chronicle** for the conversations, **Games** for the bout and **Records** for the results.
4. To run a new simulation without a model, choose **Schools → New school → Rules only → Create school**, then **Run**. Fighters pick random legal actions without dialogue. Use **Step** to watch one choice or clock change at a time.

## Let Gemma make the decisions

Install and start [Ollama](https://ollama.com/download). In a terminal, download the model once.

```sh
ollama pull gemma3:12b
```

Choose **Schools → New school → Gemma 3 12B → Create school**, then **Run**. The first call can take a while. The first games are on day three. By default, the clock pauses after seven simulated days.

The simulation runs on your computer. GitHub hosts the code, images and trial. Each completed turn saves to `pompeii/saves/`, which Git ignores. The app copies the example there on first launch so you can continue it without changing the original. An exported chronicle includes private conversations between fighters.

## How one model plays twelve people

1. **Python prepares a turn.** It selects the next fighter, gathers his private biography if present, stats, recent observations and contact history, and lists the people and actions available to him. A whispered exchange stays out of other fighters’ memories.
2. **Gemma chooses.** Python sends that fighter’s perspective to Ollama on this computer. The model returns an action, a target and a line of dialogue. All twelve fighters take turns using the same model.
3. **Python referees.** It checks the choice, applies costs and consequences, and records who saw what. Offering bread still requires someone to accept it. Saying you won a fight has no effect on the score.

To compare runs, use the same seed in both modes. The seed controls Python’s random draws. Gemma can make different decisions each time, so a seed alone won’t reproduce a conversation.

## Explore the code

- [originals.json](pompeii/originals.json) contains the twelve fixed biographies. [histories.py](pompeii/histories.py) builds the roster for each new school.
- [school.py](pompeii/school.py) contains the rules, fighter memory, prompts (`brief`) and local Ollama call (`infer`).
- [serve.py](pompeii/serve.py) runs the clock, manages saves and serves the browser interface on this computer.
- [app.js](pompeii/app.js), [index.html](pompeii/index.html) and [style.css](pompeii/style.css) draw the school and its records.

Run the offline tests from the project folder with `python -B -m unittest discover -s pompeii -v`. Use `python3` if that is the Python command on your system.

The fighters are fictional. The map and portraits are AI-generated illustrations. The [field guide](pompeii/Pompeii%20guide.txt) lists historical sources and explains which rules were invented for the experiment.
