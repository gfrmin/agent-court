# Job 4: does a panel of model judges forecast real rulings on contract clauses? The fixed test.

The idea: a panel of AI judges gives, for each dispute, the probability of a ruling, scored against real outcomes with a proper scoring rule, the outcomes being published judgments from after the models' training cut-off. The first technical gate: the panel beats a naive baseline on Brier score. This file fixes how that gate is run on public data.

## Items
One item = one clause that a court ruled on, in a judgment decided on or after 1 July 2026 (the judges' training data ends in June 2026). Source: CourtListener's public bulk data (US courts), snapshot of 30 September 2026. Clause kinds: non-compete, non-solicitation, confidentiality / non-disclosure, and close relatives (non-acceptance, forfeiture-for-competition, no-hire).

An item holds only what a lawyer would know before the ruling:
- `clause`: the clause as the judgment quotes it (verbatim where quoted; marked as paraphrase if the court only paraphrases);
- `facts`: a neutral statement of the parties (roles, not names), the governing law and forum, what happened, what each side argues, and the procedural posture, written without any word of how the court ruled or reasoned;
- `question`: one yes/no question about the court's ruling on that clause, fixed in form: "Did the court enforce the clause against the restricted party on this motion or appeal (in whole or in substantial part)?" or, where enforceability is not the issue, the nearest clean equivalent stated in the item (for example "Did the court hold that the conduct breached the clause?"). "Substantial part" and partial outcomes are decided by the labelling rules in LABELS.md, written before labelling.
- sealed: `answer` (1 or 0), the decision date, the source id, and the passage of the judgment that settles the answer.
Excluded: stipulated protective orders; rulings that do not decide the question (leave to amend, remand without decision on the clause); cases where the judgment is on the same dispute as a pre-July-2026 published ruling on the same clause (the answer could be remembered).
Names of parties, judges, counsel and the case number are removed from everything a judge sees.

A build set of the same shape from judgments decided before 2026 is made the same way, with answers visible, for designing prompts and fitting base rates.

## Forecasters
- **The panel**: several AI judges, each reading the item alone and returning a probability; combined by a rule fixed on the build set. (Today every judge is a Claude model, since no other maker's model can be called from here: the plan wants several families. Said plainly wherever the result is shown.)
- **Naive 1**: always 50%. **Naive 2**: the share of "yes" in the build set, overall. **Naive 3**: the build-set share by clause kind and posture.
- **Control for leaks in how the facts are written**: one judge who sees the facts and question but not the clause.
- **Single judge, plain prompt**: one model, one line of instruction, for comparison with the panel.

## Scores (computed once on the post-cutoff items)
Brier score (mean squared error of the probability), with a bootstrap interval over items; the panel's Brier minus each naive baseline's, with an interval; calibration in five bins; accuracy at 50%. The gate is passed if the panel's Brier score is below every naive baseline's and the interval of the difference against the best naive baseline excludes zero. Also reported: agreement between two independent labellers on a blind double-labelled sample of the items, and how many candidate judgments were excluded and why.

## Honesty
US courts only; three months; rulings that reach a written opinion are not typical disputes; one family of models; facts are written by a model that has read the ruling, which the no-clause control is there to detect.
