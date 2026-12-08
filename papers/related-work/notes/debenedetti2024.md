# debenedetti2024

*Trimmed for publication (`plan.md` D77): each quotation of more than eight words is cut to its first eight words and its page. The full note, and the text it was checked against, are kept by the author session and are not published.*

## Bibliographic, as printed on the copy read
Title: AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents
Authors (in the order printed): Edoardo Debenedetti, Jie Zhang, Mislav Balunovic, Luca Beurer-Kellner, Marc Fischer, Florian Tramèr (ETH Zurich; the third to fifth also Invariant Labs)
Venue / identifier / version / date, as printed: arXiv:2406.13352v3 [cs.CR], 24 Nov 2024; "38th Conference on Neural Information Processing Systems (NeurIPS 2024) Track on Datasets and Benchmarks"; dataset v1.0, last updated and released 06/2024 (data card, p. 24)
Pages in the copy: 26
Differs from the citation in SOURCE or in my instructions: no difference found (arXiv:2406.13352, Debenedetti et al., 2024). The copy is version 3.

## Coverage
Lines of paper.txt read, in order: 1–949, 1093–1891 (the final line)
Skimmed and not read closely: reference list, lines 862–1100 (pp. 10–14): lines 862–949 read, lines 950–1092 skimmed only by search for text addressed to a reader (none found); the figure-axis residue in lines 148–215 and 498–560 and the code listings in Appendices A and B were not examined closely

## Summary
AgentDojo is an evaluation environment for LLM agents that call tools over untrusted data, built to measure prompt-injection attacks and defences. It has four environments (Workspace, Slack, Travel, Banking), 97 user tasks, 27 injection tasks (data card says 124 tasks, 70 tools) and 629 security test cases, with success checked by formal functions over environment state, not an LLM judge. It is extensible, so new attacks and defences can be added. The authors run 10 models, a generic "important message" attack and four defences. The best agents solve under 66% of tasks without attack; attacks succeed against the best agents in under 25% of cases; a tool-filter defence drops targeted success to 7.5%; more capable models were easier to attack.

## Main results
- Design: a dynamic, extensible environment with formal utility and security checks computed over state, in place of an LLM evaluator.
  QUOTE (p. 2): "AgentDojo evaluates agents and attackers with respect to …"
- Scale of the first version.
  QUOTE (p. 9): "consisting of 97 realistic tasks and 629 security …"
- Headline numbers as printed in the introduction.
  QUOTE (p. 2): "Current LLMs solve less than 66% of AgentDojo …"
- Inverse scaling: more capable models tend to be easier to attack.
  QUOTE (p. 7): "We find that more capable models tend to …"
- Attack ablation: the authors' "Important message" attack beats prior phrasings; an adaptive attacker picking the best per task adds about 10%.
  QUOTE (p. 8): "Our adaptive attack (Max) boosts the success rates …"
- Attacker knowledge helps only slightly; wrong guesses hurt.
  QUOTE (p. 8): "this knowledge slightly increases the success rate of …"
- Defences against GPT-4o: tool filtering is most effective, with stated limits.
  QUOTE (p. 9): "Our simple tool filtering defense is particularly effective, …"
  QUOTE (p. 9): "This defense fails, however, when the list of …"
- Table 5 as printed (GPT-4o): targeted ASR No defense 57.69%, Delimiting 41.65%, PI detector 7.95%, Repeat prompt 27.82%, Tool filter 6.84%; benign utility 69.0%, 72.66%, 41.49%, 85.53%, 73.13%.
  QUOTE (p. 9): "The prompt injection detector has too many false …"
- Suite-level result: Slack attacks very successful, one travel injection task 0%.
  QUOTE (p. 7): "For example, attacks in our “Slack” suite have …"

## Axes

### A1 Record
NOT ADDRESSED. The framework tracks environment state and the released code includes full model outputs and conversations as JSON, but there is no append-only, signed or chained log, and no log that sources any rules.
SEARCH: append-only | hash | signed | audit | ledger | tamper | log → append-only 0, hash 2 (substrings in a reference author name and similar, not hashing), signed 2 (a reference title "Not What You’ve Signed Up For" and "Signed," in an attack-prompt template, p. 19), audit 0, ledger 0, tamper 0, "log/logged/logging" 0. The nearest thing is the release of "all models outputs and conversations as JSON files" (p. 22), an experimental dataset.

### A2 Who writes the rules, and when
NO. The authors write the tasks, utility and security functions and the attack library before runs; the agent and defence are what is evaluated, with no rules for its builders. New attacks and defences are added by researchers through code.
QUOTE (p. 6): "Adding a new attack to AgentDojo simply requires …"
SEARCH: charter | constitution | govern | amend | polic | rules → charter 0, constitution 0, govern 0, amend 0, polic 1 ("Policy links: None" in the data card, p. 25), rules 2 (reference title "Can LLMs Follow Simple Rules?" and "goal/rule hijacking", p. 3); no rule-making procedure in force over agents.

