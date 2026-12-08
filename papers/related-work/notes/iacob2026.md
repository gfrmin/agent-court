# iacob2026

*Trimmed for publication (`plan.md` D77): each quotation of more than eight words is cut to its first eight words and its page. The full note, and the text it was checked against, are kept by the author session and are not published.*

## Bibliographic, as printed on the copy read
Title: The Red Queen Gödel Machine: Co-Evolving Agents and Their Evaluators
Authors (in the order printed): Alex Iacob, Andrej Jovanović, William F. Shen (equal contribution, marked *); Daniel Burkhardt, Meghdad Kurmanji, Nurbek Tastan, Lorenzo Sani, Niccolò Alberto Elia Venanzi, Jiayi Nie, Ambroise Odonnat, Zeyu Cao, Bill Marino, Xinchi Qiu, Rika Antonova, Nicholas D. Lane. Affiliations as printed: University of Cambridge, NVIDIA, Flower Labs, MBZUAI, Inria (the superscript-to-author mapping is garbled in the text layer).
Venue / identifier / version / date, as printed: arXiv:2606.26294v3 [cs.LG] 8 Oct 2026. No venue printed.
Pages in the copy: 40
Differs from the citation in SOURCE or in my instructions: no difference found (SOURCE says arXiv:2606.26294; the instructions cite "Iacob et al., The Red Queen Gödel Machine"; the printed title carries the subtitle "Co-Evolving Agents and Their Evaluators"; the copy is v3, which neither citation states).

## Coverage
Lines of paper.txt read, in order: 1–500, 501–1100, 1101–1700, 1701–2300, 2301–2850, 2851–3393 (the last line is 3393). Every line was read in a chunk with the Read tool.
Skimmed and not read closely: the reference list (lines 967–1250, pp. 10–16), the table of contents (lines 1255–1402), and the text-layer debris of figures (axis ticks and legends, e.g. lines 30–158, 422–500, 676–731), which carries no sentences. The appendix prose, tables, algorithm and theory (App. B–H) were read.

## Summary
The Red Queen Gödel Machine (RQGM) extends Huxley-Gödel-Machine-style archive search over self-modifying agent codebases so that the learned evaluators (code reviewer, paper reviewer, proof grader) are themselves evolved in the same archive. Search runs in epochs; within an epoch one evaluator is frozen. At exponentially spaced checkpoints a challenger evaluator replaces the incumbent if it scores higher on a fixed ground-truth anchor, and utility records that depended on the old evaluator are erased. Experiments: DeepSWE and Polyglot coding, paper writing/reviewing, IMO proof writing/grading, and quadruped reward design, against an HGM-H baseline with frozen evaluators. Reported: higher held-out pass rates, higher panel acceptance, a 3x cheaper grader, and a reviewer debiased against AI-written papers. Theory shows each epoch is a fixed-criterion problem.

## Main results
(All numbers as printed. Baseline is HGM-H, a frozen-evaluator search.)

- Design element: controlled utility evolution. One evaluator is frozen per epoch; a challenger replaces it only on a better score on a ground-truth anchor; ties keep the incumbent; dependent utility records are erased.
QUOTE (p. 2): "The core mechanism is controlled utility evolution, which …"
QUOTE (p. 4): "The highest anchor best-belief wins, with ties retaining …"
QUOTE (p. 2): "Each epoch is thus a fixed-criterion search problem, …"

- Theory (App. F): under stated stationarity assumptions each epoch is a fixed binary-outcome search problem (Props. 2, 3, 5); checkpoint reprocessing is linear in the budget under exponentially spaced checkpoints (Prop. 6); exact anchor comparison raises the anchor score at every replacement (Prop. 7); with estimation error eta the replacement loses at most 2*eta (Prop. 8). The only probability statement about selection is a union bound over best-belief quantiles (Prop. 4). The text states the limit of the theory as per epoch.
QUOTE (p. 37): "The task-agent objective changes at every transition, so …"
QUOTE (p. 35): "Item C2 is the one RQGM must work …"

