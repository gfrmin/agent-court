# henzi2022

*Trimmed for publication (`plan.md` D77): each quotation of more than eight words is cut to its first eight words and its page. The full note, and the text it was checked against, are kept by the author session and are not published.*

## Bibliographic, as printed on the copy read
Title: Valid sequential inference on probability forecast performance
Authors (in the order printed): Alexander Henzi and Johanna F. Ziegel (University of Bern, Switzerland)
Venue / identifier / version / date, as printed: arXiv:2103.08402v3 [stat.ME] 1 Jul 2022; the first page also prints "July 4, 2022". No journal name, volume or page numbers are printed.
Pages in the copy: 26
Differs from the citation in SOURCE or in my instructions: The copy is the arXiv preprint (v3, stamped 1 Jul 2022, dated July 4, 2022), not the Biometrika 109(3):647–663 typeset version; nothing in the text confirms the venue or the page range. The title and authors match the citation. The reference list cites "Vovk and Wang (2021) ... forthcoming" and "Henzi et al. (2021) ... forthcoming", so the copy predates their publication.

## Coverage
Lines of paper.txt read, in order: 1–500, 501–1100, 1101–1600, 1601–2519 (the whole file, 2519 lines)
Skimmed and not read closely: the reference list (lines 1311–1387); the numeric tables 2 and 4 (lines 925–1162, 1710–1948), which are columns of numbers whose headline values the text restates; figure axis residue (lines 603–694, 714–780, 1951–2519), read for captions only.

## Summary
A statistics paper on comparing two probability forecasts p_t, q_t of a binary event Y_{t+h} (lag h >= 1). For any scoring rule S it characterises all e-values for the null "p is at least as good as q …" (Theorem 3.1), gives the growth-rate-optimal choice against a stated alternative (Theorems 3.2, 3.3), and builds from them a sequential test: for lag 1 a product that is a non-negative supermartingale, for lag h > 1 an average of h interleaved products (Props 3.4, 3.5). The tests are valid in finite samples with no assumption on the data-generating process and under optional stopping. Simulations show a t-test rejecting up to 0.15 at nominal 0.05 under optional stopping; a precipitation case study (four airports, lags 1 to 5) compares e-values with Diebold-Mariano and forecast-dominance p-values.

## Main results
- E-value defined (informal): a random variable E >= 0 with E(E) <= 1 under the null; 1/E is a conservative p-value; averages of e-values and products of independent or sequential e-values are e-values.
  QUOTE (p. 2): "i.e. large realizations of an e-value can be …"
  QUOTE (p. 2): "The arithmetic average of e-values is again an …"
- E-value with a null and an alternative (formal): E has null H and alternative H' if E_P(E) <= 1 on H and E_Q(E) > 1 on H'.
  QUOTE (p. 5): "we say that an e-value E has null …"
- The null hypotheses tested (Section 2.2; filtered probability space, forecasts for Y_{t+h}, lag h >= 1; c_t an F_t-measurable 0/1 condition; the null H_{S;c} is conditional dominance, at every t with c_t = 1, under score S; H_c is dominance under all elementary scores). No model of the joint dynamics of forecasts and observations is assumed.
  QUOTE (p. 4): "(pt , qt ) are forecasts for Yt+h …"
  QUOTE (p. 4): "This notion of forecast dominance is called conditional …"
  QUOTE (p. 4): "The definition of forecast dominance used here does …"
  QUOTE (p. 4): "Hypothesis (4) states that at all times t, …"
  QUOTE (p. 4): "we emphasize that the null hypotheses HS or …"
- Intersection null (one-period setting): H_S is an interval of event probabilities; the stronger H (dominance under all scores) is the intersection of those intervals over all mixing measures. This is the only place the paper treats an intersection of nulls.
  QUOTE (p. 5): "The stronger null hypothesis H is the intersection …"
- Theorem 3.1 (all e-values for H_S): for a consistent scoring function S, p != q in (0,1), and a mixing measure with positive mass on [min(p,q), max(p,q)), a function E(y) is an e-value with null H_S and alternative the complement of H_S iff E(y) = 1 + lambda (S(p,y) - S(q,y)) / |S(p, 1{p>q}) - S(q, 1{p>q})| for some lambda in (0,1].
  QUOTE (p. 6): "is an e-value with null hypothesis HS and …"
- Theorem 3.2 (growth-rate-optimal, GROW, lambda against alternative pi_1 outside H_S): under the assumptions of Thm 3.1, the expected log of E_{p,q;lambda} is maximal at an explicit lambda; the resulting e-value is a likelihood ratio with the alternative probability in the numerator.
  QUOTE (p. 6): "it is called growth rate optimal or simply …"
  QUOTE (p. 6): "Theorem 3.2 shows that the GROW e-values for …"
