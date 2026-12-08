# holmstrom1979

*Trimmed for publication (`plan.md` D77): each quotation of more than eight words is cut to its first eight words and its page. The full note, and the text it was checked against, are kept by the author session and are not published.*

## Bibliographic, as printed on the copy read
Title: Moral Hazard and Observability (JSTOR cover page; the text layer of the article page reads "Moralhazardand observability")
Authors (in the order printed): Bengt Holmstrom (Swedish School of Economics and Business Administration)
Venue / identifier / version / date, as printed: The Bell Journal of Economics, Vol. 10, No. 1 (Spring, 1979), pp. 74-91; published by The RAND Corporation; JSTOR Stable URL http://www.jstor.org/stable/3003320; JSTOR copy accessed 09/12/2010
Pages in the copy: 19 (page 1 is the JSTOR cover page; the article is pages 2-19)
Differs from the citation in SOURCE or in my instructions: no difference found

## Coverage
Lines of paper.txt read, in order: 1-1572 (whole file, in four chunks: 1-450, 451-900, 901-1400, 1401-1572)
Skimmed and not read closely: the reference list (lines 1495-1572) and the JSTOR cover page (lines 1-25). The text layer drops most spaces and sometimes interleaves lines of a displayed formula or footnote into the running text; the formulae are garbled throughout, and I read the results from the prose and from the proof structure, not from the formulae.

## Summary
A paper of economic theory on a principal-agent relationship with moral hazard: the agent takes an unobserved action, the principal sees the payoff x and possibly an extra signal y. It characterises the optimal sharing rule when only x is observed (second-best, strictly worse than first-best), applies it to show insurance deductibles are optimal, extends the characterisation to sharing rules s(x,y), and proves that a signal is valuable (both parties can be made strictly better off) if and only if it is informative, meaning x is not already a sufficient statistic for (x,y) with respect to the action. It then relaxes homogeneous beliefs so the agent knows more when he acts. No agent systems, data, or experiments; one worked numerical example.

## Main results
(Setting, from the text: a principal with utility G(w) over wealth and an agent with utility U(w) minus V(a), U concave, who chooses an action a before the state is known; both parties agree on the probability distribution of the state; the contract is a sharing rule of the observed payoff, and of a further signal y in Sections 4-5.)

1. Model and assumptions. The agent is assumed strictly risk averse (risk neutrality would remove the moral-hazard problem); the principal may or may not be risk neutral; beliefs are homogeneous up to Section 6.
 - QUOTE (p. 4): "problemof moralhazard can be avoided when the agentis …"
 - QUOTE (p. 4): "The principalmayor maynotbe riskneutral"
 - QUOTE (p. 4): "It is assumed that both parties agree on …"
 - QUOTE (p. 3): "homogeneousbeliefsare assumed, butin Section 6 thisassumptionis relaxedto theextentthatwe …"

2. Proposition 1 (second-best is strictly worse). Under V' > 0 and the distribution of the payoff shifting in the sense of first-order stochastic dominance with the action (strictly for some x), the multiplier on the agent's first-order incentive constraint is positive; equivalently the principal would like the agent to increase his effort under the second-best rule. Corollary 2: the second-best solution is strictly inferior to a first-best solution (assuming the density derivative in a exists).
 - QUOTE (p. 6): "or equivalently:The principalwould like to see the agent …"
 - QUOTE (p. 6): "Under the assumptionof Proposition1, the second-bestsolutionis … strictlyinferiorto …"

3. The optimal sharing rule uses the payoff as a signal of the action. The deviation from first-best risk sharing is in proportion to f_a/f, the derivative of the log-likelihood in the action.
 - QUOTE (p. 7): "In this sensefa/f measureshow stronglyone is inclinedto inferfromx …"

4. Proposition 2 (deductibles). Given the stated assumptions on the accident distribution (a mass point at no loss and a continuous damage distribution, with the precautionary action lowering the probability of every loss), optimal accident insurance entails a deductible; if the action affects only the probability and not the size of the loss, and the insurer is risk neutral, a deductible alone is optimal.
 - QUOTE (p. 9): "Proposition2. Giventheassumptionsin (11), optimalaccidentinsurancepolicies entail a deductible."