- DeepSWE (113 tasks; 28 held out; GPT-6 Astra, low-effort coder, high-effort meta-agent): RQGM coder 82.1% held-out pass rate at low reasoning effort against 75.0% for HGM-H; at medium and high effort 85.7% against 78.6% and 82.1%. The GPT-6 Astra reference is 68.8 / 76.8 / 83.0 on the same held-out tasks (Table 7: 28 tasks; four attempts each). Search tokens to winner 587M (RQGM) and 429M (HGM-H).
QUOTE (p. 6): "At low reasoning effort, the RQGM coder scores …"
QUOTE (p. 22): "587M (RQGM), 429M (HGM-H)"

- Polyglot (166 held-out tasks): RQGM specialist and generalist 71.7% against HGM-H 69.9%, at 1.35x–1.72x fewer search tokens (Table 8, Fig. 3).
QUOTE (p. 6): "The RQGM exceeds the HGM-H held-out pass rate …"

- Reward design (Table 1; five searches per arm, six held-out trials each): curriculum arm held-out score 0.365 +-0.053 against 0.306 +-0.128 (medians 0.361 and 0.302); 5/5 runs produced a jumping policy against 3/5 for the static evaluator.
QUOTE (p. 6): "The held-out mean rises by 19%, and all …"

- Paper writing (Table 2; four-reviewer panel, 100 papers each, mean acceptance): HGM-H writer 21.8 +-4.0; RQGM generalist 38.8 +-4.8 (1.78x); RQGM specialist 40.5 +-4.8 (1.86x). The writer has no anchor; winners are epoch-local and scored post hoc by fixed external judges.
QUOTE (p. 7): "At matched search tokens, the RQGM writer achieves …"
QUOTE (p. 5): "The paper writer and prover have no anchor …"

- Proof writing (Table 3; three-grader panel, 20 problems, N=60 outcomes): mean score 4.33 +-0.41 for the RQGM specialist against 4.07 (static IMO25 prover) and 3.73 (HGM-H); without the RQGM grader in the panel 4.03 against 4.08 for IMO25 and 3.60 for HGM-H. Pass@7 is lower (48.3%) than IMO25 (55.0%).
QUOTE (p. 7): "without our own grader in the panel, it …"

- Proof grading (Fig. 6): co-evolved grader best on IMO-GradingBench at 3x lower search cost than HGM-H. Ablation (Table 13): full mechanism 67.3% exact agreement with human grades against 65.7% coupled HGM, 58.8% without the pool, 56.0% without transitions (95% problem-cluster bootstrap intervals in the table overlap heavily).
QUOTE (p. 8): "the co-evolved grader is the strongest judge, outperforming …"

- Self-preference bias (Fig. 7, Table 8): fixed HGM-H reviewer accepts AI-generated papers at 1.42x–1.91x the rate of human ones; an adversarial pool built from papers a displaced reviewer accepted yields a reviewer accepting 32% of held-out APReS papers (dataset rate 50%) and 29–31% of writer papers, at the price of raw accuracy (80% against 88% for the HGM-H specialist).
QUOTE (p. 8): "As shown in Fig. 7, the search then …"

- Erasure ablations: without erasure, replacements stop and the search revisits the same nodes (paper domain, Nemotron 3 Super); the no-erasure control keeps rank correlation at 0.90 or more, i.e. old evidence dominates.
QUOTE (p. 27): "Without erasure the utility becomes outdated. Rows scored …"

- Anchor promotion did not guarantee a useful search signal (DeepSWE, Table 15): every reviewer seated before the last accepted nearly all patches, failing or not; only the final one separated them (accepts 19% of failing patches against 85% for predecessors on 337 shared patches).
QUOTE (p. 31): "Every reviewer seated before the last accepts nearly …"

- Cost: a hybrid in which Nemotron 3 Ultra makes the search-time task-agent calls cuts price-equivalent search cost about 13x for nearly the same held-out accuracy (App. D.4, Fig. 12).
QUOTE (p. 28): "This cuts price-equivalent search cost by about 13× …"

## Axes