- Theorem 3.3 (GROW e-value for the strong null H): for p, q in (0,1), the GROW e-value against alternative pi_1 outside H is the likelihood ratio (1-pi_1)/(1-p) at y=0 and pi_1/p at y=1.
  QUOTE (p. 6): "Theorem 3.3. Let p, q ∈ (0, 1). …"
- Sequential inference, lag h = 1: for any Q in H_{S;c} and any adapted lambda_t, the product of the one-step e-values is an e-value for H_{S;c} and is a non-negative supermartingale w.r.t. (F_t); setting lambda_t = 0 when c_t = 0 makes the e-value 1.
  QUOTE (p. 7): "is a non-negative supermartingale with respect to (Ft …"
- Lag h > 1 (what is assumed about overlapping horizons): conditioning step by step is not possible, so the paper averages, over the h residue classes k = 1..h, the products of the e-values spaced h apart; no assumption is made on dependence between forecasts issued for overlapping horizons, which is why the averaging (valid under any dependence) is used.
  QUOTE (p. 7): "For general lag h, sequential conditioning at time …"
- Proposition 3.4 (e-values for lag h): with (Y_t, c_t, p_t, q_t, lambda_t) adapted, lambda_t = 0 if c_t = 0, S strictly consistent, for all T >= h+1 the average e_T over k = 1..h of the products over I_k = {k + hs} is F_T-measurable and an e-value under H_{S;c}. The lambda_t may be any adapted sequence in [0,1].
  QUOTE (p. 8): "are FT -measurable and are e-values under HS;c …"
  QUOTE (p. 8): "characterizes possible e-values for testing forecast dominance, but …"
  QUOTE (p. 8): "Recall that at any t, the λt may …"
- Proposition 3.5 (optional stopping): for a stopping time tau in N and under the assumptions of Prop. 3.4, E_Q(e_{tau+h-1}) <= 1 for every Q in H_S (the stopped e-value is shifted by h-1 steps because forecasts for horizons already issued cannot be unissued).
  QUOTE (p. 8): "Let τ ∈ N be a stopping time. …"
  QUOTE (p. 8): "may not be set to zero at t0 …"
  QUOTE (p. 9): "stopped e-value depends on the unknown, future observations"
- Rejection rule and anytime-valid p-values: for h = 1 reject once e_t >= 1/alpha; for h > 1 a corrected threshold guarantees the level is exceeded whatever the h-1 pending observations are (proved in Appendix A.2); anytime-valid p-values are given by the running minimum of 1/e_s.
  QUOTE (p. 9): "which guarantees that when stopping at t0 , …"
  QUOTE (p. 9): "so-called anytime valid p-values, which are valid simultaneously …"
- Optional stopping and optional continuation are stated as the central property of e-values; the price is lower power.
  QUOTE (p. 2): "The central property for this article is that …"
  QUOTE (p. 3): "The advantages of e-values for forecast comparison relative …"
- Simulation 4.1 (independent forecasts p_t, q_t ~ Unif(0,1); Brier score; T = 600; alpha = 0.05, i.e. e >= 20): a one-sided t-test under optional stopping rejects 0.12 at the null boundary; the stopped e-value is more powerful than the unstopped one; the t-test is more powerful than the e-values.
  QUOTE (p. 10): "At the boundary of the null hypothesis, the …"
  QUOTE (p. 3): "we demonstrate that commonly used tests for forecast …"
  QUOTE (p. 10): "The t-test generally achieves a higher power than …"
- Simulation 4.2 (moving-average process, lags 1 to 3, e-value against the Diebold-Mariano test): power of the e-values falls faster with lag than that of Diebold-Mariano.
  QUOTE (p. 11): "For lags 2 and 3, this difference increases, …"
- Case study (Section 5; precipitation forecasts at Brussels, Frankfurt, London Heathrow, Zurich; lags 1 to 5; IDR, HCLR and HCLR- compared by Brier score; no optional stopping applied; tail-warning comparison conditional on c_t = 1{max(p_t,q_t) >= 0.5}): e-values and p-values largely agree; for Brussels lag 1 HCLR vs HCLR- the p-value is 0.07 and the e-value > 100; the evidence that HCLR beats HCLR- for extreme-precipitation warnings is weak.
  QUOTE (p. 12): "The dataset covers the period from January 06, …"
  QUOTE (p. 13): "HCLR does not outperform IDR for PoP forecasts …"
  QUOTE (p. 15): "Interestingly, in the comparison of HCLR and HCLR− …"
  QUOTE (p. 15): "Overall, the evidence in favour of the HCLR …"

## Axes

### A1 Record
NOT ADDRESSED. The paper keeps no log of agent or system actions; the "data" are forecasts and outcomes in a statistical model.
SEARCH: append | hash | signature | tamper → 0 hits (the 4 hits for "signed" are "Wilcoxon's signed rank test"); record | ledger | audit trail | log of → 0 hits; the word "log" appears only as logarithmic score or log of an e-value.

