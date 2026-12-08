# ramdas2023

*Trimmed for publication (`plan.md` D77): each quotation of more than eight words is cut to its first eight words and its page. The full note, and the text it was checked against, are kept by the author session and are not published.*

## Bibliographic, as printed on the copy read
Title: Game-Theoretic Statistics and Safe Anytime-Valid Inference
Authors (in the order printed): Aaditya Ramdas, Peter Grünwald, Vladimir Vovk and Glenn Shafer
Venue / identifier / version / date, as printed: "Submitted to Statistical Science"; arXiv:2210.01948v2 [math.ST] 17 Jun 2023
Pages in the copy: 25
Differs from the citation in SOURCE or in my instructions: The copy is the arXiv v2 preprint stamped "Submitted to Statistical Science", not the published Statistical Science 38(4):576–601 version; no volume, issue or page numbers are printed. Title and authors match. Because the copy is a submission, wording and section numbering (for instance "Section B" cited for the appendix on price) may differ from the published paper.

## Coverage
Lines of paper.txt read, in order: 1–500, 501–1050, 1051–1530, 1531–2030, 2031–2490 (the whole file, 2490 lines)
Skimmed and not read closely: the reference list (lines 2043–2308); the technical examples in Sections 4 and 5 (lines 958–1530, parametric and nonparametric constructions, change detection, central limit theory) were read but are not recorded closely below, since they concern estimation problems unrelated to jack. The text layer interleaves the two columns on several pages (pp. 3, 4, 12, 13, 14, 15, 25), so some sentences there are broken across lines and a few formulae are garbled.

## Summary
A survey of safe anytime-valid inference (SAVI): measures of evidence that stay valid at all stopping times. It defines e-variables and e-values, test (super)martingales as the wealth of a bettor against the null, e-processes for composite nulls, Ville's inequality, sequential tests, anytime-valid p-values and confidence sequences, and states how e-values are combined (averaging, multiplication). It then reviews construction methods (plug-in, mixture, universal inference, reverse information projection), parametric and nonparametric examples, multiple testing (e-BH, e-BY, global-null meta-analysis), a short section on e-hacking and preregistration, and a note that forecaster comparison has been treated this way (citing Henzi and Ziegel). Appendix B asks whether safety costs power. It is a review: it reports no experiments of its own.

## Main results
- E-variable and e-value: a nonnegative random variable E with E_P[E] <= 1 for all P in the null set P; its realised value is an e-value; "unit bet" when E_P[E] = 1.
  QUOTE (p. 4): "such that EP [E] ≤ 1 for all …"
- Test (super)martingale: a process M that is a (super)martingale for P, nonnegative with M_0 = 1; the wealth of a gambler betting against P; by optional stopping, E_P[M_tau] <= 1 for any stopping time tau, even potentially infinite, so M_tau is an e-value.
  QUOTE (p. 5): "A (super)martingale is called a test (super)martingale if …"
  QUOTE (p. 5): "Game-theoretically, a test martingale for P is the …"
  QUOTE (p. 5): "Similarly, the optional stopping theorem implies that for …"
  QUOTE (p. 5): "and thus each Mτ is also an e-value …"
- Composite null, and the null as an intersection: a process is a test (super)martingale for a set P if it is one for every P in P; there may be no nontrivial one if P is too large. The paper does not use the terms "intersection null" or "union null" for these; the closest statement is that an e-process is the minimum wealth over simultaneous games, one against each P in P.
  QUOTE (p. 5): "is a test (super)martingale for every P ∈ …"
  QUOTE (p. 5): "But there may be no nontrivial test martingales …"
- E-process: a nonnegative process E for which there is a test martingale family (M^P) with E_t <= M_t^P for every P and t; equivalently E[E_tau] <= 1 for every stopping time tau and every P in P (shown equivalent by Ramdas et al. 2020); admissible e-processes are, for locally dominated P, the infimum of a test martingale family.
  QUOTE (p. 5): "A nonnegative process E is called an e-process …"
  QUOTE (p. 5): "In words, E must be an e-value at …"
  QUOTE (p. 5): "an e-process for P reports the minimum wealth …"
- Ville's theorem: an event A has P-measure zero iff there is a betting strategy against P that becomes infinitely wealthy on A (stated for discrete-time processes); P(A) < eps iff a test martingale exceeds 1/eps on all of A.
  QUOTE (p. 6): "Ville gave a proof, valid for any discrete-time …"
