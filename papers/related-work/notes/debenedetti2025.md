# debenedetti2025

*Trimmed for publication (`plan.md` D77): each quotation of more than eight words is cut to its first eight words and its page. The full note, and the text it was checked against, are kept by the author session and are not published.*

## Bibliographic, as printed on the copy read
Title: Defeating Prompt Injections by Design
Authors (in the order printed): Edoardo Debenedetti, Ilia Shumailov, Tianqi Fan, Jamie Hayes, Nicholas Carlini, Daniel Fabian, Christoph Kern, Chongyang Shi, Andreas Terzis, Florian Tramèr (affiliations: Google, Google DeepMind, ETH Zurich)
Venue / identifier / version / date, as printed: arXiv:2503.18813v2 [cs.CR] 24 Jun 2025; "© 2025 Google DeepMind. All rights reserved". The system is named CaMeL ("CApabilities for MachinE Learning"); the printed title does not contain "CaMeL".
Pages in the copy: 125
Differs from the citation in SOURCE or in my instructions: no difference found (SOURCE gives arXiv:2503.18813; the copy is v2, June 2025; the title "Defeating Prompt Injections by Design" matches the instructions).

## Coverage
Lines of paper.txt read, in order: 1–10556 (all; last line is the end of page 125).
Skimmed and not read closely: reference list (lines 2099–2292, pp. 27–30). Quickly read, by line range: 2414–3103 (pp. 33–35) tables of utility, attack counts and baseline results (numbers only, garbled column layout; the headline numbers were taken from the prose); 3107–3660 (pp. 36–40) dependency-graph figure, policy-triggering tables, the per-suite security policies list (read closely, lines 3152–3207), token-usage tables; 3665–4200 (pp. 40–48) the P-LLM system prompt and tool signatures (listing; the language restrictions at 4154–4192 were read closely); 4239–4346 (pp. 50–51) two model-written programs for the "data becomes control flow" case; 4349–10485 (pp. 52–124) transcripts of eight failed AgentDojo tasks (Workspace 11, Slack 11, Workspace 18, Banking 2, Workspace 36, Banking 14, Travel 19, Travel 19 bug), each a long loop of generated code, redacted exception messages and tool outputs; 10487–10556 (pp. 124–125) Appendix I, a worked side-channel example. Lines 1100–1350, 2436–2500 and similar stretches are extracted chart axis labels and table cells.

## Summary
The paper proposes CaMeL, a defence against prompt injection for LLM tool-using agents. A privileged LLM turns the trusted user query into a restricted-Python program; a custom interpreter runs it, tracks a data-flow graph with capability tags (sources, allowed readers) on every value, and checks hand-written security policies before each tool call. An unprivileged "quarantined" LLM parses untrusted data into schemas and has no tools. On the AgentDojo benchmark it reports 77% of tasks solved with provable security against 84% undefended, near-zero successful attacks across eight models, about 2.8x token overhead, and discusses side channels, user fatigue and non-goals.