### A2 Who writes the rules, and when
NOT ADDRESSED. No party governs an agent; the "rule" is a statistical hypothesis and the user picks the score and alternative.
SEARCH: charter | constitution | governance | rules that govern | bylaw → 0 hits; agent → 0 hits; who writes | written down | rules are → 0 hits.

### A3 The acceptance or promotion test
PARTLY. The paper is a sequential, anytime-valid test (e-values, a non-negative supermartingale for lag 1) of whether one forecast is at least as good as another, with a type-I guarantee in finite samples that holds under optional stopping and continuation; it is a hypothesis test, not an acceptance or promotion rule for versions or stages. Evidence accumulates by product over time; no carry-over across separate attempts (reset or not) is discussed beyond optional continuation.
QUOTE (p. 1): "The e-values proposed in this article are valid …"
QUOTE (p. 2): "i.e. large realizations of an e-value can be …"
QUOTE (p. 9): "In the case h = 1, optional stopping …"
QUOTE (p. 2): "The central property for this article is that …"

### A4 What is tested
NO. What is tested is the relative predictive performance of two probability forecasts (a new method against a benchmark); not an agent's edits, the judging harness, process liveness or a human operator.
QUOTE (p. 4): "suitable for the comparison of a new method …"
QUOTE (p. 2): "The forecast user wants to draw conclusions on …"

### A5 The evaluator
PARTLY. The scoring function is chosen by the user and the paper says the choice matters and can be avoided by testing against all scoring rules; the alternative (lambda_t) may be re-chosen from the past. There is no versioned evaluator and nothing about what happens to past results when an evaluator changes.
QUOTE (p. 3): "When comparing probability forecasts with scoring functions, the …"
QUOTE (p. 8): "Recall that at any t, the λt may …"
SEARCH: version | replay | reproduce | re-estimat → 0 hits; judge | evaluator → 0 hits (the 3 hits for "benchmark|judge|evaluator" are "benchmark").

### A6 The human
NOT ADDRESSED. The "forecast user" is a statistician who may stop or continue evaluation; the user's acts are not logged, counted or priced.
SEARCH: human | owner | operator | oversight | approv | veto | ratif → 0 hits; intervention | repair → 0 hits; user → many hits, all "forecast user" in the sense of the person running the comparison.

### A7 Pre-registration
NOT ADDRESSED. The paper says classical tests need a pre-fixed sample size and that the e-value user must specify an alternative; it does not seal or register criteria before a trial.
SEARCH: preregist | pre-regist | registered | sealed | before the trial → 0 hits; in advance | prespecif → 2 hits (one on a classical test's sample size being fixed in advance, one on not specifying alpha in advance); registration → 0 hits.

### A8 Scored claims
YES. The objects tested are probability forecasts for binary events, scored by proper (consistent) scoring rules (Brier, logarithmic, spherical); the e-value is described as a bet whose product is capital.
QUOTE (p. 2): "Well-known examples are the Brier score (y − …"
QUOTE (p. 6): "An e-value can be interpreted as a bet …"
QUOTE (p. 1): "Their quality is commonly assessed with proper scoring …"

### A9 Independent or diverse checking
NOT ADDRESSED. No multiple checkers, models or independence of errors; "independent" refers to observations, and "ensemble" to weather ensembles.
SEARCH: checker | reviewer | diverse | diversity | model famil → 0 hits; independent → 8 hits, all independence of observations, forecasts or e-values; correlated errors → 0 hits.

### A10 What was evaluated
YES. A simulation of independent forecasts (T = 600, with sample sizes 150 to 2400 in the appendix), a moving-average time-series simulation (lags 1 to 3), and a ten-year precipitation case study at four airports (lags 1 to 5); negative results are reported (the e-values have lower power than t-tests; some pairs show no evidence).
QUOTE (p. 12): "The dataset covers the period from January 06, …"
QUOTE (p. 13): "HCLR does not outperform IDR for PoP forecasts …"

## Closest to jack, and where it differs
(My reading.) Nearest to jack's "value" wealth process: a product of one-step e-values built from score differences of probability forecasts is a non-negative supermartingale under the null, so a threshold of 1/alpha = 20 gives a level-0.05 test valid under optional stopping and continuation (Props 3.4, 3.5). That is the mechanism of jack's "pooled forecasts beat a base rate" criterion, and the paper's remark that continuation may depend on past data bears on never resetting wealth between windows. The null is demanding: conditional dominance at every time point, not an average. For lag h > 1 the paper averages h interleaved products and loses power; this is the text's answer to overlapping horizons. Not in the paper: any log, law, agent, human, evaluator change, pre-registration or committed rate p0.

## Anything odd
None. The copy is the arXiv v3 preprint, not the journal version; the page count is 26 including the appendix and additional figures.
