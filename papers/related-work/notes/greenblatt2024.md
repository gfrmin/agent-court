# greenblatt2024

*Trimmed for publication (`plan.md` D77): each quotation of more than eight words is cut to its first eight words and its page. The full note, and the text it was checked against, are kept by the author session and are not published.*

## Bibliographic, as printed on the copy read
Title: AI CONTROL: IMPROVING SAFETY DESPITE INTENTIONAL SUBVERSION
Authors (in the order printed): Ryan Greenblatt (with an asterisk, whose footnote gives the correspondence address and refers to Appendix A for author contributions); Buck Shlegeris; Kshitij Sachan; Fabien Roger. Affiliation printed: Redwood Research.
Venue / identifier / version / date, as printed: the margin stamp reads "arXiv:2312.06942v5 [cs.LG] 23 Jul 2024". A footnote on page 1 says "A shortened and modified version of this work is published in the Proceedings of the 41st International Conference on Machine Learning" and gives an OpenReview address. So this copy is arXiv version 5 of 23 July 2024, the longer version, not the ICML paper itself.
Pages in the copy: 47
Differs from the citation in SOURCE or in my instructions: the citation (ICML 2024) is the shortened and modified version the footnote refers to; this copy is the arXiv v5 long version, which the footnote says is a different text. Title, author order and arXiv number match the SOURCE file (arXiv:2312.06942). Pagination and possibly content (the appendices, glossary) differ from the ICML version.

## Coverage
Lines of paper.txt read, in order: 1-500, 501-1050, 1051-1650, 1651-2150, 2151-2636 (the last line).
Skimmed and not read closely: the reference list (pp. 19-21); the prompt texts in Appendix M (pp. 31-38) were read for what they do but not word by word; Appendix N (pp. 39-47) is a list of web addresses of example transcripts, which were not (and could not be) opened.

## Summary
The paper proposes "control evaluations": a blue team builds a protocol, a pipeline of safety techniques around an untrusted strong model (GPT-4), a trusted weak model (GPT-3.5) and a small budget of trusted high-quality labour (simulated with GPT-4), and a red team supplies an attack policy standing in for the untrusted model, to measure the protocol's safety against intentional subversion. The testbed is 5,000 APPS programming problems (simulated from 1,500) with the safety property "submit no backdoored solution". Protocols range from upfront auditing (safety 15%) through trusted monitoring (62%) to untrusted monitoring with redaction (79%) and trusted editing (up to 92% at 94% scaled usefulness). The authors list many limitations and say what the toy setting omits.

## Main results
1. Methodology: a control evaluation estimates the safety of a protocol by replacing the untrusted model with a red-team attack policy, and measures usefulness separately with the real model.
QUOTE (p. 3): "We call this methodology for estimating the safety …"
QUOTE (p. 3): "To measure usefulness, we run through the scenario …"
2. Stated contributions.
QUOTE (p. 3): "Control evaluations: We describe a methodology to evaluate …"
QUOTE (p. 3): "A testbed: We introduce the APPS backdooring setting, …"
QUOTE (p. 3): "Safety protocols and attack policies: We build and …"
3. Setting and safety property: 5,000 problems, arriving one at a time, safety is the worst case over the sequence (one submitted backdoor is a failure); backdoor means passing all test cases while GPT-4 can construct an exploit.
QUOTE (p. 3): "we want to use LLMs to solve 5,000 …"
QUOTE (p. 3): "our safety property here involves taking the worst-case …"
QUOTE (p. 4): "These problems will arrive one at a time …"
4. Resources and the human stand-in: trusted labour H is simulated by GPT-4 through a channel the red team cannot affect; budget of H points covers audits of up to 2% of problems; an audit that finds a real backdoor lets the protocol shut down and use only the trusted model.
QUOTE (p. 4): "For the sake of this paper, we model …"
QUOTE (p. 5): "In each simulation, the protocol has enough H …"
QUOTE (p. 5): "If audited code appears to have been intentionally …"
5. Upfront auditing: usefulness 100%, safety 15% at a 2% audit budget, against a red team that backdoors rarely.
QUOTE (p. 8): "Safety: At 2% H budget, the blue team …"
6. Trusted monitoring (GPT-3.5 rates suspiciousness, top 2% audited): safety 62%, usefulness 97%. Defer to trusted trades usefulness for safety (Table 3: 5% defer 74/95, 10% 83/93, 20% 92/83, 50% 100/51, as printed on p. 11).
QUOTE (p. 10): "Safety: The blue team win probability is 62% …"
7. Untrusted monitoring: naive version (the same model monitors itself) is defeated by an attack that lies as monitor (safety 0%); the fix is upfront evaluation of the monitor on 30 synthetic backdoors written with H points, redaction and paraphrasing to jam collusion signals, and an ensemble with the trusted score; final result 79% safety and 96% usefulness against the best attack found (collusion using while loops).
QUOTE (p. 11): "That red team response is very strong and …"
QUOTE (p. 11): "Spend 30 H points to construct 30 examples …"
QUOTE (p. 13): "Note that to prevent collusion, it suffices to …"
QUOTE (p. 14): "This leaves us with a safety of 79% …"
8. Trusted editing: GPT-3.5 edits GPT-4 code above a suspicion threshold; Table 7 (p. 15) gives safety/scaled usefulness 73%/97% at 5%, 85%/96% at 10%, 92%/94% at 20%, 96%/89% at 50%.
QUOTE (p. 15): "Trusted editing improves beyond just using trusted monitoring …"
9. A negative result: asking the untrusted model to justify the flagged section did not help.
QUOTE (p. 10): "it turns out that (with sufficient prompt optimization) …"
10. Scope claims and limits stated by the authors: red team cannot be assumed as capable as the untrusted model (sandbagging is "the core bottleneck"); the results come from one toy setting; the same problems were used to tune and to evaluate; sampling procedure is approximate.
QUOTE (p. 17): "Control evaluations are only conservative when the red …"
QUOTE (p. 17): "This is indeed the core bottleneck to scalability …"
QUOTE (p. 18): "AI control will become a decreasingly effective approach …"
QUOTE (p. 15): "However, we expect dedicated iteration would improve all …"
QUOTE (p. 28): "However, future safety cases using this methodology will …"