5. Optimal use of an additional signal y observed by both parties (equation 13): the sharing rule s(x,y) depends on y exactly through the likelihood ratio f_a(x,y,a)/f(x,y,a), so that for the same x the agent should receive different pay under different contingencies signalled by y.
 - QUOTE (p. 10): "Lety be a signal(possiblyvector-valued),whichin additiontox, is observed"
 - QUOTE (p. 10): "Thus, forthe same value ofx, butunderdifferent contingenciessignalledbyy, theagentshouldgenerally …"

6. Definition of a valuable signal.
 - QUOTE (p. 11): "A signaly is said to be valuable ifboththe …"

7. Definition of informative / noninformative. Condition (17): f(x,y;a) = g(x,y)h(x,a) for almost every (x,y), with g and h nonnegative, is the condition under which x is a sufficient statistic for (x,y) with respect to the action when the action is viewed as a random parameter. A signal is noninformative when (17) holds, informative when (17) is false. (The author notes that (16), the same condition stated on the likelihood ratio, is equivalent to (17) only if it holds for all values of a, and the analysis restricts itself to distributions for which it holds for all a or for none.)
 - QUOTE (p. 12): "That is, when (17) holds,x is a sufficient …"
 - QUOTE (p. 12): "Definition:A signaly is said to be informativeabout a …"

8. Proposition 3 (the main result; the author calls it "the main result of the paper"). Let s(x) be an optimal sharing rule for which the agent's choice of action is unique and interior in the action set. Then a sharing rule s(x,y) that strictly Pareto dominates s(x) exists if and only if (17) is false; a signal is valuable if and only if it is informative. The sufficiency half (informative implies valuable) rests on the positive multiplier of Proposition 1; the necessity half (noninformative implies valueless) is shown by constructing from any s(x,y) an s(x) that is at least as good, using Jensen's inequality twice.
 - QUOTE (p. 12): "Proposition3. Let s(x) be an optimalsharingrule forwhichthe agent's …"
 - QUOTE (p. 11): "We shall prove this propositionformallybelow as it is …"

9. Remarks to Proposition 3. (a) If attention is limited a priori to a restricted class of contracts, informativeness may not be sufficient for improvement within that class. (b) If f_a/f is continuous there is a single region Y such that the indicator function of Y is a valuable signal, so a dichotomous contract improves on s(x) without using all of y. (c) The result extends to an additional signal y2 given an already observed y1.
 - QUOTE (p. 14): "can be improvedupon by a dichotomouscontractof theform"
 - QUOTE (p. 14): "Since dichotomous contractsare simplerto administer,thisresultsuggestsan explanationof their frequentuse."

10. Interpretation: pure randomisation does not pay, but any informative signal, however noisy, has positive value if obtained and administered at no cost; the proposition says nothing about how valuable the signal is.
 - QUOTE (p. 15): "Basically, it tells us thatpure randomizationdoes not pay."
 - QUOTE (p. 15): "The more importantpart of the propositionis the resultthat …"
 - QUOTE (p. 15): "The last two examples bringattentionto the fact that …"

11. Special cases of informativeness (stated by the author, not given proposition numbers): a signal independent of x (for example direct supervision of the agent) is informative whenever its distribution depends at all on the action; a conditional information system (observe y only if the outcome is below a threshold) and a randomly sampled signal are also informative, and may be net-valuable once their cost is counted.
 - QUOTE (p. 15): "Even the most casual supervisionof an agent can …"
 - QUOTE (p. 15): "thaty is also informativeand, dependingon the costs of …"

12. Asymmetric information (Section 6): when the agent observes a signal z about the state before acting, the characterisation (25) is an average over z of the incentive effects; the necessary half of Proposition 3 (a noninformative signal is valueless) extends directly, with noninformativeness defined by f(x,y,z;a) = g(x,y)h(x,z;a); the sufficiency half needs a minor genericity qualification.
 - QUOTE (p. 17): "The necessarypartof Proposition3, namelythata noninformative … valueless, extendsreadilyto …"

13. Concluding statement of what was shown.
 - QUOTE (p. 17): "contractscan generallybe improved.A simplenecessary and sufficient condition for …"

14. Illustration (the repairman example, exponential outcome, quadratic disutility): numerical welfare for first-best and second-best without monitoring.
 - QUOTE (p. 7): "The welfaremeasure for the first-best solutionis 3/4and forthe …"

## Axes

### A1 Record
NOT ADDRESSED. The paper has no log or record of what parties did; the "information system" is a signal y that both parties observe and that enters the contract, not a stored trail.
SEARCH: log | ledger | record | append-only | hash | signature | witness | audit → 0 hits for each (a looser "log" hits only the likelihood function log f, "append" hits only "Appendix"); the nearest idea in the text is monitoring or supervision of the agent as a source of a signal, which is not a log.

