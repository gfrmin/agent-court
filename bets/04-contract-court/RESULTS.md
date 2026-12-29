# Results, 27 December 2026

The question: can a panel of AI judges forecast how a court will rule on a contract clause, well enough to score a draft before it is signed? This is the first technical gate of a larger plan — an AI panel that reads a contract and reports where it is likely to fail — measured on real rulings the models could not have seen.

## The test

- **Items.** 20 real US court rulings on restrictive covenants (non-compete, non-solicitation, confidentiality and relatives), each decided on or after 1 July 2026 — after the models' June 2026 training cut-off. Each item gives the clause and a neutral statement of the dispute, with party, judge and docket names removed, and one yes/no question: did the court enforce the clause against the restricted party, in whole or substantial part? A separate holder session built them and kept the answers sealed; the panel never saw them. 19 earlier rulings, with answers visible, were used to design the prompts.
- **The panel.** Three AI judges, each reading the item alone: a plain reading, one told to weigh the jurisdiction's law and the procedural posture, one told to argue for the restricted party. Their probabilities are pooled. Today every judge is a Claude model — the plan wants several model families, which this environment cannot yet call, and that is a real limit (below).
- **Scored once**, by Brier score (mean squared error of the probability; lower is better), against the sealed answers.

## What it scored

| Forecaster | Brier (lower better) | 95% interval | Right at 50% |
|---|---|---|---|
| **The panel** | **0.163** | 0.131 to 0.197 | 16 of 20 |
| One judge, plain prompt | 0.180 | 0.149 to 0.213 | 16 of 20 |
| The facts without the clause (leak control) | 0.195 | 0.169 to 0.220 | 15 of 20 |
| Base rate by clause kind and posture (naive 3) | 0.187 | 0.144 to 0.236 | 16 of 20 |
| Base rate overall (naive 2) | 0.259 | | 7 of 20 |
| Always 50% (naive 1) | 0.250 | | — |

## Reading it, honestly

- **The panel was the best forecaster, and beat every simple baseline** on the score. It beats "always 50%" and the overall base rate clearly.
- **But the margin is not yet beyond doubt.** Against the strongest baseline — the base rate by clause kind and posture, which was itself fitted on the visible data and so is flattered — the panel is ahead by 0.024, and the 95% interval of that difference (−0.08 to +0.03) still includes zero. At 20 cases the test cannot tell a real edge from luck at the 5% level. So: the gate's first half (below every baseline) is met; its second half (the lead is beyond doubt) is not, for want of items.
- **The clause carries signal.** Hiding the clause and showing only the facts made the forecast worse (0.195 against 0.163). So the panel is reading the clause, not just guessing from the shape of the dispute — though the facts alone still predict fairly well, because posture and jurisdiction genuinely matter.
- The panel barely beat a single judge (0.163 against 0.180): on 20 items the panel of three is not yet clearly worth its cost.

## Limits

One country (US), three months, one family of models (the plan's whole method rests on several families disagreeing, which could not be tested here), 20 items so the intervals are wide, and facts written by a model that had read the ruling — the leak control is there to catch that and came out reassuring, but a second independent human labeller is still needed. This is a pilot that shows the signal is real and the pipeline works end to end, not a passed gate.

## What would settle it

More rulings (the holder triaged about 45 more post-cutoff candidates and 100+ earlier ones; the binding cost is the reading time to label each), other model families as judges, a second human labeller on a blind sample, and the outcomes a real firm holds on its own past contracts. The method and the scorer are here; the test can be re-run the moment more items are labelled.
