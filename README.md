# Epistemic Explorer

**PHIL 1300: Knowledge in a Digital World, Final Project. Junxiang Lin, Fall 2026.**

When you search a claim on Google, you get a ranked list of pages. When you ask a chatbot, you get one confident answer. Neither shows you the full picture: which sources are trustworthy, where experts disagree, and what is still unknown.

Epistemic Explorer is an app that tries to do that. You type in a claim, like *"Social media causes depression in teenagers,"* and it gives you back:

- the best evidence **for** and **against** the claim
- **how trustworthy** each source is, and what kind of source it is
- **where sources disagree, and why**
- **what is still unknown**
- an overall verdict, such as *well supported*, *contested*, or *contradicted*

## What makes an exploration "holistic"

My literature review argues that a good exploration of a claim needs three things:

1. **Coverage:** it includes all the relevant perspectives, not just the most popular ones. Leaving voices out creates what Nguyen calls an *epistemic bubble*.
2. **Source reliability:** it shows how far each source can be trusted (Origgi; Shah & Bender).
3. **Proportion:** it doesn't treat every view as equal. When the strong evidence agrees, it says so, instead of giving a fringe view equal weight (Huemer; Boykoff & Boykoff).

The app is built around these three criteria, and the evaluation measures them.

## How it works

1. **Search widely.** The app runs several searches on purpose: for supporting evidence, for criticism, for scientific reviews, and for fact-checks. This gathers about 50 sources.
2. **Grade each source.** Each source is rated on how well its evidence holds up, from 1 (an anecdote or ad) to 5 (a systematic review or official scientific body). It's also labeled as supporting, opposing, or mixed.
3. **Pick a balanced set of 8.** The app favors strong sources and makes sure more than one side is represented. To avoid false balance, a weak source can't get in just because its side is missing.
4. **Write the report.** An AI model (Claude) writes the report using only those 8 sources. It's also told how the strongest sources split. If they clearly agree, the verdict has to reflect that.

## How I tested it

I compared Epistemic Explorer against two baselines:

- **Regular search:** the top 8 results for the claim, written up the same way.
- **AI alone:** the AI model answering from memory, with no sources.

**Test 1: 14 real claims.** These include contested questions, like the minimum wage; settled claims that people still dispute, like vaccines causing autism; and claims where nobody knows yet. A separate AI reviewer scored the three reports for each claim without knowing which system wrote which.

**Test 2: 100 fact-checking claims.** These come from FEVER, a dataset where human fact-checkers already marked the true answer and the evidence. This test checks the results against human judgments instead of AI ones.

## Results

### Test 1: 14 real claims

| | Epistemic Explorer | Regular search | AI alone |
|---|---|---|---|
| **Coverage:** sides of the debate included (out of 3) | **2.4** | 1.7 | n/a |
| **Reliability:** average source quality (1–5) | **3.6** | 2.4 | n/a |
| **Reliability:** share of weak sources | **2%** | 50% | n/a |
| **Reliability:** can the reader check where claims come from? (1–5) | **4.4** | 4.1 | 1.6 |
| **Proportion:** right verdict on the 3 claims where the strong evidence agrees | 3 of 3 | 3 of 3 | 3 of 3 |
| **Proportion:** confidence matches the evidence (1–5) | **4.3** | 3.9 | 3.5 |
| Overall usefulness (1–5) | **4.6** | 3.3 | 2.8 |
| Picked as the best report | **25 of 28** | 3 of 28 | 0 of 28 |

**What this means:**

- **Regular search leaves perspectives out and relies on weak sources.** Half of its top results were low-quality: ads, opinion pieces, and articles with no evidence. It usually missed at least one side of the debate. That's the epistemic bubble problem.
- **Epistemic Explorer covered more sides without creating false balance.** It found more perspectives and much stronger sources. Its sources also leaned the same way the strongest evidence leaned.
- **AI alone sounds reasonable but can't be checked.** It described debates fairly well, but it cites nothing, so the reader can't verify anything it says (1.6 out of 5 for checkability).

### Problems I found and fixed

Testing the app showed two ways it fell short of the "proportion" criterion. I fixed both, using ideas from the literature review.