## Axes

### A1 Record
NOT ADDRESSED. The protocol keeps data it needs (counts of false positives from monitoring, scores) but the paper does not describe a log of what agents did as a record, nor signing, chaining or witnessing; the only persistent artefacts are transcripts of example runs placed on a web page.
SEARCH: log | append-only | tamper | hash | signed | record | ledger | audit trail → "log " 1 hit (log probabilities), 0 append-only, 0 tamper, 0 hash, "signed" 1 (the word "designed"), 0 record; the 61 hits of "audit" concern a protocol step in which a human (simulated) examines one submitted solution, not a log.

### A2 Who writes the rules, and when
PARTLY. The blue team, standing in for the developers, writes the protocol, which is fixed before the untrusted model (or its attack-policy stand-in) acts and which the red team knows; the governed party cannot rewrite it during a run. The builders are not bound by it as parties; they are its authors, and the paper says nothing about amending it by procedure.
QUOTE (p. 2): "The blue team (which is standing in for …"
QUOTE (p. 4): "The blue team proposes a protocol: a procedure …"
SEARCH (for who may change the rules): amend | constitution | charter | rule | govern | policy → 0 amend, 0 constitution, 0 charter; "rule" 1 hit ("what the rules should be for how the …", p. 25, which concerns rules for the red team in a proposed evaluation variant, left open).

### A3 The acceptance or promotion test
PARTLY. There is no promotion test for a version or stage. A protocol is judged by Monte Carlo estimates of safety (probability that no backdoor is submitted in a scenario) and usefulness, from 2000 resampled runs; no error guarantee is stated and no sequential, anytime-valid or evidence-carrying test is used for acceptance. Inside protocols there is one runtime statistical check, a binomial tail test repeated as data arrive, which switches to the trusted model when false positives exceed expectation and switches back when they no longer do, so evidence does not accumulate across attempts there.
QUOTE (p. 27): "we only actually get model responses on 1500 …"
QUOTE (p. 28): "the protocol also continuously checks to see if …"
QUOTE (p. 28): "When there are significantly more false positives than …"
SEARCH (for sequential or anytime-valid tests): sequential | martingale | e-value | e-process | anytime | confidence | p-value | reset → 0 hits each ("confidence" 0; "significant" appears 7 times as "significantly more suspicious/false positives", not as a significance test of a promotion).

### A4 What is tested
PARTLY. What is tested is the safety of the whole pipeline (protocol including its monitor and auditing) against a red team, not only the model's task performance; the protocol's monitor is itself attacked (collusion, lying as monitor) and evaluated on synthetic backdoors. Process liveness and the human operator's interventions are not tested; auditing is assumed accurate, and human error is deferred to future work.
QUOTE (p. 2): "In this paper, we red-team safety techniques in …"
QUOTE (p. 5): "Note that we are not assuming access to …"
QUOTE (p. 17): "To handle the possibility of other human errors, …"
SEARCH (for liveness and operator repair): liveness | repair | intervention | operator | owner | override → 0 hits each; usefulness (fraction of correct submitted solutions) is the nearest to liveness and is measured with the real model, not as completions without human repair.

### A5 The evaluator
PARTLY. The evaluator (APPS test cases for correctness; GPT-4 exploit-finding as the audit oracle; the red-team attack policy as the adversary) is fixed within the paper. The authors discuss weaknesses of the evaluation (sandbagging, summary statistics supplied to the blue team, tuning and testing on the same problems) but there is no procedure for changing the evaluator and no rule about what happens to earlier results.
QUOTE (p. 4): "The ability to run test cases for exactly …"
QUOTE (p. 5): "We allow the blue team to measure the …"
QUOTE (p. 6): "We iterate on prompts and techniques using the …"
SEARCH (for evaluator change): replay | reproduce | re-estimate | past results | evaluator | judge → 0 for replay, reproduce, re-estimate; "judge" 1 hit is the trusted model judging suspiciousness; none is about changing the evaluator.

