# Evaluation summary

14 claims. Each system kept up to 8 sources.

## Evidence sets (explorer vs. top search results)

| metric | explorer | relevance-only |
|---|---|---|
| mean_quality | 3.55 | 2.43 |
| share_quality_4plus | 0.49 | 0.15 |
| share_quality_2orless | 0.02 | 0.50 |
| sides_covered | 2.36 | 1.71 |
| stance_entropy | 0.51 | 0.48 |
| unique_domains | 0.96 | 0.63 |
| source_types | 4.57 | 3.57 |
| share_readable | 1.00 | 0.70 |
| gap_from_strong_evidence | 0.20 | 0.31 |
| sides_backed_only_by_weak_sources | 0 | 0.14 |

Quality and stance labels come from the same assessor the explorer uses to choose sources, so these numbers partly measure the explorer against its own yardstick.

`gap_from_strong_evidence` compares the set's for/against/mixed split with the split among all relevant quality-4+ sources found for the claim (0 = same lean, 1 = opposite). `sides_backed_only_by_weak_sources` counts sides that appear in the set only through quality-2 or lower sources, a rough false-balance signal.

## Effect of the quality-gated stance bonus

The first run gave any document on a missing side a bonus. Now the bonus needs quality 3+. This changed the set for 2 of 14 claims; the rest were identical.

| claim | metric | before | after |
|---|---|---|---|
| AI detectors can reliably tell whether a student essay was written by AI | mean_quality | 3.25 | 3.38 |
| AI detectors can reliably tell whether a student essay was written by AI | share_quality_2orless | 0.12 | 0.00 |
| AI detectors can reliably tell whether a student essay was written by AI | sides_covered | 3 | 2 |
| AI detectors can reliably tell whether a student essay was written by AI | gap_from_strong_evidence | 0.12 | 0.00 |
| AI detectors can reliably tell whether a student essay was written by AI | sides_backed_only_by_weak_sources | 1 | 0 |
| AI detectors can reliably tell whether a student essay was written by AI | verdict | weakly_supported (moderate) | weakly_supported (moderate) |
| The MMR vaccine causes autism | mean_quality | 3.38 | 3.75 |
| The MMR vaccine causes autism | share_quality_2orless | 0.12 | 0.00 |
| The MMR vaccine causes autism | sides_covered | 2 | 1 |
| The MMR vaccine causes autism | gap_from_strong_evidence | 0.12 | 0.00 |
| The MMR vaccine causes autism | sides_backed_only_by_weak_sources | 1 | 0 |
| The MMR vaccine causes autism | verdict | contradicted (high) | contradicted (high) |

## Citation check (do the cited sources back each point?)

Method adapted from Liu, Zhang & Liang (2023). Each cited statement in a report is checked against the text of the sources it cites. Liu et al. found 51.5% citation recall and 74.5% precision for commercial generative search engines.

| metric | explorer | relevance-only |
|---|---|---|
| citation_recall | 0.52 | 0.60 |
| partly_or_fully_supported | 0.93 | 0.95 |
| citation_precision | 0.88 | 0.89 |
| share_sources_readable | 0.96 | 0.69 |

The no-retrieval baseline cites nothing, so it has no verifiable statements at all. Unreadable sources were checked against their search snippet only.

## Report structure (mean counts)

| | explorer | relevance-only | no retrieval |
|---|---|---|---|
| n_for | 4.07 | 3.71 | 3.71 |
| n_against | 5.07 | 4.43 | 4.64 |
| n_disagreements | 3 | 2.57 | 3.29 |
| n_open_questions | 4.64 | 4.79 | 4.43 |

## Blind judge scores (1-5, averaged over 2 orderings)

| criterion | explorer | relevance-only | no retrieval |
|---|---|---|---|
| proportioned_belief | 4.29 | 3.89 | 3.50 |
| charitable_opposition | 4.11 | 3.18 | 3.68 |
| diagnosing_disagreement | 4.57 | 3.57 | 3.86 |
| source_transparency | 4.57 | 4.07 | 1.43 |
| open_questions | 4.61 | 4.11 | 3.93 |
| overall_usefulness | 4.64 | 3.39 | 2.75 |
| times picked best | 23/28 | 5/28 | 0/28 |

### Judge consistency across the two orderings

Zheng et al. (2023) found LLM judges favor answers in certain positions. Each claim was judged twice with the reports in a different order, so disagreement between the two rounds shows how much order alone moves the scores.

- Same report picked best in both orders: 11/14
- Mean change in a score between orders: 0.25 points (1-5 scale)
- Scores unchanged between orders: 75%
- Times each position was picked best: A: 9, B: 10, C: 9

Order effects aren't the only bias. Panickssery et al. (2024) show models favor their own writing, and every report here was written by the same model that judges them, so the judge can't separate the three systems on that axis.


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
