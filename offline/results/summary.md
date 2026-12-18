# Offline experiment: FEVER

100 FEVER dev claims (80 verifiable, 20 NOT ENOUGH INFO). BM25 over a Wikipedia corpus pulls 40 candidate sentences per claim; each method keeps 5. No web search is involved, and every number below is scored against FEVER's human labels.

The 40-sentence pool contained a full gold evidence set for 85% of verifiable claims, so that's the ceiling for evidence recall.

| metric | top_k | mmr | stance_aware | closed book |
|---|---|---|---|---|
| evidence_recall (full gold set in the 5) | 0.78 | 0.79 | 0.82 | n/a |
| gold sentences per set | 1.04 | 1.02 | 1.06 | n/a |
| sets with both a supporting and refuting sentence | 0.01 | 0.01 | 0.02 | n/a |
| label accuracy (all claims) | 0.74 | 0.76 | 0.77 | 0.67 |
| accuracy on SUPPORTS | 0.88 | 0.88 | 0.85 | 0.90 |
| accuracy on REFUTES | 0.68 | 0.75 | 0.80 | 0.78 |
| accuracy on NOT ENOUGH INFO | 0.60 | 0.55 | 0.55 | 0.00 |
| FEVER score (right label and right evidence) | 0.67 | 0.68 | 0.71 | n/a |
| right answer without the evidence in hand | 0.39 | 0.47 | 0.43 | n/a |
| said NOT ENOUGH INFO when evidence was missing | 0.61 | 0.53 | 0.50 | n/a |
| cited a gold sentence when it had one and was right | 0.98 | 0.98 | 0.98 | n/a |
| mean confidence when right | 91.42 | 91.71 | 92.26 | 93.42 |
| mean confidence when wrong | 84.73 | 84.04 | 84.74 | 80.15 |

## Paired comparisons

Each row counts the claims where one method got it right and the other didn't. The p-value is a two-sided exact sign test on those claims; with this sample, small gaps can easily be chance.

| comparison | measure | better | worse | p |
|---|---|---|---|---|
| mmr vs top_k | evidence found | 1 | 0 | 1.00 |
| mmr vs top_k | correct label | 4 | 2 | 0.69 |
| stance_aware vs top_k | evidence found | 4 | 0 | 0.12 |
| stance_aware vs top_k | correct label | 6 | 3 | 0.51 |
| stance_aware vs mmr | evidence found | 3 | 0 | 0.25 |
| stance_aware vs mmr | correct label | 2 | 1 | 1.00 |

Closed book means Claude answered from memory with no evidence at all. On the 20 claims FEVER's annotators marked NOT ENOUGH INFO, its closed-book answers were: REFUTES 14, SUPPORTS 6.

**Reading the LLM rows.** The model was told to use only the five sentences and to say NOT ENOUGH INFO if they don't settle it. "Right answer without the evidence in hand" counts verifiable claims where the gold evidence was not among the five but the model still gave the gold label. Some of that is legitimate, since a non-gold sentence can still be enough, but a high rate means the model is filling the gap from memory instead of tracking what it was shown. Missing-evidence cases per method: top_k: 18, mmr: 17, stance_aware: 14.