- Ville's inequality as stated: for a test martingale M for P and any alpha >= 1, P(sup_t M_t >= alpha) <= 1/alpha ("gamblers' ruin"); extended to e-processes: for every alpha in (0,1), sup over P of P(exists t: E_t >= 1/alpha) <= alpha, equivalently P(E_tau >= 1/alpha) <= alpha for every stopping time tau.
  QUOTE (p. 6): "Ville also showed that if M is a …"
  QUOTE (p. 6): "Ville called this the theorem of gamblers’ ruin; …"
  QUOTE (p. 6): "Ville’s inequality extends to statements about composite P: …"
  QUOTE (p. 6): "P(Eτ ≥ 1/α) ≤ α for every τ …"
- Sequential test from an e-process, and anytime-valid p-value: reject the first time the process reaches or exceeds 1/alpha; a level-alpha sequential test has P(exists t: psi_t = 1) <= alpha; 1/(max_{s<=t} M_s) is an anytime-valid p-value.
  QUOTE (p. 6): "It is easy to obtain a sequential test …"
  QUOTE (p. 7): "It is easy to check that if M …"
- Averaging e-values (any dependence): the mean of e-values for P is an e-value, even if dependent; weights and the e-values to mix must be chosen without looking at the data. Vovk and Wang show averaging is admissible without information on dependence.
  QUOTE (p. 7): "We can average e-values. By the linearity of …"
  QUOTE (p. 7): "is as well, even if E1 and E2 …"
  QUOTE (p. 7): "Of course, the e-values to mix and the …"
- Multiplying e-values: independent e-values multiply to an e-value; if each B_k is an e-value conditional on the earlier ones, the product is an e-value and a supermartingale (this is the form used for optional continuation).
  QUOTE (p. 7): "Independent e-values can be combined by multiplication. If …"
  QUOTE (p. 7): "As we saw in Section 2.2, a product …"
- Optional stopping and optional continuation: e-processes permit stopping or continuing for any reason; the meta-analysis method (ALL-IN) is "safe under optional continuation" because unit bets for new studies may be chosen after seeing earlier outcomes, and the cumulative product is a test martingale at the meta level.
  QUOTE (p. 2): "we can repeatedly decide whether to collect more …"
  QUOTE (p. 17): "We can always keep initiating and adding new …"
  QUOTE (p. 17): "In the terminology of Grünwald, De Heide and …"
- Growth-rate optimality: for a simple null against a simple alternative the likelihood ratio maximises the expected log wealth (GRO); GROW and REGROW are the criteria for composite alternatives; a zero e-process cannot recover ("betting the farm" is avoided by log-optimal betting).
  QUOTE (p. 8): "The fact that the expected logarithmic return EQ …"
  QUOTE (p. 8): "We call this betting the farm, and we …"
- Multiple testing: e-BH controls the false discovery rate at alpha under arbitrary dependence between e-values; e-BY controls false coverage rate for any selection rule.
  QUOTE (p. 18): "Surprisingly, this procedure controls the FDR at α …"
- Safety against hacking: e-values legitimise peeking but not other abuses ("e-hacking"); a bet must be made before the outcome; preregistration and separation of roles can mitigate.
  QUOTE (p. 19): "When statisticians commit these abuses using e-values, they …"
  QUOTE (p. 19): "The fundamental principle of testing by betting is …"
  QUOTE (p. 19): "Optional continuation is allowed in the case of …"
- Forecaster comparison is noted as an application, citing Henzi and Ziegel (2022); "Jeffreys's law" says two reliable forecasters must agree in the long run.
  QUOTE (p. 19): "addressed in a game-theoretic setup by several recent …"
- Price of safety (Appendix B): anytime validity trades against power; confidence sequences are said to be 1.5 to 2 times as wide as classical intervals; with optional stopping expected stopping times can match a fixed-n Neyman-Pearson test.
  QUOTE (p. 2): "This anytime-validity is a form of safety. This …"

## Axes

### A1 Record
NOT ADDRESSED. The paper treats data streams in a probability model and bettors' wealth processes; no log of actions by agents or a system, and nothing append-only, signed or hash-chained.
SEARCH: append-only | appended | hash | signature | tamper → 0 hits (the 4 hits for "signed" are "designed"); record | ledger | audit trail | log of → 0 hits (the pattern "log of" matched only "analog of" twice); audit → 2 hits, "election auditing" and a reference title (an application, p. 17); log → many hits, all logarithm.

