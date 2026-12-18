# Epistemic Explorer

Final project for PHIL 1300, Knowledge in a Digital World (Fall 2026). Junxiang Lin.

You give Epistemic Explorer a claim. Instead of an answer, it returns a map of the evidence:

- the strongest evidence for and against the claim
- how far each source can be trusted
- where informed sources disagree, and why
- what's still unresolved

This README explains how the tool works and what the evaluation found. Setup and commands are in [RUNNING.md](RUNNING.md). Each measure, and the paper it comes from, is explained in [eval/METHODOLOGY.md](eval/METHODOLOGY.md).

## The question

Search engines rank pages by relevance, and AI chatbots give one fluent answer. Neither is designed to show the whole range of views and evidence on a question. The project asks whether retrieval that deliberately aims for **coverage, source reliability, and disagreement in proportion to the evidence** gives a better picture of a claim than:

1. **Relevance only:** the top search results for the claim as typed, summarized the same way.
2. **No retrieval:** a language model answering from its own knowledge.

The three criteria come from the literature review:

- **Coverage:** Nguyen on epistemic bubbles and coverage-reliability.
- **Source reliability:** Origgi, and Shah & Bender.
- **Proportion:** Huemer on deferring to expert consensus, and Boykoff & Boykoff on "balance as bias."

## How it works

1. **Plan searches.** For each claim, Claude writes six searches aimed at different angles: support, criticism, reviews, primary data, critiques of method, and fact-checks. It also searches for the claim exactly as typed.
2. **Search and read.** Claude's web search gathers about 50 candidate pages, and the tool pulls the main text from each one.
3. **Assess each page.** Each page gets a relevance score and a stance (for, against, or mixed). It also gets an evidence-quality score from 1 (anecdote or marketing) to 5 (systematic review or authoritative body), plus a note on what its evidence rests on.
4. **Select 8 sources.** The tool picks sources one at a time, favoring:
   - high quality and relevance
   - sides, source types, and outlets not yet in the set
   - sources that don't repeat what's already there

   It adapts Carbonell & Goldstein's Maximal Marginal Relevance (MMR). Two rules guard against false balance: quality-1 sources are never picked, and a source only gets credit for adding a missing side if its quality is 3 or higher. So "balance" can't put an anecdote on equal footing with a meta-analysis.
5. **Write the report.** The output is a structured report covering:
   - evidence for and against, with citations
   - reliability notes for each source
   - each disagreement, labeled by type: empirical, methodological, definitional, or values
   - open questions
   - a verdict, with a confidence level

The app runs locally, with a web page where you type a claim and read the report. A chart shows every candidate source by stance and quality, and which ones were chosen.

## Evaluation 1: Real web claims

**Setup:** 14 claims, each run through all three systems. The mix:

- contested empirical questions, like social media and teen depression, or the minimum wage
- settled claims that are still publicly disputed, used to test for false balance, like MMR–autism and "we only use 10% of our brains"
- claims where the honest answer is "we don't know yet," like intermittent fasting and lifespan

Full tables are in [eval/results/summary.md](eval/results/summary.md).

### The sources each system ended up with

| | Explorer | Relevance only |
|---|---|---|
| Mean evidence quality (1–5) | **3.55** | 2.43 |
| Share of sources that are strong (quality 4+) | **49%** | 15% |
| Share of sources that are weak (quality 2 or lower) | **2%** | 50% |
| Sides covered, out of for, against, and mixed | **2.36** | 1.71 |
| Gap between the set's lean and the lean of the strong sources found (0 = same) | **0.20** | 0.31 |
| Sides represented only by weak sources | **0** | 0.14 per claim |

### Do the cited sources back up the report?

This follows Liu, Zhang & Liang (2023), who found that commercial AI search engines fully supported only 51.5% of their sentences with citations, and that 74.5% of their citations were accurate. Here, every cited point in a report was checked against the text of the sources it cites.

| | Explorer | Relevance only |
|---|---|---|
| Points fully supported by their citations | 52% | 60% |
| Points at least partly supported | 93% | 95% |
| Citations that support their point | 88% | 89% |

The no-retrieval baseline cites nothing, so none of its claims can be checked.

### Blind comparison

A separate Claude instance scored the three reports from 1 to 5, without knowing which system wrote which. Each claim was judged twice, with the reports in a different order each time.

| | Explorer | Relevance only | No retrieval |
|---|---|---|---|
| Confidence matched to the evidence | **4.29** | 3.89 | 3.50 |
| Fair treatment of opposing views | **4.11** | 3.18 | 3.68 |
| Explains why sources disagree | **4.57** | 3.57 | 3.86 |
| Source transparency | **4.57** | 4.07 | 1.43 |
| Honest about open questions | **4.61** | 4.11 | 3.93 |
| Overall usefulness | **4.64** | 3.39 | 2.75 |
| Picked as best | **23 / 28** | 5 / 28 | 0 / 28 |

The same report was picked best in both orders for 11 of 14 claims. Changing only the order moved a score by 0.25 points on average.

### What stood out