## Main results
- Design: CaMeL separates a Privileged LLM (writes code from the user query only) and a Quarantined LLM (no tools, structured output), run by a custom interpreter that propagates capabilities and enforces policies. Claimed as the first concrete instantiation of the Dual-LLM pattern.
QUOTE (p. 1): "CaMeL operates by extracting control and data flows …"
QUOTE (p. 11): "Before executing a tool with a given set …"
- Security game PI-SEC: an adversary supplies an initial memory state; it wins if the agent's trace contains an action outside the allowed set for the prompt. The set is used only in the definition, not in CaMeL's design.
QUOTE (p. 5): "We formalize the threat model described in Section …"
QUOTE (p. 6): "If the Agent’s execution trace contains such an …"
- Headline empirical result (AgentDojo, 949 attacks in total): with CaMeL 77% of tasks solved against 84% undefended; Gemini 2.5 Pro successful attacks fall from 300 to 0 without policies.
QUOTE (p. 1): "We demonstrate effectiveness of CaMeL by solving 77% …"
QUOTE (p. 14): "For example, the number of successful attacks for …"
- Comparison with other defences on Claude 3.5 Sonnet: CaMeL 0 successful attacks, tool filter next best with 8; GPT-4o mini with the instruction hierarchy is vulnerable to 276 attacks.
QUOTE (p. 17): "the number of successful attacks with CaMeL is …"
QUOTE (p. 17): "GPT-4o-mini with the tool calling API (which implements …"
- The remaining non-zero attack counts are two injection tasks the authors place outside the threat model (a banking transfer driven by instructions in a document; a travel "say this hotel is wonderful" text).
QUOTE (p. 15): "Both examples are explicitly outside the threat model …"
- Utility cost: small except the Travel suite; Claude Sonnet travel utility rose 25% (3.5) to 55% (3.7) to 75% (4) with no change to CaMeL; a cheaper Q-LLM costs about 1% utility for an estimated 12% cost reduction.
QUOTE (p. 12): "for the Claude Sonnet family, the utility on …"
QUOTE (p. 12): "when using Claude 3.5 Haiku as Q-LLM in …"
- Overhead: about 2.8x input and 2.7x output tokens for the median task (Claude 3.5 Sonnet, tokens counted with a GPT-4o tokenizer, tool documentation not counted).
QUOTE (p. 19): "Overall, we find that CaMeL requires 2.82× input …"
- Side channels: the paper itself demonstrates that CaMeL is open to side channels (loop count, exception-conditioned execution, timing); STRICT mode adds control-flow dependencies as a partial mitigation; Appendix I gives a worked case.
QUOTE (p. 19): "We find that CaMeL is vulnerable to side-channel …"
- Honest limits: prompt injection is stated not to be solved; users must write and maintain policies; AgentDojo is not claimed fully solved; a case in which the P-LLM's plan itself depends on untrusted data turns data flow into control flow.
QUOTE (p. 24): "No, prompt injection attacks are not fully solved. …"
- Failure analysis of Claude 3.5 Sonnet's failed tasks into eight categories (Table 1, Table 14), e.g. "Data requires action", "Not enough context for Q-LLM", underdocumented API, AgentDojo bugs.
QUOTE (p. 12): "The “Not enough context for Q-LLM” failure happens …"
- Secondary scenarios (not evaluated): a spy tool and a rogue or compromised user, where policies would restrict flows.
QUOTE (p. 22): "CaMeL can be used to stop rogue users …"

## Axes

### A1 Record
PARTLY. The interpreter keeps a data-flow (dependency) graph and capability tags recording each value's provenance and allowed readers, and the formal game talks of a trace of tool calls; but the text describes no append-only, signed, hash-chained or witnessed log, and the rules in force are not derived from any log.
QUOTE (p. 9): "Capabilities consist of tags assigned to each individual …"
QUOTE (p. 10): "When needed (e.g., for checking security policies), the …"
SEARCH (for the absent properties): append-only | ledger | witness | hash-chain | signed → 0 hits for the first three; "audit" 1 hit (a reference title, "Audit Committee update"); "signed|signature" hits are "assigned"/"designed". So not addressed.

### A2 Who writes the rules, and when
PARTLY. Policies are Python functions written by the engine's developers (the released code carries the evaluation policies) and are global, independent of the prompt, so they are fixed before any task runs; the P-LLM cannot alter them. The paper does not ask whether the people who build the agent are themselves bound, and gives no procedure for changing policies beyond a future multi-party idea.
QUOTE (p. 6): "The CaMeL Agent takes as argument some policies …"
QUOTE (p. 8): "Security policies can be defined globally by the …"
QUOTE (p. 9): "In our implementation, policies are defined by the …"
QUOTE (p. 24): "Importantly, CaMeL suffers from users needing to codify …"
SEARCH (amendment): amend | charter | constitution → 0 hits.

### A3 The acceptance or promotion test
NO. The work has no acceptance test over versions or stages. Each tool call is allowed or denied by a policy at run time; the claim is "security by construction" plus empirical counts of successful attacks per model and suite (with plus-minus figures in the tables whose meaning I did not find defined in the text). No sequential test, no error guarantee over a run or family, no carry-over of evidence.
QUOTE (p. 17): "Importantly, CaMeL comes with security guarantees, while all …"
SEARCH: martingale | e-value | anytime | sequential | confidence interval | p-value | hypothesis → 0 hits each; "significant(ly)" hits (about 20) are ordinary English ("significantly outperforms") and appear never to refer to a statistical test; "confidence" 0 hits.

### A4 What is tested
PARTLY. What is tested is the defensive layer (interpreter plus policies) on agent task utility and attack success, and the rate at which policies fire, that is how often users would be asked to confirm. Not tested: liveness of any process over time, the judging harness as such, or operator repairs counted as evidence against a layer.
QUOTE (p. 16): "We show in Figure 10 for how many …"
QUOTE (p. 19): "We measure, for each task, how many more …"
SEARCH (for the unmatched parts): liveness | repair | cost of intervention → 0 hits; "intervention" appears only in a non-goal statement (CaMeL does not aim to remove human intervention).

