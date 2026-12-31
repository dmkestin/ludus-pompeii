# Ludus · Design decisions

## Practice referee · v3

The owner approved starting v3 in a separate folder. The prototype offers one optional physical attempt per fighter per ranked bout or accepted challenge, at 10 or more energy. This limit, the initial probabilities and the two available effects are experimental design choices. Hybrid language model schools start with the option checked in the form. Existing saves, Classic, Rules, qualifiers and the arena keep their previous choices.

- The fighter selects an ordinary fallback and optionally describes one maneuver in at most 120 characters. A blank attempt uses the ordinary action. Both moves are saved before interpretation. A direct duplicate, malformed description or obvious forbidden demand can be declined locally. An attempt consumes the opportunity even when declined.
- Each remaining attempt goes separately to the school's model. Only the attempt, the two kits, opposing signature, distance and ordinary menu are passed. The referee has no access to the rest of the school or the opposing move. The attempt is model-written and untrusted. The classification can be wrong. It cannot award points or dictate another fighter's wishes.
- The permitted answers are **Existing**, **Unclear**, **Reject**, or a permitted effect paired with one expected move. The first three use the fighter's fallback. A counter may anticipate Strike, a signature attack, Feint, Close, Withdraw or Guard. An evasion can anticipate only the three attacks. Python checks the answer against the exact list. A malformed model reply or provider failure pauses for manual retry. Completed decisions and earlier successful reviews remain saved.
- An accepted attempt replaces the fallback. Python spends 10 energy and checks the opposing move. On a match it rolls 70% for a 12-point counter before gear, or 85% to evade the incoming attack. An incorrect prediction spends the move. Two accepted attempts cannot trigger each other. Yield ends the contest without further attacks or energy costs. No special treatment of a declared relationship or an asserted outcome.
- Each review is a separate clock step. Reviews run in fixture order even if the two fighter requests finish in reverse order. Extra reviews do not advance the fighter turn number or shift the random seed. The Games page shows descriptions only after resolution. Witnesses see a short outcome. The raw attempt stays out of later fighter prompts and the chronicle. Treat full saves and attempts as private.
- Cloud reviews use the ordinary reservation checks. Step makes at most one request. The estimate allows up to six reviews per practice day. The school counts completed model reviews separately. Provider usage, including an invalid billed reply, belongs in the v3 ledger. V3 never writes to v2's ledger, saves or Windows credential. Each version's meter covers that version alone.

## Competition and individual motivations · Hybrid

The owner chose recurring ranked sparring and qualifiers, with fighters free to decide their motivations. Meals are automatic. The model learns the rules and receives no assigned ambition. Each morning it can keep, change or clear one short private intention alongside its regular action. Only its author gets that intention on future turns. The observer can see it in the profile. It can be inaccurate. Separate nighttime reflections remain isolated.

Both fighters choose from the same unresolved round. Save the first move for recovery and withhold it from the browser and the other fighter until both commit. All active fighters witness the bouts. Study and opponent recall draw on public contests since arrival. A recruit gets a new identity and inherits only the vacant equipment class.

Initial design choices for testing include three ranked bouts per fighter, at most one accepted extra challenge each evening on days 1–9, and 3/5/7 rounds in practice, qualifiers and arena. Rating starts at 1000 with a 32-point Elo factor. A seeded lot orders equal ratings. Select the highest-ranked feasible field so every possible qualifier outcome produces compatible arena opponents. Equal qualifier scores advance the higher seed. Inspect whether equipment constraints systematically disadvantage a class.

Saves predating Hybrid and the trial remain Classic. Use Classic plus Blank Slate for the v1 control. A Hybrid versus Classic comparison changes several conditions together, including the instructions, recall, decision frequency and physical rules. Keep conclusions descriptive.

These choices explain the current design. When a choice changes, record the reason and which existing experiments or saves it affects.

## Observe choices without assigning relationships

The research question depends on fighters having alternatives. Keep friendship, rivalry, trust and loyalty open to interpretation. A count of exchanges is useful evidence, but giving a fighter a loyalty score that directs his next choice would change the question.

