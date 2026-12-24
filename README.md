# Ludus · Pompeii, AD 70

Twelve gladiators live together, train together and sometimes face each other in the arena. You watch. Each fighter chooses what to do with the food, energy and information he has. Nobody starts with a friend or a rival.

**[Read the first three days](docs/first-three-days.md)** · [Download the project](https://github.com/dmkestin/ludus-pompeii/archive/refs/heads/main.zip) · [Field guide](pompeii/Pompeii%20guide.txt)

![The school at eight in the morning. Felix is deciding what to do while the roster and next bout are visible beside the courtyard.](docs/preview.png)

## What happened in the first run?

On day two, Varro gave Victor bread. That evening Victor gave a portion to Strabo. The next morning he fed Strabo again.

> **Victor** “Strabo, may your strength return quickly with rest.”

Was Victor choosing the same person because of their history, or was Strabo simply nearby? The trial gives you a question to investigate. Try several schools and compare repeat gifts with how often those fighters had the chance to meet.

## Try it with uv

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/), download the project above and extract the ZIP. uv uses Python 3.11 or newer and creates a local environment on first run. No extra Python packages or Ollama are required for rules-only mode.
2. On Windows, double-click **Start Pompeii.cmd**. On macOS or Linux, open a terminal in the extracted folder and run `./start-pompeii.sh` (or `sh start-pompeii.sh` if the ZIP did not preserve execute permissions). Leave the terminal open. The page opens at [127.0.0.1:8756](http://127.0.0.1:8756).
3. Choose **Schools → First live trial**. It opens paused at dawn on day four. Look in **Chronicle** for the conversations, **Games** for the bout and **Records** for the results.
4. To run a new simulation without a model, choose **Schools → New school → Rules only → Create school**, then **Run**. Fighters pick random legal actions without dialogue. Use **Step** to watch one choice or clock change at a time.

## Let Gemma make the decisions

Install and start [Ollama](https://ollama.com/download). In a terminal, download the model once.

```sh
ollama pull gemma3:12b
```

Choose **Schools → New school → Gemma 3 12B → Create school**, then **Run**. The first call can take a while. The first games are on day three. By default, the clock pauses after seven simulated days.

### Use a remote Ollama server or a different model

By default, the application uses `http://127.0.0.1:11434` and `gemma3:12b`. Set either of these environment variables before starting the application to override the defaults:

| Variable | Description | Default |
| --- | --- | --- |
| `POMPEII_BASE_URL` | Ollama HTTP(S) base URL (not the `/api/chat` endpoint) | `http://127.0.0.1:11434` |
| `POMPEII_MODEL` | Ollama model tag for new schools | `gemma3:12b` |

For example, if Ollama is reachable on another computer on your private network, pull `gemma3:4b` on that computer and launch from the project folder:

```sh
POMPEII_BASE_URL=http://linux-box:11434 POMPEII_MODEL=gemma3:4b ./start-pompeii.sh
```

On Windows, in PowerShell:

```powershell
$env:POMPEII_BASE_URL = "http://linux-box:11434"
$env:POMPEII_MODEL = "gemma3:4b"
& '.\Start Pompeii.cmd'
```

Replace `linux-box` with your Ollama host. The host must already be running Ollama and be reachable (for example, over a private LAN or Tailscale). Do not expose an unauthenticated Ollama API to the public internet. HTTP sends prompts unencrypted; use a trusted private network or HTTPS. Only configure an endpoint you trust: it receives gladiators' in-game observations and dialogue, including private exchanges.

The configured model appears in **New school**. Existing saves, including the recorded trial, retain their original model tag; when resuming them, that model must be available on the configured Ollama server. Start a new school to use a different model. Alternate models must support Ollama's structured JSON outputs. Rules-only mode never calls Ollama.

The simulation runs on your computer, with inference on the configured Ollama host. GitHub hosts the code, images and trial. Each completed turn saves to `pompeii/saves/`, which Git ignores. The app copies the example there on first launch so you can continue it without changing the original. An exported chronicle includes private conversations between fighters.

## How one model plays twelve people

1. **Python prepares a turn.** It selects the next fighter, gathers his stats, recent observations and contact history, and lists the people and actions available to him. A whispered exchange stays out of other fighters’ memories.
2. **The model chooses.** Python sends that fighter’s perspective to the configured Ollama server. The model returns an action, a target and a line of dialogue. All twelve fighters take turns using the same model.
3. **Python referees.** It checks the choice, applies costs and consequences, and records who saw what. Offering bread still requires someone to accept it. Saying you won a fight has no effect on the score.

To compare runs, use the same seed in both modes. The seed controls Python’s random draws. The model can make different decisions each time, so a seed alone won’t reproduce a conversation.

## Explore the code

- [school.py](pompeii/school.py) contains the rules, fighter memory, prompts (`brief`) and Ollama call (`infer`).
- [serve.py](pompeii/serve.py) runs the clock, manages saves and serves the browser interface on this computer.
- [app.js](pompeii/app.js), [index.html](pompeii/index.html) and [style.css](pompeii/style.css) draw the school and its records.

From the project folder, run the offline tests:

```sh
uv run --locked python -B -m unittest discover -s pompeii -v
```

The Python environment is described in `pyproject.toml` and locked in `uv.lock`. Use `uv sync --locked` to set it up explicitly. If dependencies are needed later, use `uv add` and commit both files.

The application still uses only Python's standard library. If you prefer not to install uv, you can run `python -B -X utf8 pompeii/serve.py` directly with Python 3.11+ (use `python3` where appropriate).

The fighters are fictional. The map and portraits are AI-generated illustrations. The [field guide](pompeii/Pompeii%20guide.txt) lists historical sources and explains which rules were invented for the experiment.