1. **False balance.** At first, the app rewarded any source that covered a missing side. On the AI-detector claim, that let a company's marketing page into the set, just because no strong source supported the claim. I changed the rule so a source must be at least moderately strong to get that boost (Boykoff & Boykoff, "balance as bias").
2. **Hedging on settled questions.** By looking so hard for disagreement, the app made settled questions look more open than they are. It called "nuclear power is one of the safest energy sources" only *partly supported*, even though all 10 strong sources agreed. Now the report is told how the strong sources split, and must follow a clear consensus (Huemer: when experts agree, defer to them). After this fix, the app gave the right verdict on all 3 settled claims, up from 1 of 3, and was picked best more often (25 of 28, up from 23).

One side effect: on three contested claims (social media and depression, echo chambers, smartphone bans), just seeing the tally of strong sources moved the verdict one step. In each case, the new verdict is still a reasonable reading of mixed evidence.

### Test 2: 100 fact-checking claims

| | Epistemic Explorer's method | Regular ranking |
|---|---|---|
| Found the evidence human fact-checkers marked | **82%** | 78% |
| Right verdict | **77%** | 74% |
| Right verdict on claims that are **false** | **80%** | 68% |

The biggest improvement is on false claims. Regular ranking picks the sentences that best match the claim's wording, and those tend to repeat the claim rather than refute it. Looking for the missing side brings in the evidence against it. With only 100 claims, the overall difference isn't statistically significant, but every improvement points the same way.

### What the AI got wrong

Test 2 also showed the weaknesses that Hicks, Humphries & Slater describe in "ChatGPT Is Bullshit":

- **It always gave an answer.** On 20 claims that human fact-checkers judged impossible to settle, the AI answering from memory never once said "not enough information."
- **It went beyond the evidence it was given.** Told to use only the evidence provided, it still filled gaps from memory in roughly 40–50% of the cases where the evidence was missing.
- **Its confidence didn't mean much.** It was about 92% confident when right and 84% confident when wrong, so confidence doesn't tell you which answers to trust.

This is why a fluent answer isn't the same as a supported one, and why the app shows its sources instead of just an answer.

## Limitations

- **AI grading AI.** The same AI model grades the sources, writes the reports, and reviews them. AI models tend to prefer their own writing, so Test 1 may flatter the app. Test 2 was added because it's checked against human answers instead.
- **Small samples.** 14 real claims and 100 fact-checking claims show a direction, not proof.
- **No real users.** I didn't test how actual people use it. A user study would have needed IRB approval.
- **It can't fix distrust.** Nguyen argues that showing people more views can pop an epistemic bubble, but can make an echo chamber stronger. If someone distrusts every outside source, a better search tool won't change their mind.

## More detail

- [Full results tables](eval/results/summary.md)
- [How each measurement works and which paper it comes from](eval/METHODOLOGY.md)
- [How to install and run the app](RUNNING.md)

## Works cited

Boykoff, Maxwell T., and Jules M. Boykoff. "Balance as Bias: Global Warming and the US Prestige Press." *Global Environmental Change*, vol. 14, no. 2, 2004, pp. 125–36.

Hicks, Michael Townsen, et al. "ChatGPT Is Bullshit." *Ethics and Information Technology*, vol. 26, no. 2, 2024, article 38.

Huemer, Michael. "Is Critical Thinking Epistemically Responsible?" *Metaphilosophy*, vol. 36, no. 4, 2005, pp. 522–31.

Nguyen, C. Thi. "Echo Chambers and Epistemic Bubbles." *Episteme*, vol. 17, no. 2, 2020, pp. 141–61.

Origgi, Gloria. "Say Goodbye to the Information Age: It's All about Reputation Now." *Aeon*, 14 Mar. 2018.

Shah, Chirag, and Emily M. Bender. "Situating Search." *Proceedings of the 2022 Conference on Human Information Interaction and Retrieval*, ACM, 2022, pp. 221–32.

Thorne, James, et al. "FEVER: A Large-Scale Dataset for Fact Extraction and VERification." *Proceedings of NAACL-HLT 2018*, pp. 809–19.