### A2 Who writes the rules, and when
NOT ADDRESSED. No agent or governance; the "rules" are betting constraints (a bet must satisfy E_P[S_t] <= 1 under the null) fixed by the null hypothesis.
SEARCH: charter | constitution | governance | rules that govern → 0 hits; agent → 2 hits ("free agent" for the bettor, and "Principal-Agent" in a reference title); who writes | written down → 0 hits.

### A3 The acceptance or promotion test
YES. The whole paper is about sequential tests built from test martingales and e-processes, valid at all stopping times; the error guarantee is a bound on the probability that the process ever reaches 1/alpha under the null (Ville's inequality), for a run and for any stopping time; evidence is a product of bets that can be continued with fresh studies. It is a method of testing, not a promotion rule.
QUOTE (p. 6): "Ville’s inequality extends to statements about composite P: …"
QUOTE (p. 6): "It is easy to obtain a sequential test …"
QUOTE (p. 17): "We can always keep initiating and adding new …"
QUOTE (p. 8): "We call this betting the farm, and we …"

### A4 What is tested
NO. What is tested is a statistical hypothesis about the data-generating distribution (or a functional of it); the paper does not test an agent's edits, a judging harness, process liveness or a human operator.
QUOTE (p. 2): "When we say we are testing P, we …"

### A5 The evaluator
NOT ADDRESSED. The test statistic (the bet) may be chosen adaptively from past data, but there is no benchmark or judge whose version changes.
SEARCH: benchmark | judge | evaluator → 0 hits; version → 14 hits, all "arXiv version", "Bayesian version" or "versions of tests", none an evaluator version; replay | reproduce | re-estimat → 0 hits.

### A6 The human
NOT ADDRESSED. The statistician is "embedded" in the sequential decision-making of scientists, but the paper counts, logs and prices no human acts.
SEARCH: human | owner | operator | oversight | veto | ratif → 0 hits; approv → 2 hits ("disapproval"); repair | intervention → 0 hits; statistician → many hits, a role in the stopping decision, not measured.

### A7 Pre-registration
PARTLY. The paper says a bet must precede the outcome and suggests editors encourage preregistration of a study's data collection and analysis, with a registered betting strategy implying an alternative; it does not describe sealing or hashing criteria.
QUOTE (p. 19): "editors can encourage preregistration of a study’s data …"
QUOTE (p. 19): "The fundamental principle of testing by betting is …"
QUOTE (p. 19): "In some situations, abuses can be prevented or …"

### A8 Scored claims
PARTLY. Probabilistic forecasts of an outcome are the Forecaster's moves in the betting game, and the bettor's multiplicative gain refutes them; log-optimal betting uses logarithmic return and the paper relates codelength to the log score. It does not itself score claims by a proper scoring rule; forecaster comparison is only cited as an application.
QUOTE (p. 2): "Forecaster gives probabilities for the outcome, and Skeptic …"
QUOTE (p. 19): "addressed in a game-theoretic setup by several recent …"

### A9 Independent or diverse checking
NOT ADDRESSED. No multiple checkers or models; independence in the text is about observations or e-values, and dependence between e-values is allowed.
SEARCH: checker | diverse | diversity | model famil → 0 hits; reviewer → 1 hit (a footnote thanking an anonymous reviewer); independent → 18 hits, all independence of observations, e-values or external randomisation; correlated errors → 0 hits.

### A10 What was evaluated
NOT ADDRESSED. A review paper with no experiments of its own; it summarises results from other papers (for example the 1.5 to 2 times width of confidence sequences) without data.
SEARCH: simulation | experiment | dataset → 14 hits, nearly all in "experiments show" statements about other authors' work (for instance Vovk et al.'s conformal-testing experiments, p. 15, and "experiments show that these to be significantly less …", p. 14); no results are reported by the authors; negative results → 0 hits.

## Closest to jack, and where it differs
(My reading.) The paper supplies the definitions jack's promotion test rests on: test martingale as the wealth of a bettor, e-process for a composite null, Ville's inequality P(E_tau >= 1/alpha) <= alpha for every stopping time, threshold 1/alpha, product of conditional e-values as the way evidence continues across studies (optional continuation), and the warning that a wealth that reaches zero never recovers ("betting the farm"), which bears on never resetting wealth. The text says a bet must precede the outcome and mentions preregistration and a separation of roles, in a few lines. It says nothing of logs, law, agents, evaluators changing, human acts or checkers, and it does not itself score claims.

## Anything odd
None. The copy is the arXiv v2 submission version; the text layer interleaves columns on some pages and garbles formulae. The paper's first lines (after the abstract) begin mid-quotation from an interview, which is a layout artefact of the epigraph.
