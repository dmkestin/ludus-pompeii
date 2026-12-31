# Ludus v3.0 prototype · Pompeii, AD 70

Twelve gladiators live together, train together and compete for arena appearances. You watch. Each fighter can decide what matters to him. Nobody starts with a friend or a rival.

**Returning to the project?** Open the [current handoff](STATUS.md) and [project index](PROJECT.md). Coding agents start with [AGENTS.md](AGENTS.md). The [field guide](pompeii/Pompeii%20guide.txt) explains the controls and the [research journal](docs/research-journal.md) records observations.

V3 uses its own folder on port 8760. V2.0 is preserved on port 8758. The [original version](https://github.com/dmkestin/ludus-pompeii/tree/b15f0c0e8670c9920461c76de4e46443be464543) uses a separate folder and port 8756. Both can use the same Ollama installation.

**What did the fighters remember?** Read the [14-day Sol comparison](experiments/2026-12-31-memory.md) or [replay it offline](experiments/README.md).

## Try the practice referee

Double-click **Start Pompeii.cmd** in the v3 folder. Choose **Schools → New school → Hybrid** and Gemma or a cloud model. Leave **Practice referee** checked and press **Run**. No paid calls happen without confirmation. The first ranked bout starts at 10:00 on Day 1. The fighters decide whether to improvise.

Watch **Games** or expand a completed bout. Each attempt shows the description, fallback, ruling and result. **Chronicle → Referee** filters public rulings. Each fighter can try one maneuver per ranked bout or accepted challenge. After both moves are sealed an independent request to the same model can classify each attempt. Python resolves a counter or evasion, or uses the ordinary fallback. Step handles one decision, review or clock transition. The referee stays out of qualifiers and arena bouts. See [how rulings work](DECISIONS.md#practice-referee--v3).

For a comparison, uncheck **Practice referee** in a fresh school. Rules only and Classic use ordinary moves.

## Watch a competitive cycle

Open **Start Pompeii.cmd → Schools → New school → Hybrid**. Choose Gemma for local AI or Rules only for a quick random demonstration. Set **Run settings** to 14 days for one cycle. Open **Games** for standings, upcoming bouts and results. Expand a result to compare both fighters’ moves. Click a portrait to read the latest private priority.

Meals are provided. Every fighter gets three scheduled ranked bouts over nine days. Extra challenges require consent. On day 10 the highest-ranked compatible eight qualify. Four winners from days 11 and 12 prepare on day 13 and fight two public bouts on day 14. Only public wins count toward the four needed for release. Recruits arrive next cycle.

Existing schools keep their rules. The bundled trial and saves predating Hybrid use **Classic**. For the original control, choose **Classic → Blank Slate**. Classic has the ration lottery, one regular daily decision and a shared goal. Hybrid has two regular choices, separate priorities and more frequent model requests. No school is converted.

## Memory and parallel decisions

**Persistent memory** starts checked in the new Hybrid school form. Leave it on to keep witnessed exchanges, rounds, results, care, qualification notices and changes of priority. Turn it off to repeat the first Hybrid experiment. Existing schools retain their settings.

Click a portrait to see the older entries selected for the last decision. **Explore memory archive** opens a snapshot you can search by name, phrase or type. A fighter receives up to six relevant older entries alongside his six recent events. Past statements record what someone said. Intentions can change. Rules only previews recall without sending anything. The memory option also supplies selection status and the next selection day from the cutoff onward.

For a Hybrid cloud school, press **Run** and check **Run independent decisions in parallel** in the confirmation dialog. Both combatants can choose together. If you enabled observer reflections, up to four fighters can reflect at once. Training, conversations and responses stay in school order. Step makes at most one request. Classic, Rules only and local Gemma stay sequential. The checkbox is remembered in this tab after confirmation until you switch schools or reload.

Pause lets requests already in the group finish. If one fails, Ludus saves the successes and pauses. Review the error and reservations before confirming another run. Only missing answers are requested on resume. Speed depends on response times and account limits.

Parallel execution adds no planned calls. The estimate adds 300 input tokens per regular or combat decision for memory, including replies. Actual token counts vary. Older whispers and priorities can be sent on later cloud turns to the extent that the acting fighter knew them. Observer reflections never enter the archive. Private priority records are excluded from the chronicle export. Keep the full school folder private, including daily memory files.

**[Read the first three days of the Classic trial](docs/first-three-days.md)**

![The school at eight in the morning. Felix is deciding what to do while the roster and next bout are visible beside the courtyard.](docs/preview.png)

## Choose a population

Open **Schools → New school**. Choose **Original Twelve** for the approved biographies, **Generated Twelve** for a new cast, or **Blank Slate** for the original names without biographies. Older saves and the recorded trial continue as Blank Slate. Starting a new school keeps your other schools available.

Click a portrait and expand **Personal history** to read the fighter's account. Only his own history goes to the selected model on his turn. Histories are fictional and stay fixed as saved. Rules only ignores them. All three populations reuse the illustrations, equipment and starting stats.

To repeat a generated cast in this version, enter the same **Roster number**. The **School seed** controls the surrounding events. Find both under **Records**. See the [research journal](docs/research-journal.md) for the comparison plan and limits.

## Read observer reflections

In **Schools → New school**, choose a language model and check **Observer reflections**. For a short look, set **Run settings** to one day, apply and press **Run**. At dawn, open **Records → Observer reflections**. Use **Earlier** and **Later** to compare nights.

At lights out each active fighter gets one extra request to the selected model and can remain silent. This takes extra time. The replies are generated accounts that can contain mistakes. No fighter receives them in later prompts. They stay in separate files inside the school folder, outside the chronicle and its export. Keep the folder private, including any synced copies. The option starts off and existing schools stay as they were.

## What happened in the first Classic run?

On day two, Varro gave Victor bread. That evening Victor gave a portion to Strabo. The next morning he fed Strabo again.

> **Victor** “Strabo, may your strength return quickly with rest.”

Was Victor choosing the same person because of their history, or was Strabo simply nearby? The trial gives you a question to investigate. Try several schools and compare repeat gifts with how often those fighters had the chance to meet.

## Try it with just Python

1. Install [Python 3.11 or newer](https://www.python.org/downloads/) and open the v3 project folder. No extra Python packages are required.
2. On Windows, double-click **Start Pompeii.cmd**. On macOS or Linux, run `python3 -B pompeii/serve.py` from the extracted folder. Leave the terminal open. The page opens at [127.0.0.1:8760](http://127.0.0.1:8760).
3. Choose **Schools → First live trial**. It opens paused at dawn on day four. Look in **Chronicle** for the conversations, **Games** for the bout and **Records** for the results.
4. To run a new simulation without a model, choose **Schools → New school → Rules only → Create school**, then **Run**. Fighters pick random legal actions without dialogue. Use **Step** to watch one choice or clock change at a time.

## Let Gemma make the decisions

Install and start [Ollama](https://ollama.com/download). In a terminal, download the model once.

```sh
ollama pull gemma3:12b
```

Choose **Schools → New school → Gemma 3 12B → Create school**, then **Run**. The first call can take a while. Ranked bouts start on day one in Hybrid. Classic opens its games on day three. By default, the clock pauses after seven simulated days.

The simulation runs on your computer. Each completed turn saves to `pompeii/saves/`, which Git ignores. The app copies the example there on first launch so you can continue it without changing the original. An exported chronicle includes private conversations between fighters.

## Optional OpenAI setup on Windows

V3 uses its own Windows credential if saved. Otherwise it can read the existing v2 key. If you already have that key, skip to step 4. The v3 setup tool only changes the v3 credential. Removing it restores the fallback to v2. The two versions have separate spending limits.

Local Gemma remains the default. Existing saves keep their decision maker. Cloud schools send each acting fighter's perspective to OpenAI, including any biography and recent witnessed whispers. If enabled, nightly reflections also use the selected model. The school, rules and saves stay on this PC. Ludus requests `store: false`. API abuse monitoring may still retain data. See [OpenAI data controls](https://developers.openai.com/api/docs/guides/your-data).

1. Sign in to [API billing](https://platform.openai.com/settings/organization/billing/overview) and check the organization and credits. API usage is billed separately from ChatGPT. See the [OpenAI quickstart](https://developers.openai.com/api/docs/quickstart).
2. Create a dedicated secret key named **Ludus** on the [API keys page](https://platform.openai.com/api-keys). Copy it privately. Keep it out of chat, screenshots and project files.
3. Double-click [Set up OpenAI.cmd](Set%20up%20OpenAI.cmd). Paste once with Ctrl+V and press Enter. The input stays hidden. When you see **Saved**, clear your clipboard. Windows Credential Manager holds the local key. Run the same helper to replace or remove it. Revoke a compromised key on the API keys page.
4. If a previous version is running, use **Save & close** first. Open **Start Pompeii.cmd → Schools → New school**. Choose **GPT-6.2 Sol · paid cloud** for a first try, subject to account access. Set school seed 70 and create the school. No request has been made yet.
5. Click **Step**, review the shared limit and confirm only when ready for one paid request. Check the decision and meter before a longer run. A key error, unavailable model or uncertain response pauses the clock. There is no automatic retry or fallback.

If a step fails, read the banner before replacing a key. Ludus summarizes recognized errors and may show a request ID for support. For a missing `api.responses.write` permission, check **Model capabilities → Responses → Write** and your project role. If the reason is unclear, keep the school paused. Never share your key. After a software update, use **Save & close** and restart the launcher to load the new messages.

The shared limit starts at $10 across all cloud schools in this saves folder. You can change the total in the confirmation window. This local estimate cannot cap the provider's bill. Check [usage](https://platform.openai.com/usage) and [pricing](https://developers.openai.com/api/docs/pricing). The high estimate allows up to six extra model reviews per day when enabled. The Hybrid preview assumes 46 decisions daily and 2,000 input tokens each. Classic assumes 16 and 1,500 respectively. Both estimate 100–500 output tokens and add 12 daily requests for optional reflections. Actual requests and reasoning vary. Hybrid sends the acting fighter’s own priority and may include public bout records.

Before each request Ludus reserves an allowance for input and the maximum output. Reported input and output tokens replace that reservation at standard prices, ignoring cache discounts. An unknown charge stays reserved even after restart. Check billing before increasing the limit. Back up `pompeii/saves/cloud-usage.json` with the schools. A separate folder or restoring an old backup can change the local total.

## How one model plays twelve people

1. **Python prepares a turn.** It selects the next fighter, gathers his private biography if present, stats, recent observations and contact history, and lists the people and actions available to him. A whispered exchange stays out of other fighters’ memories.
2. **The selected model chooses.** Python sends that fighter’s perspective to local Ollama or, for a confirmed cloud school, OpenAI. The model returns an action, a target and a line of dialogue. All twelve fighters take turns using the same model.
3. **Python referees.** It checks the choice, applies costs and consequences, and records who saw what. In Hybrid, it holds the first move until the other fighter chooses. Each round uses two independent fighter decisions plus any separate practice reviews. Each fighter can set a priority with his morning action. Ludus supplies that intention back to him on future turns. This requires no fine-tuning or additional request.

To compare runs, use the same seed in both modes. The seed controls Python’s random draws. The model can make different decisions each time, so a seed alone won’t reproduce a conversation.

## Explore the code

- [originals.json](pompeii/originals.json) contains the twelve fixed biographies. [histories.py](pompeii/histories.py) builds the roster for each new school.
- [school.py](pompeii/school.py) contains shared behavior and Classic rules. [hybrid.py](pompeii/hybrid.py) contains competition, recall and Hybrid prompts.
- [serve.py](pompeii/serve.py) runs the clock, manages saves and serves the browser interface on this computer.
- [app.js](pompeii/app.js), [index.html](pompeii/index.html) and [style.css](pompeii/style.css) draw the school and its records.

Run the offline tests from the project folder with `python -B -m unittest discover -s pompeii -v`. Use `python3` if that is the Python command on your system.

The fighters are fictional. The map and portraits are AI-generated illustrations. The [field guide](pompeii/Pompeii%20guide.txt) lists historical sources and explains which rules were invented for the experiment.
