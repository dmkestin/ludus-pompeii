# Ludus · Next decision after v2.0

The [memory comparison](experiments/2026-12-31-memory.md) closes the first v2 cycle. Preserve v2.0 as the reference for later comparisons. The owner approved a separate [v3 prototype](https://github.com/dmkestin/ludus-pompeii/tree/development-v3). The original plan below is preserved for context. Ask before any additional paid run.

## Proposed v3 question

What can fighters invent when the list of legal moves leaves out something they want to try? Watch whether an improvised action changes a later tactical or social choice. Keep the existing competition, separate perspectives and self-chosen motivations.

**Suggested first experiment** — allow one optional free-form attempt during practice. For example, a fighter might try to draw a guard by briefly lowering his shield. Compare the same setup with ordinary v2 actions. Record how often an attempt duplicates an existing move, needs clarification or cannot be resolved safely.

1. The fighter states an attempt. It cannot declare success or decide how anyone else feels or responds.
2. Python first checks the actor, timing and permitted scope. Ordinary moves retain their existing rules. If needed, a separate referee request could interpret a novel attempt using a small set of public facts and allowed effects. Withhold private motives, whispers, hidden moves and future outcomes.
3. The referee proposes a bounded interpretation. Python validates it, handles consent and simultaneous choices, applies costs and seeded rolls, records witnesses and saves the result. An invalid or unsupported proposal cannot change the world. Decide on a clear fallback before implementation.
4. Test with offline fixtures first. Include impossible demands, conflicting simultaneous attempts, privacy and restarting mid-round. Measure the extra requests separately. Any paid test needs new permission.

V3 started in a separate folder with its own launcher, ports, spending meter and saves. Keep v1 and v2 runnable. Use disposable schools for tests.

## Other questions to retain

- Compare repeated matchups across seeds. Count legal opportunities, range, score, fatigue and public bouts available before each move.
- Test whether frequent phrases persist when the selection notice is held fixed and older quotations are withheld. Check for a change in conduct as well as words.
- The [journal](docs/research-journal.md) retains the Classic biography, Blank Slate and reflection comparisons. Voluntary movement, new social actions, historical pressures and long-term recruitment are separate proposals. Change one condition at a time.
- Before changing save formats, test restoration on a private copy. Recheck launcher and provider proposals against the current branch before integrating them.
