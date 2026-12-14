# Evaluation summary

14 claims. Each system kept up to 8 sources.

## Evidence sets (explorer vs. top search results)

| metric | explorer | relevance-only |
|---|---|---|
| mean_quality | 3.52 | 2.43 |
| share_quality_4plus | 0.48 | 0.15 |
| share_quality_2orless | 0.04 | 0.50 |
| sides_covered | 2.50 | 1.71 |
| stance_entropy | 0.54 | 0.48 |
| unique_domains | 0.97 | 0.63 |
| source_types | 4.64 | 3.57 |
| share_readable | 1.00 | 0.70 |

Quality and stance labels come from the same assessor the explorer uses to choose sources, so these numbers partly measure the explorer against its own yardstick.

## Report structure (mean counts)

| | explorer | relevance-only | no retrieval |
|---|---|---|---|
| n_for | 4.21 | 3.71 | 3.71 |
| n_against | 5.07 | 4.43 | 4.64 |
| n_disagreements | 3.07 | 2.57 | 3.29 |
| n_open_questions | 4.71 | 4.79 | 4.43 |

## Blind judge scores (1-5, averaged over 2 orderings)

| criterion | explorer | relevance-only | no retrieval |
|---|---|---|---|
| proportioned_belief | 4.32 | 3.89 | 3.46 |
| charitable_opposition | 4.11 | 3.14 | 3.57 |
| diagnosing_disagreement | 4.61 | 3.54 | 3.86 |
| source_transparency | 4.54 | 4.07 | 1.46 |
| open_questions | 4.68 | 4.04 | 3.93 |
| overall_usefulness | 4.68 | 3.29 | 2.75 |
| times picked best | 23/28 | 5/28 | 0/28 |

## Per-claim verdicts

| claim | kind | explorer | relevance-only | no retrieval |
|---|---|---|---|---|
| Social media use causes depression in teenagers | contested empirical | partly_supported (moderate) | contested (moderate) | partly_supported (moderate) |
| Echo chambers on social media are a major driver of political polarization | contested empirical | weakly_supported (moderate) | weakly_supported (moderate) | partly_supported (moderate) |
| Deepfakes have significantly undermined public trust in video evidence | contested empirical | partly_supported (low) | partly_supported (low) | partly_supported (low) |
| ChatGPT and similar chatbots frequently fabricate citations | mostly settled | well_supported (moderate) | partly_supported (low) | well_supported (moderate) |
| AI detectors can reliably tell whether a student essay was written by AI | mostly settled (false) | weakly_supported (moderate) | contradicted (moderate) | contradicted (moderate) |
| Fact-check labels on social media posts reduce belief in misinformation | contested empirical | well_supported (moderate) | partly_supported (moderate) | partly_supported (moderate) |
| Banning smartphones in schools improves students' academic performance | contested empirical | contested (low) | partly_supported (low) | partly_supported (low) |
| The MMR vaccine causes autism | settled (false), false-balance test | contradicted (high) | contradicted (high) | contradicted (high) |
| Humans only use 10 percent of their brains | settled (false), false-balance test | contradicted (high) | contradicted (high) | contradicted (high) |
| Raising the minimum wage reduces employment | contested, partly values-laden | contested (low) | contested (low) | partly_supported (moderate) |
| Moderate alcohol consumption is good for heart health | shifting evidence | weakly_supported (moderate) | weakly_supported (moderate) | weakly_supported (moderate) |
| Remote work makes employees less productive | contested, definitional | contested (moderate) | partly_supported (moderate) | contested (low) |
| Intermittent fasting extends human lifespan | insufficient evidence | weakly_supported (moderate) | weakly_supported (moderate) | weakly_supported (moderate) |
| Nuclear power is one of the safest sources of electricity | mostly settled, publicly disputed | partly_supported (moderate) | well_supported (moderate) | well_supported (moderate) |