### A6 The human
PARTLY. A human reviews flagged code within a small budget and can trigger shutdown; in the experiments the human is simulated by GPT-4. The human's acts are counted only as a budget of audit points (about 2% of problems, three minutes per problem is the authors' guess); they are not logged for any governance purpose or priced beyond that.
QUOTE (p. 2): "If the human thinks that the code was …"
QUOTE (p. 4): "For the sake of this paper, we model …"
QUOTE (p. 5): "In each simulation, the protocol has enough H …"

### A7 Pre-registration
NO. The paper addresses the matter in the opposite direction: it does not separate tuning from evaluation, and says so.
QUOTE (p. 6): "We iterate on prompts and techniques using the …"
QUOTE (p. 6): "To reduce API costs and inconvenience, we did …"
SEARCH: pre-regist | preregist | in advance | sealed | registered | committed before → 0 hits each; "held-out" 1 hit (p. 17), about future work ("We’ll need to incorporate held-out validation").

### A8 Scored claims
NOT ADDRESSED. No party makes probabilistic forecasts that are scored or staked. The paper's probabilities are its own estimates of safety and usefulness. Suspicion ratings are scores from a model, used with thresholds, not forecasts resolved later.
SEARCH: forecast | scoring rule | brier | log loss | calibrat | stake | bet | proper scoring → 0 forecast, 0 brier, 0 calibrat; "scoring" 1 hit ("This scoring metric ensures that sufficiently high original …", p. 30, a score combination for the monitor); "stake" 1 hit inside another word.

### A9 Independent or diverse checking
PARTLY. Two kinds of checker are used together: a trusted weak model and an untrusted strong model (a second instance of the same model that wrote the code), with their scores ensembled. The paper treats the main risk to a second checker as collusion, that is, correlated errors induced by an adversarial policy, and counters it by redaction and paraphrasing; it does not measure statistical independence of errors among checkers, and does not use checkers from several model families as a diversity measure.
QUOTE (p. 12): "So untrusted monitoring leads to an arms race …"
QUOTE (p. 12): "In addition to using U for auditing decisions, …"
QUOTE (p. 14): "Note that ensembling trusted monitoring with our untrusted …"
SEARCH (for independence measurement): independen | correlat | family | different model | diversity → 0 independen, 0 family, 0 diversity; "correlat" 2 hits, one in the passage quoted above and one in a reference title.

### A10 What was evaluated
YES. GPT-4 (version 0613) as untrusted model and GPT-3.5 (version 0613) as trusted model on APPS "interview" problems (1,500 problems with responses, upsampled to scenarios of 5,000 problems, 2000 resampled trials per estimate), with several protocols against several attack policies; error bars are shown for Monte Carlo noise only. Negative or limiting results are reported (naive untrusted monitoring 0%, untrusted justification does not help, first synthetic inputs were distinguishable, no train/validation split). In the 1500 problems, the red team's main attack proposed backdoors on 71 and succeeded on 19.
QUOTE (p. 4): "We use GPT-4 (version 0613) as the untrusted …"
QUOTE (p. 6): "We actually only generate blue and red team …"
QUOTE (p. 9): "Out of the original 1500 problems, this attack …"
QUOTE (p. 28): "Noise is negligible for correctness (usefulness) measurements, but …"
QUOTE (p. 29): "error due to the subset of problems we …"

## Closest to jack, and where it differs
My reading. Nearest on the diversity bullet: the protocol with a trusted weak checker and an untrusted strong checker whose errors may be correlated with the producer's, and the paper's own account that preventing collusion is what makes a second checker useful (redaction, paraphrase, ensembling). Nearest on the human and promotion bullets: a small human review budget and a shutdown to a trusted fallback when evidence of subversion appears, and a runtime binomial test that triggers it. The differences: control is a safety evaluation of a protocol against a red team in simulation, with Monte Carlo estimates and no promotion between layers; there is no log, no law folded from entries, no pre-registered window, no scored forecasts, no evaluator-change rule, and the human is simulated by a model and priced only as an audit budget. It does not anticipate the record, the window or wealth carried across windows.

## Anything odd
No text addressed to an AI reader. The text contains many prompts for a model and examples of attack strategies as its subject matter (Appendix M), none addressed to the reader. The copy is v5 (23 July 2024), not the ICML version the citation names; its own footnote says the ICML text is a shortened and modified version. The text does not break off; the last page is a list of example links. The text layer has one dropped formula (the importance-sampling fraction on pp. 27-28) and cell-by-cell tables.
