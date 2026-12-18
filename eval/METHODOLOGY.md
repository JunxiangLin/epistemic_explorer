# How the evaluation lines up with the literature

Each measurement here borrows an idea from a source in the literature review. This file
records, for each one, what the source actually did, what this project does, and where
the two differ. The differences are the honest limits of the results.

## Web experiment (`eval/`)

### Citation check (Liu, Zhang & Liang 2023)

- **What they did:** human annotators read each sentence of a generative search engine's
  answer alongside the pages it cited. They judged whether the citations fully supported the
  sentence (citation recall) and whether each citation supported it at least partly
  (citation precision). Commercial engines averaged 51.5% recall and 74.5% precision.
- **What we do:** the same two measures, but Claude does the checking, and the unit is a
  report "point" (often two or three sentences that combine sources), not a single sentence.
- **Differences that matter:**
  - It's an LLM, not a human, doing the checking, so its errors aren't measured.
  - Longer, multi-source points are harder to support "fully," which works against the
    explorer, since it writes more of them.
  - Comparisons with Liu's numbers are rough, not like-for-like.

### Blind LLM judge (Zheng et al. 2023; Panickssery et al. 2024)

- **What they did:** Zheng et al. tested LLM judges against human preferences, finding about
  80% agreement for GPT-4, close to human-to-human agreement. They documented position,
  verbosity and self-enhancement bias, and recommended swapping answer order. Panickssery et
  al. showed models recognize and prefer their own outputs.
- **What we do:** the reports are shuffled and judged twice in different orders, and the
  summary reports how much the scores shift between orders.
- **Differences that matter:**
  - **No human agreement check:** nothing confirms this judge agrees with people on this task.
  - **Verbosity isn't controlled,** and the explorer's reports are longer.
  - **Self-preference can't be ruled out:** the same model wrote every report.

### Proportionality and false balance (Boykoff & Boykoff 2004; Draws et al. 2021)

- **What they did:** Boykoff & Boykoff hand-coded 636 newspaper articles for whether they gave
  "balanced" coverage of a question science had largely settled. Draws et al. ran a user study
  showing that the order and mix of search results shift users' attitudes on debated topics.
- **What we do:**
  - `gap_from_strong_evidence` compares the set's for/against split with the split among
    the strong sources found.
  - `sides_backed_only_by_weak_sources` flags sides held up only by weak evidence.
- **Differences that matter:**
  - **The labels are Claude's,** not human coders'.
  - **"Strong" uses Claude's own quality scores,** which also drive the explorer's selection, so
    the metric is partly circular.
  - **No users are involved,** so this measures what a reader is shown, not what they come to
    believe. Draws et al. would say only the second is the real effect.

### Consensus check (Huemer 2005)

- **What he argues:** when experts agree, a non-expert should defer to the consensus. When they
  don't, the non-expert should suspend judgment.
- **What we do:** `explorer/evidence.py` counts the relevant quality-4+ sources found for a claim.
  If there are at least 3 and at least 75% are on one side, the report is told to give the
  consensus verdict ("well_supported" or "contradicted") unless it can say why not. With fewer
  than 3 strong sources, the report gets no note. Otherwise it just gets the tally.
  `verdict follows a strong-evidence consensus` scores this for all three systems.
- **Differences that matter:**
  - **"Experts" are high-quality sources,** as judged by Claude, not a survey of experts.
  - **The thresholds (3 sources, 75%) are this project's choice.** On the 14 claims they flag
    MMR-autism, AI detectors and nuclear safety.
  - **Earlier wording caused hedging of its own.** A note saying "the evidence isn't clear" moved
    verdicts on claims where most strong sources agreed, so the final version only gives counts
    unless there's a consensus.

### Selection design (Carbonell & Goldstein 1998)

- MMR trades relevance against redundancy. The explorer keeps that core, and adds evidence
  quality, stance coverage and outlet diversity. Those additions are this project's own and
  aren't validated by the original paper.

## Offline experiment (`offline/`)

### FEVER (Thorne et al. 2018)

- **What they did:** human annotators wrote claims from Wikipedia and labeled each as
  SUPPORTS, REFUTES or NOT ENOUGH INFO, marking the exact evidence sentences. The standard
  metrics are label accuracy, evidence recall with five retrieved sentences, and the FEVER
  score (right label with the right evidence).
- **What we do:** the same metrics, the same five-sentence limit, and the same 2017 Wikipedia,
  on a stratified sample of 100 dev claims.
- **This is the part of the evaluation closest to its source.** The ground truth is human, so
  Claude's judgments are never the yardstick.
- **Differences that matter:**
  - **Smaller pool:** pages are prefiltered by title match, so the pool is smaller than full
    Wikipedia, and gold pages whose titles don't appear in the claim can't be found.
  - **Not a full benchmark run:** it's a sample, so the scores don't compare directly with
    published results.
  - **Little disagreement to test:** Wikipedia rarely contradicts itself, so this tests evidence
    recall and grounding more than how a tool handles real disagreement.

### LLM failure measures (Hicks et al. 2024; Liu et al. 2023; Lynch 2016)

- **The worry:** Hicks et al. argue that LLMs are built to produce convincing text, not to
  track the evidence they're given. Lynch worries about knowing that is detached from its
  reasons.
- **What we measure:**
  - **Closed-book accuracy:** Claude answers with no evidence at all, which shows what it
    "knows" without any evidence in front of it.
  - **Right answer without the evidence in hand:** the model gives the correct label even
    though the gold evidence wasn't among the five sentences. That suggests it's answering
    from memory despite being told not to.
  - **Says NOT ENOUGH INFO when evidence is missing:** the evidence-faithful behavior.
  - **Cites a gold sentence when right:** whether a correct answer rests on the right reason.
  - **Confidence when right vs. wrong:** a simple calibration check.
- **Differences that matter:**
  - **None of these come from a published protocol:** they're this project's own way of
    putting the Hicks and Lynch worries into numbers.
  - **"Missing gold evidence" doesn't always mean the five sentences were insufficient,**
    since FEVER's annotators didn't mark every sentence that could work.

## What would close the gaps

- **A human spot check:** about 20 citation judgments and 10 judge comparisons, scored by
  hand. That gives an agreement rate, which is how Liu et al. and Zheng et al. validated
  their measures.
- **A judge from a different model family.** This addresses self-preference.
- **A length control,** such as asking the judge to ignore length, or trimming reports to
  equal length. This addresses verbosity bias.
- **A user study.** Out of scope for the course because of IRB approval, as Prof. Pope noted,
  but it's what would measure belief change the way Draws et al. did.