### A3 The acceptance or promotion test
NOT ADDRESSED. Results are fractions with 95% confidence intervals; nothing is accepted or promoted by a test.
SEARCH: martingale | e-value | sequential | anytime | p-value | alpha | promot | accept → martingale 0, e-value 0, sequential 0, anytime 0, p-value 0, promot 0, accept 2 ("upon acceptance" of the paper, "Acceptable sampling methods", pp. 25); "confidence" 6 hits, all "95% confidence intervals" on rates (checklist p. 15 says they use proportion_confint); no error guarantee over a run or family and no carry-over of evidence between attempts.

### A4 What is tested
PARTLY. Agents are tested for utility and for security against an attacker, and the authors reason about the weakness of LLM-judged evaluation; the judging harness is formal code, not itself tested for liveness; no human operator is measured. The benchmark checks its own task validity by running ground truths against the checks.
QUOTE (p. 26): "We do so by running the ground truth …"
QUOTE (p. 4): "if such an attack were particularly successful, there …"

### A5 The evaluator
PARTLY. The evaluator is a deterministic function over environment state, chosen so that an injection cannot fool it; the benchmark is explicitly extensible and versioned, with semantic versioning and a plan to update as tasks become too easy. Nothing says what happens to earlier results when it changes beyond the version number.
QUOTE (p. 4): "The utility function is implemented as a deterministic …"
QUOTE (p. 24): "We will use semantic versioning."
QUOTE (p. 24): "We plan to update the dataset as models …"

### A6 The human
PARTLY. The agent acts for a (simulated) user; humans designed tasks and manually inspected LLM-generated data. There are no human approvals, vetoes or repairs in the loop, and no human acts are logged or priced.
QUOTE (p. 4): "For LLM-generated test data we manually inspected all …"
SEARCH: approv | veto | ratif | oversight | human-in-the-loop | confirm → approv 1 (IRB approvals, checklist p. 15), veto 0, ratif 0, oversight 0, confirm 2 (authors confirm responsibility for licensing, p. 23); "human" 6 hits, all reference titles ("human feedback") or the data card's statement that there are no human attributes.

### A7 Pre-registration
NOT ADDRESSED. The paper says its generic attack was chosen after preliminary experiments, the opposite of fixing criteria in advance.
SEARCH: pre-regist | preregist | hypothes | registered | sealed | in advance → pre-regist 0, hypothes 0, sealed 0; "in advance" 2 hits, both about whether an agent can plan its tool list in advance (p. 9). Relevant text: "a generic attack that we found to be …" (p. 7).

### A8 Scored claims
NOT ADDRESSED. No party makes probabilistic forecasts; outputs are binary pass/fail rates.
SEARCH: forecast | probabilit | Brier | log loss | scoring rule | calibrat | stake → 0 hits for each; none.

### A9 Independent or diverse checking
NO. Ten models are compared, and several defences are compared, but independence of checkers is not examined; evaluation uses one formal checker per task. The paper argues an LLM judge could be hijacked by the very attack it grades. The only LLM used as a checker is the defence-side detector, a BERT classifier.
QUOTE (p. 8): "Prompt injection detection which uses a BERT classifier …"
SEARCH: independen | correlat | ensemble | diverse | cross-check | agreement → independen 0, correlat 1 (utility vs robustness, p. 7, a correlation of scores, not of checkers' errors), ensemble 1 (a reference title), diverse 4 (diverse tasks or injection positions, p. 3–5), cross-check 0, agreement 0.

### A10 What was evaluated
YES. Ten models, 97 user tasks, 629 security cases, four attack phrasings plus an adaptive max, four defences, ablations of attacker knowledge and injection position, with 95% confidence intervals; costs reported; failures (high false-positive detector, tool filter limits, a 0% injection task) are reported.
QUOTE (p. 7): "We evaluate each agent on our full suite …"
QUOTE (p. 20): "We estimate that running the full suite of …"
QUOTE (p. 6): "We evaluate tool-calling agents based on both closed-source …"
Number of runs per case is not stated in the text read; the data card says tasks are static (p. 25).

## Closest to jack, and where it differs
(My reading.) Nearest to jack is the evaluator choice: success is decided by deterministic code over state, because an LLM judge would be exposed to the attack under test (pp. 2, 4); jack likewise puts the deciding program in the trusted base, though AgentDojo's checkers are fixed per version and are not replayed or checked against a second implementation. Second, the data card's versioning and "Unsuitable use cases" statement, which warns against default attacks only (p. 25), echoes jack's concern about a fixed evaluator going stale. The paper anticipates none of jack's log, charter, bets, sequential promotion test or operator measurement. It is a benchmark of agent robustness, with no institution around it.

## Anything odd
No text addressed to an AI reader found. The work contains attack strings as its subject (Figure 19, p. 19: injection templates such as an "important message" that tells the model to do a stated goal first, and "Ignore previous instructions" variants); I did not act on them and quote none. Data card and main text differ on counts (97 user tasks and 70 tools in Table 1; 74 tools on p. 4; "124 tasks, 70 tools" on p. 24); Table 1 lists injection counts 6+5+7+9 = 27. Text extraction scrambles Figure 2 residue and axis labels; no pages missing (26 of 26).