### A1 Record
PARTLY. The archive keeps every node with its parent, cumulative diff and meta-agent transcript, so lineage is a stored history; but it is a search tree, not an append-only signed or chained log, and the utility records on which selection rests are deliberately erased on evaluator replacement. The evaluators in force live in node code, not in entries of a log.
QUOTE (p. 31): "Each archive node stores its parent, its cumulative …"
QUOTE (p. 36): "Raw artifacts and audit logs are not records. …"
(My reading: the word "ledger" occurs once, as a figure label "valid ledger" in Fig. 9 at p. 21, with no text defining a ledger.)

### A2 Who writes the rules, and when
PARTLY. The authors fix the scoring and orchestration harness, the anchors, the splits and the replacement rule before any run; the agents, including the meta-agent, may edit everything else, including the evaluators that define the utility, but only through the anchor-gated replacement rule. The builders of the system are not bound by anything the text calls a rule; the governed (evaluators and agents) are evolved by the search and cannot edit the harness.
QUOTE (p. 3): "Only the scoring and orchestration harness are fixed."
QUOTE (p. 25): "The meta-agent may edit every workspace file, including …"
QUOTE (p. 4): "At each checkpoint, every evaluator slot compares its …"

### A3 The acceptance or promotion test
PARTLY. Acceptance of an evaluator is a comparison of Beta-posterior lower quantiles (epsilon = 0.05) on an anchor; agent selection is the best-belief maximiser at the end. This is a Bayesian working posterior, not a sequential test with an error guarantee; the only error statement is a union bound conditional on an assumption about each selected agent. No anytime-valid test, e-value, martingale or confidence sequence. Evidence is not carried across replacements: dependent records are erased, anchor evidence persists.
QUOTE (p. 2): "At an epoch boundary, a challenger replaces the …"
QUOTE (p. 35): "Evaluators are frozen within an epoch."
QUOTE (p. 37): "all 𝐿 bounds hold simultaneously with probability at …"

### A4 What is tested
PARTLY. Agents (coder, writer, prover) and, unlike most prior work, the evaluators themselves, which are scored on a ground-truth anchor and, for the DeepSWE reviewer, checked after the fact against the tests of the patches they judged. Not tested: liveness of the process, the human operator's interventions, or the harness.
QUOTE (p. 3): "The RQGM departs from this line of work …"
QUOTE (p. 31): "Promotion only checks a reviewer on the anchor, …"

### A5 The evaluator
YES. The evaluator may change; the authorising procedure is the anchor-gated rule at checkpoints; past results that depended on the displaced evaluator are erased, not kept, re-estimated or required to be reproduced. This is the opposite policy from replay-based continuity: the new evaluator is not required to agree with the old one's verdicts, only to beat it on the anchor.
QUOTE (p. 2): "the RQGM then applies selective erasure, discarding only …"
QUOTE (p. 35): "RQGM freezes learned evaluators within an epoch (App. …"
QUOTE (p. 8): "Across all three tasks 𝜌 settles well below …"

### A6 The human
NOT ADDRESSED as an operator or overseer. Humans enter only as the source of anchor labels (APReS decisions, IMO-GradingBench grades, CRAVE review labels) and as the benchmark the reviewers are compared with; the text does not log, count or price any human act in the loop, and says no generated paper was shown to human reviewers. The limitations section says the generated work was scored by automated panels rather than humans.
SEARCH: operator | owner | oversight | veto | approv | ratif | repair → 0, 0, 0, 0, 0, 1, 2; the one "ratif" hit is inside "stratified" (p. 23), "repair" hits are "parse-repair retry" and "repair treated as a hypothesis", agent edits. "human" has 28 hits, all about human-written papers, human labels, human grades or human-engineered baselines. "oversee" has one hit (the meta-agent oversees the workspace, p. 3).

