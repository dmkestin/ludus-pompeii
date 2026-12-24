# Ludus · Design decisions

These choices explain the current design. When a choice changes, record the reason and which existing experiments or saves it affects.

## Observe choices without assigning relationships

The research question depends on fighters having alternatives. Keep friendship, rivalry, trust and loyalty open to interpretation. A count of exchanges is useful evidence, but giving a fighter a loyalty score that directs his next choice would change the question.

In the [first trial](docs/first-three-days.md), Victor gave Strabo bread twice. In the replay, Strabo had the lowest energy among the three eligible recipients both times. On the second occasion Celer had no bread. Previous contact, fatigue and chance remain possible explanations. Preserve the distinction between observation and interpretation.

## Use private biographies with no mechanical bonuses

The owner chose personal histories without assigned psychological traits. Each fighter begins with facts about his life, with no scripted ties. The model can decide what to reveal. A former occupation gives no skill bonus. The same basic objective and legal actions apply across casts.

Keep three populations. **Original Twelve** preserves the approved cast. **Generated Twelve** varies names and backgrounds independently of the school seed. **Blank Slate** preserves the earlier behavior for comparisons. Earlier schools keep their original identities and history. Saved biographies remain fixed even if templates change later.

## Keep perspectives separate

The observer can read the full record. Each fighter has up to 24 recent witnessed events. Gemma receives the last six plus directional contact counts for people present and the acting fighter's own biography when applicable. Dialogue can be wrong. Python records what happened. Whispers and replies stay with the participants and the observer.

Long-term recall is still a proposal. The preferred starting point is dated factual events with a clear source. Consider how retrieval itself could bias choices before introducing interpretations or summaries.

## Ground the setting in evidence

Use the [field guide](pompeii/Pompeii%20guide.txt) and [research journal](docs/research-journal.md) for sources. Distinguish documented practices, plausible fictional details and invented mechanics. The cast is fictional. The ration lottery, matchup timing and four-win release rule are simulation choices. Keep future knowledge out of in-world accounts.

## Preserve the baseline

Keep the [original release](https://github.com/dmkestin/ludus-pompeii/releases/tag/v1.0) available for comparison. Work in the v2 folder with separate saves. Local Python, Ollama and Gemma 3 12B keep routine use on the owner's computer. Changes to the model, prompt, information shown or location of processing deserve explicit review because they affect comparability or privacy.