In the [first trial](docs/first-three-days.md), Victor gave Strabo bread twice. In the replay, Strabo had the lowest energy among the three eligible recipients both times. On the second occasion Celer had no bread. Previous contact, fatigue and chance remain possible explanations. Preserve the distinction between observation and interpretation.

## Use private biographies with no mechanical bonuses

The owner chose personal histories without assigned psychological traits. Each fighter begins with facts about his life, with no scripted ties. The model can decide what to reveal. A former occupation gives no skill bonus. The same basic objective and legal actions apply across casts.

Keep three populations. **Original Twelve** preserves the approved cast. **Generated Twelve** varies names and backgrounds independently of the school seed. **Blank Slate** preserves the earlier behavior for comparisons. Earlier schools keep their original identities and history. Saved biographies remain fixed even if templates change later.

## Keep perspectives separate

The observer can read the full record. Each fighter has up to 24 recent witnessed events. Gemma receives the last six plus directional contact counts for people present and the acting fighter's own biography when applicable. Dialogue can be wrong. Python records what happened. Whispers and replies stay with the participants and the observer.

Classic keeps the original memory window. Hybrid adds dated public bout recall and a self-written priority.

## Persistent memory and independent decisions

The owner approved persistent memory and selective parallel processing. For new Hybrid schools the memory option starts checked. The comparison setting is Hybrid with the box cleared. Earlier schools keep their behavior. A fighter's archive contains events witnessed at the time and changes to his own priority. Retrieval uses the current opponent, next opponent, studied person, conversation and words from his current priority. Personal participation, overlap, category caps and recency affect selection. Up to six older entries fit in an 850-byte JSON allowance. The profile shows the last selection. Cloud estimates allow roughly 300 extra input tokens per decision. No model summarizes memories or assigns attitudes.

After the cutoff, memory-enabled fighters also see their own selection status and next selection date. This supplies a stable answer to a repeated question in the first Sol cycle. Include this prompt change when interpreting comparisons.

Parallelism is optional for each confirmed cloud Hybrid Run. Use the same unresolved world for both combatants. Preserve serial menu order and combat resolution independent of completion order. Save successful moves sealed until both are ready. A group of up to four reflections can finish out of order. Sort saved replies by fighter ID. Pause or failure drains the current group. Each request reserves independently against the same locked meter. Step stays serial. Training and conversations can change other fighters' observations and remain ordered. Ask the owner before each live paid test.

## Keep reflection separate from action

The owner chose observer-only reflection first. In a new Gemma school the observer can opt in to a separate request at lights out for each active fighter. Silence counts as a completed reply. A failed request pauses for retry. Keep the text in per-night files outside fighter state, events and exports. No later request receives a reflection, including its author's next reflection. The accounts can be inaccurate and cannot establish why a fighter acted.

Remembered reflections would change the experiment and need a separate decision. Keep reflections off for the original biography comparison.

## Ground the setting in evidence

Use the [field guide](pompeii/Pompeii%20guide.txt) and [research journal](docs/research-journal.md) for sources. Distinguish documented practices, plausible fictional details and invented mechanics. The cast is fictional. The ration lottery, matchup timing and four-win release rule are simulation choices. Keep future knowledge out of in-world accounts.

## Cloud use is an explicit choice for a new school

The owner approved optional OpenAI support. Keep Gemma as the default and bind one decision maker to the school. Use the same allowed context, action checks and reflection isolation. Each paid Run or Step needs confirmation for that school. The OpenAI request is independent, with low reasoning effort, a strict response format and storage disabled. No automatic fallback, shared chat history or automatic retries.

The key belongs in Windows Credential Manager, outside the browser, school and repository. The local meter reserves before sending, keeps uncertain charges reserved and shares a cumulative limit across this folder. Paid cloud use sends private fighter information to the provider. Test mode blocks real keys and paid calls.

## Preserve the baseline

Keep the [original release](https://github.com/dmkestin/ludus-pompeii/releases/tag/v1.0) available for comparison. Keep the completed v2.0 checkpoint in its original folder and use separate v3 saves. Local Python, Ollama and Gemma 3 12B keep routine use on the owner's computer. Changes to the model, prompt, information shown or location of processing deserve explicit review because they affect comparability or privacy.