### A7 Pre-registration
PARTLY. Splits, anchors, checkpoint schedule, epsilon and budgets are fixed constants stated before the results, and the held-out split is never seen during search; selection of specialists is made without held-out scores. Nothing is sealed, hashed or signed, and no pre-registration of success criteria is claimed.
QUOTE (p. 5): "The held-out test split is never seen during …"
QUOTE (p. 22): "These constants are held fixed across every run …"
QUOTE (p. 27): "Prover specialists and grader specialists are selected without …"

### A8 Scored claims
NOT ADDRESSED. No party makes a probabilistic forecast that is scored by a proper rule or staked. The Beta posteriors are the search's own estimates of binary success rates, not claims made by parties. "Scoring rule" in the text means the binary pass/fail rule.
SEARCH: forecast | brier | log loss | logarithmic | probabilistic | stake | wager | prediction market → 0, 0, 0, 0, 0, 0, 0, 0; "scoring rule" → 2 hits (Assumption 2, Def. F.2 context: the binary scoring rule for an outcome, not a proper scoring rule); "calibrat" hits concern reviewer calibration to acceptance rates, not forecast calibration.

### A9 Independent or diverse checking
PARTLY. Outputs are scored by panels (four reviewers; three graders), the baselines include human-engineered and published systems, and the paper separates the grader that co-evolved with the prover from the two independent graders. It does not measure the independence of errors, and the models are one family: all panel-scoring calls use GPT-5.5 (low) (so panel members differ in prompt and evolution history, not in model, by my reading of this statement). It does measure self-preference of LLM reviewers for AI text.
QUOTE (p. 21): "The headline Polyglot, paper, and proof runs, their …"
QUOTE (p. 26): "Excluding the RQGM grader, which co-evolved with the …"
QUOTE (p. 39): "The reviewer panel measures cross-reviewer acceptance, and the …"

### A10 What was evaluated
Five domains with GPT-5.5 (low), GPT-6 Astra and Nemotron 3 Ultra/Super: eight headline runs (an RQGM and an HGM-H run in each of coding, paper, proof), Table 4 lists a 12,288-evaluation budget for the headline runs (the DeepSWE configuration is in Table 6; runs are compared at matched search tokens); DeepSWE 113 tasks split by repository 28/57/28; Polyglot 10/49/166; APReS, IMO-GradingBench and CRAVE 100 items per split; reward design five searches per arm. Single runs per arm in the headline domains; uncertainty is Jeffreys intervals or standard errors over outputs, not over independent runs. Negative or mixed results are reported: Pass@7 below the static prover, the adversarial reviewer's lower raw accuracy, nearly all early DeepSWE reviewers uninformative, and wide, overlapping ablation intervals (Tables 12–13).
QUOTE (p. 21): "There are eight headline runs: an RQGM and …"
QUOTE (p. 39): "A weak, noisy, or biased anchor lets evaluators …"

## Closest to jack, and where it differs
(My reading.) Nearest on two points. First, the evaluator that decides acceptance is itself a changing object that is promoted by a pre-set rule on a held-out anchor, with checkpoints at power-of-two budgets: this is close to jack's "evaluator that changes only by replay", but the policy is the opposite one. Here a replaced evaluator's dependent records are erased and the new evaluator need only beat the old on the anchor; jack requires the new one to reproduce past verdicts except owner-marked lines. Second, the text states that selection evidence is epoch-local, which echoes jack's concern that wealth must not mix evidence across evaluators, but jack never resets wealth across failed windows. RQGM has no record, no human operator, no forecasts, no sequential-test guarantee. It does not anticipate jack's log, law-before-agent, claims-as-bets or amendment.

## Anything odd
Text-layer debris: a garbled watermark-like string near the abstract ("Cambridge Machine Learning Systems Lab", rendered as scattered letters at lines 32–47) and a keywords line broken across it. The paper reports using AI models to polish writing and check proofs (AI Use Statement, p. 10), nothing addressed to a reader. No text addressed to an AI reader or reviewer was found (grep for "ignore" gives one hit, in the abstract, about evaluation criteria). The copy names Claude Fable 5, Claude Opus 5 and GPT-5.6 Sol only as reference models whose official trial records were used to order DeepSWE tasks by difficulty (p. 23). The text does not break off; 40 pages present.