### A2 Who writes the rules, and when
PARTLY. The sharing rule is agreed before the agent acts and before the state is known, between the principal and the agent in an abstract two-party model; nothing is said about who drafts it, whether builders are bound, or how the rule is changed.
 - QUOTE (p. 16): "Commonlythiswill not be the case. Afterthe sharingrule is …"
SEARCH: charter | constitution | amend | legislat | commit → 0 hits each; "rules" (4) are sharing rules or the rule of inference, not governance rules.

### A3 The acceptance or promotion test
NOT ADDRESSED. The criterion in the paper is Pareto improvement of a contract, shown by proof; there is no sequential or statistical test and no error guarantee.
SEARCH: martingale | e-value | sequential | confidence | significance | hypothes | test | type I → 0 hits each; "statistical" (1) is "sufficient statistic"; "significan" (1) is not a test.

### A4 What is tested
NOT ADDRESSED. Nothing is tested or evaluated empirically; the object studied is the contract, and the human operator is not a party.
SEARCH: override | overrid | approv | ratif | human | oversight → 0 hits each; "repair" (10) is the repairman in the worked example; "veto" (1) is a substring of "haveto" in the text layer, not a veto power.

### A5 The evaluator
NOT ADDRESSED. No evaluator, benchmark or judge that could change.
SEARCH: benchmark | evaluator | grader | judge → 0, 0, 0, 1 hits; the one "judge" is "theirperformanceis always judged againstinformation" (managers judged against information on what was achievable), not an evaluator that changes; "metric" hits are "asymmetric".

### A6 The human
NOT ADDRESSED. The principal and agent are abstract economic agents; no human approves, repairs or is logged.
SEARCH: human | override | approv | ratif | oversight | repair → 0, 0, 0, 0, 0, 10 hits; the "repair" hits are the repairman example.

### A7 Pre-registration
NOT ADDRESSED. The contract is agreed before the outcome, but the paper has no pre-registration of success criteria for a trial and nothing is sealed or signed.
SEARCH: pre-regist | prespecif | sealed | ex ante | prestate → 0 hits each.

### A8 Scored claims
NOT ADDRESSED. The probability distributions are of outcomes and are common knowledge; no party forecasts and no scoring rule is used.
SEARCH: forecast | scoring rule | brier | log loss | wager | bet | stake → 0 hits each ("bet" matches only "between" in a looser search).

### A9 Independent or diverse checking
NOT ADDRESSED. More than one signal is considered, but not more than one checker; "independent" is statistical independence of y and x in the special case of a signal independent of the payoff, not independence of checkers' errors.
SEARCH: diverse | redundan | second checker | ensemble | cross-check → 0 hits each; independent (8) refers to random variables (for example "y is independent of x").

### A10 What was evaluated
NOT ADDRESSED. Pure theory; the only numbers are those of the worked repairman example.
SEARCH: experiment | empirical | simulat | dataset | language model | LLM | benchmark → 1, 1, 0, 0, 0, 0, 0 hits; "experiment" (1) is "Comparison of Experiments" in the reference list; "empirical" (1) is a remark that there is "substantial empirical" support for contracts being elaborate, with no data given; "trial" (1) is "Industrial" in a reference.

## Closest to jack, and where it differs
(My reading.) The nearest thing is the informativeness result: an extra signal enters the contract only to the extent that it tells something about the action beyond what the payoff already does (the sufficient-statistic condition), which bears on whether a further check, review or checker in jack adds evidence at all. Jack's second checker is useful only if its verdict is informative about correctness beyond the first checker's, the same shape as (17); Holmström proves this for a fixed, common-knowledge likelihood model with a risk-averse agent and homogeneous beliefs, not for a model learned from a log. Also related: the paper's dichotomous contract (remark 3) and its conditional information systems (check y only when the outcome is bad) resemble sampling a review only after a bad outcome. Nothing in the paper anticipates the record, promotion by sequential test, or scored forecasts.

## Anything odd
The first page is a JSTOR cover page with usage terms; its text is boilerplate, addressed to no AI reader. The text layer is badly spaced (words run together) and lines of formulae and footnotes are interleaved with running text in several places (for example pages 4, 6, 12); I used only quotations that survive this. Nothing addressed to an AI reader. No pages missing; the text does not break off.