- **The settled false claims came out right.** All three systems rated MMR–autism and "10% of the brain" as *contradicted, high confidence*.
- **False balance still got in.** In the first version, a missing "supports" side let a GPTZero marketing page (quality 2) into the set on AI detectors. A weak supporting source got into the MMR–autism set the same way. Requiring quality 3+ for the missing-side bonus fixed both, and changed nothing else.
- **The explorer sometimes hedges too much.** On nuclear safety, it said "partly supported" while both baselines said "well supported." On AI detectors, it said "weakly supported" where the baselines said "contradicted." In both cases the text of its report is stronger than its verdict. Looking for disagreement can make a settled question look more open than it is.
- **Better sources didn't mean better citations.** The explorer's sources were much stronger, but its points were fully supported by their citations no more often than the baseline's (52% vs. 60%). Retrieval improved the sources more than it improved how faithfully the model used them.

## Evaluation 2: Offline, no web search

The first evaluation leans on Claude for searching, judging quality, and judging the results. The second removes Claude from retrieval and scoring.

- **Data:** 100 claims from FEVER (Thorne et al. 2018), a fact-checking dataset where human annotators labeled each claim (supported, refuted, or not enough information) and marked the Wikipedia sentences that prove it.
- **Retrieval:** a standard keyword ranker (BM25) over Wikipedia pulls 40 candidate sentences per claim.
- **Three ways of keeping 5 sentences:**
  - top 5 by relevance
  - MMR (diversity, no LLM)
  - stance-aware MMR, which fills a missing supporting or refuting side
- **Scoring:** against the human labels, not Claude's judgment.

| | Top 5 by relevance | MMR | Stance-aware |
|---|---|---|---|
| Human-marked evidence found among the 5 | 78% | 79% | **82%** |
| Correct verdict | 74% | 76% | **77%** |
| Correct verdict on claims that are false | 68% | 75% | **80%** |
| Correct verdict *and* correct evidence (FEVER score) | 67% | 68% | **71%** |

Stance-aware selection found the evidence on 4 claims that relevance ranking missed, and never the reverse. With 100 claims that isn't statistically significant (p = 0.12), so it's a consistent trend rather than proof. Most of the gain is on false claims. A likely reason is that the sentence refuting a claim often isn't the one that best matches the claim's wording.

### How the language model behaved

The same experiment shows how the LLM handles missing evidence. These results came out the most clearly.

- **It always gave a verdict.** Without evidence, on the 20 claims the annotators marked "not enough info," Claude never said there wasn't enough information. It gave a verdict every time, and its average confidence when wrong was 80/100.
- **It filled gaps from memory.** Told to use only the 5 sentences, it still gave the right answer 39–47% of the time when the evidence wasn't there. It admitted "not enough info" only 50–61% of the time.
- **It was confident when wrong:** about 92/100 confidence when right, and about 84 when wrong.

These connect to Hicks, Humphries & Slater on LLM output as "bullshit," and to Liu et al. on how hard it is to verify what generative search engines say.

## Limitations

- **The same assessor is used throughout.** One Claude assessor labels quality and stance for both systems and also drives the explorer's selection. The web source metrics therefore partly measure the explorer by its own standard. The offline experiment exists to address this.
- **The judge is the same kind of model it judges.** The judge is the same model family that wrote the reports, and models tend to prefer their own writing (Panickssery et al. 2024). Order effects were measured and were small, but this bias can't be measured from inside the experiment.
- **No human checking.** The citation check is also done by Claude, though it reads the source text. A 20-item sheet for checking it by hand is included, but hasn't been filled in.
- **Small samples.** 14 web claims and 100 FEVER claims show direction, not statistical significance.
- **Wikipedia rarely disagrees with itself.** So the offline experiment tests finding evidence more than handling disagreement.
- **The web changes.** Search results shift over time, so the saved runs in `runs/` are the record of what was actually retrieved.
- **Some sources can't be read.** Paywalled pages and PDFs are judged from their search snippet and given less weight.
- **Coverage doesn't fix echo chambers.** As Nguyen argues, showing people more views can pop an epistemic bubble but may reinforce an echo chamber. A tool like this can't fix distrust of sources.

## Sources the design draws on

- Boykoff, M. T., & Boykoff, J. M. (2004). Balance as bias. *Global Environmental Change, 14*(2), 125–136.
- Carbonell, J., & Goldstein, J. (1998). The use of MMR, diversity-based reranking for reordering documents and producing summaries. *SIGIR '98*, 335–336.
- Hicks, M. T., Humphries, J., & Slater, J. (2024). ChatGPT is bullshit. *Ethics and Information Technology, 26*, 38.
- Huemer, M. (2005). Is critical thinking epistemically responsible? *Metaphilosophy, 36*(4), 522–531.
- Liu, N. F., Zhang, T., & Liang, P. (2023). Evaluating verifiability in generative search engines. *Findings of EMNLP 2023*, 7001–7025.
- Nguyen, C. T. (2020). Echo chambers and epistemic bubbles. *Episteme, 17*(2), 141–161.
- Origgi, G. (2018). Say goodbye to the information age: It's all about reputation now. *Aeon*.
- Panickssery, A., Bowman, S. R., & Feng, S. (2024). LLM evaluators recognize and favor their own generations. *NeurIPS 2024*.
- Robertson, S., & Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval, 3*(4), 333–389.
- Shah, C., & Bender, E. M. (2022). Situating search. *CHIIR '22*, 221–232.
- Thorne, J., Vlachos, A., Christodoulopoulos, C., & Mittal, A. (2018). FEVER: A large-scale dataset for fact extraction and VERification. *NAACL-HLT 2018*, 809–819.
- Zheng, L., et al. (2023). Judging LLM-as-a-judge with MT-Bench and Chatbot Arena. *NeurIPS 2023 Datasets and Benchmarks*.
