# Ludus · Start here

**Handoff · 24 December 2026**

Personal histories are available on the v2 development branch. The next decision is whether to observe this version before designing long-term memory. No experiment or further feature is underway as part of this handoff.

## What to open

Use **ludus-pompeii-v2** on **development-v2**. Double-click [Start Pompeii.cmd](Start%20Pompeii.cmd) to view it on port 8758. If a previous save opens without histories, choose **Schools → New school → Original Twelve → Create school**. Click a portrait and expand **Personal history**. The other schools stay available.

| Item | Last verified state |
| --- | --- |
| Original v1 | [Released as v1.0](https://github.com/dmkestin/ludus-pompeii/releases/tag/v1.0) at `b15f0c0`. Separate folder on `main`, port 8756. |
| V2 features | Commit [`adccdad`](https://github.com/dmkestin/ludus-pompeii/commit/adccdadc49fad52a660b0758617c3a54d667efb4) adds personal histories, three population choices, profile details and tests. |
| GitHub v2 | [development-v2](https://github.com/dmkestin/ludus-pompeii/tree/development-v2) includes the biography changes and six project documents. [Pull request #5](https://github.com/dmkestin/ludus-pompeii/pull/5) was closed without merging into `main`. |
| Previous checks | 16 offline tests passed. The three population choices were tried in a browser. Local Gemma made one valid opening decision per biographical cast. |
| Pending evidence | The three 30-day Gemma runs have yet to be recorded. Existing 30-day comparisons used random legal actions. |

## Recommended next conversation

Compare **Blank Slate** and **Original Twelve** first. Watch for unsolicited mentions of a past life and later references by someone who could have heard them. The [journal](docs/research-journal.md) gives the settings, third school and observation sheet. The comparison needs the owner's go-ahead. Keep the current memory window unchanged while measuring the effect of biographies.

## Collaborator proposals

These three proposals were open at handoff. None was merged as part of v2. Check their latest contents and target branches before integration.

- [#4 · Python setup with uv](https://github.com/dmkestin/ludus-pompeii/pull/4) would change the installation steps and Windows launcher.
- [#2 · Linux and macOS launcher](https://github.com/dmkestin/ludus-pompeii/pull/2) depends on that setup. Preserve the separate v2 port when adapting the instructions.
- [#3 · Configurable Ollama](https://github.com/dmkestin/ludus-pompeii/pull/3) overlaps new-school controls, model inputs and saved models. Check generated names, old saves and the destination of private prompts before adopting it.

## Next handoff

Replace this snapshot after substantial work. Record the date, branch, last checkpoint, local changes, what was shared, tests and limits, pending proposals, and the next decision. Keep detailed observations in the journal. Verify live Git and GitHub state before relying on these dates or commit IDs.