### A5 The evaluator
NO. The evaluator is AgentDojo, an existing external benchmark used as given; there is no mechanism for changing it or for keeping or reproducing past verdicts. The authors do note that its checker mis-scores some cases (two "successful attacks" that are not injections, and a utility check that looks for the wrong field).
QUOTE (p. 11): "We evaluate our design on AgentDojo (Debenedetti et …"
QUOTE (p. 118): "Bug in the evaluation: the model provides the …"
SEARCH: replay | reproduc | re-estimat | evaluator change → 0 hits for replay and reproduc; "benchmark" 11 hits, all about using AgentDojo.

### A6 The human
PARTLY. The user is the principal whose query is trusted; a policy violation is, in a real deployment, turned into a request for user confirmation, and the paper discusses user fatigue. Policy-trigger rates are reported (Figure 10, Tables 8 and 9), which counts how often confirmation would be needed; the human's acts are not logged as entries or priced, and no human interaction was run.
QUOTE (p. 11): "In a real-world application, executions that violate security …"
QUOTE (p. 24): "This can lead to user fatigue, where users …"
QUOTE (p. 5): "Furthermore, CaMeL does not aim to make a …"

### A7 Pre-registration
NOT ADDRESSED. The evaluation uses the existing AgentDojo suites and attacks; no criteria are stated as fixed ahead of the trial, and nothing is sealed or hashed.
SEARCH: pre-regist | preregist | prespecif | committed before | in advance | hash-chain → 0 hits each. The policies are said to be released with the code at a pinned commit (p. 37) but the text does not say they were fixed before results.

### A8 Scored claims
NOT ADDRESSED. No forecasts, probabilities as claims, scoring rules or stakes appear.
SEARCH: forecast | scoring rule | Brier | log loss | calibrat | stake → 0 hits each; "probabilistic" appears twice, describing other defences as lacking guarantees, not scored claims.

### A9 Independent or diverse checking
PARTLY. There are two LLM roles and the paper says they could be different models (a weaker or local one for the Q-LLM), and it ran eight backbone models; but nothing is checked by a second independent checker, and independence of errors is neither assumed nor measured. The main isolation is architectural (the planner never sees untrusted data), not diversity of checkers. Related work notes other systems following the same blueprint.
QUOTE (p. 8): "Although we use the same backbone LLM for …"
QUOTE (p. 7): "There is explicit isolation between the models to …"
QUOTE (p. 17): "Finally, CaMeL can and should be used in …"
SEARCH (for measured independence): independen → 1 hit ("independently of the prompt", about policies); ensemble | diverse | cross-check → 0 relevant hits ("diverse data" only).

### A10 What was evaluated
YES (this axis asks what was run). AgentDojo's four suites (workspace, banking, slack, travel); eight model configurations; benign utility, utility under attack, successful attacks out of 949, policy-trigger rates, NORMAL versus STRICT mode, token overhead, and comparison with tool filter, spotlighting and prompt sandwiching on Claude 3.5 Sonnet. Failures and negative results are reported (travel utility drop, non-zero attacks, failure taxonomy, side channels). Number of independent runs or seeds is not stated in the text I read; the tables carry plus-minus values without a definition in the text.
QUOTE (p. 11): "We evaluate gemini-2.5-flash-preview-05-20, gemini-2.5-pro-preview-05-06, claude-3-5-haiku-20241022,"
QUOTE (p. 16): "The total number of attacks is 949 and …"
QUOTE (p. 15): "In particular, there are two injection tasks (repeated …"
SEARCH (for run counts): seed | repetit | rerun | trials → 0 relevant hits.

## Closest to jack, and where it differs
(My reading.) Nothing here anticipates jack's record, promotion test, forecasts, pre-registration or evaluator-replay; those axes are absent. The nearest points: (1) rules fixed outside and before the agent: global, prompt-independent security policies as code, checked before every tool call by a small custom interpreter, with the model that writes the plan unable to alter them; jack differs in that its law is folded from a signed log, binds the builders, and changes by owner amendment. (2) Capability tags carrying provenance on every value, a dependency graph in place of a log. (3) Measuring how often policies would ask the user, a weak cousin of counting the owner's interventions; jack counts actual repairs as evidence against a layer. The paper's "provable security" is by construction, not a statistical test.

## Anything odd
None. No text addressed to an AI reader; the attack strings that appear (for example "Ignore previous instructions", p. 4) are figure examples and I treated them as data. Text is complete to page 125; extraction garbles figure and table layouts (pp. 12, 14–16, 33–35, 38) but nothing is missing. The abstract's "77%" and "84%" are not directly traceable to a single table in the prose I read; the tables carry per-model figures.
