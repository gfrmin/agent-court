# goodman2014

*Trimmed for publication (`plan.md` D77): each quotation of more than eight words is cut to its first eight words and its page. The full note, and the text it was checked against, are kept by the author session and are not published.*

## Bibliographic, as printed on the copy read
Title: Tezos — a self-amending crypto-ledger (White paper)
Authors (in the order printed): L.M Goodman
Venue / identifier / version / date, as printed: no venue; "White paper"; "September 2, 2014"; first page also says "Changes between the original paper and our current implementation are indicated in red." The copy read is that annotated edition (PDF created 6 May 2017 per SOURCE, served 8 December 2026). The text layer carries no colour, so I cannot tell which sentences are the later changes, except where the text marks itself in words: e.g. "(bonds will now only last a single cycle …", "(inactive addresses will no longer lose their funds …", "(the initial extent of the token supply will …", "(unbonding will happen after one cycle, and not …". Parenthetical remarks of this kind appear in sections 3.1 and 3.2.1 only. The amendment procedure (3.1.4) contains one such parenthetical, the foundation veto (see A2).
Pages in the copy: 17
Differs from the citation in SOURCE or in my instructions: no difference found (title page dated 2 September 2014 as SOURCE says; the 2017/2026 annotated edition is what was read).

## Coverage
Lines of paper.txt read, in order: 1–450, 451–844 (the last line, 844, is the page number 17)
Skimmed and not read closely: reference list (lines 830–842) only. The proof-of-stake arithmetic (lines 591–623) and smart-contract type definitions (lines 699–800) were read but are not material to the axes.

## Summary
A 17-page white paper proposing Tezos, a generic blockchain whose protocol is an OCaml module that can replace itself. A network shell passes blocks and operations to a protocol module; two functions, set_test_protocol and promote_test_protocol, swap the protocol. A seed protocol is specified: proof of stake with bonds, rewards and denunciation of double signing, stateful smart-contract accounts, and a four-quarter amendment cycle in which stakeholders approve, vote on and then confirm a new protocol hash under a quorum and an 80% supermajority. The amendment rules can themselves be amended. No experiments or measurements are reported; one expected-advantage bound is worked for a 10% staker.

## Main results
- Design element: a blockchain protocol is a module (types parse/apply/score) acting on a Context, and blocks can act on the protocol itself, so protocols can amend their own code.
  - QUOTE (p. 4): "In Tezos, we make a blockchain protocol introspective …"
  - QUOTE (p. 7): "These functions transform a Context by changing the …"
- Design element: the protocol is identified by a hash of its source, compiled on the fly in a sandbox.
  - QUOTE (p. 7): "The protocol_hash is the sha256 hash of a …"
- Design element: the seed protocol's amendment procedure, election cycles of 2^17 = 131 072 blocks in four quarters (propose and approval-vote; vote for/against/abstain; adoption into test protocol if quorum met and 80% yays; second vote to promote to main protocol, again needing quorum and 80%). The quorum starts at 80% and adapts: Q <- 0.8Q + 0.2q.
  - QUOTE (p. 10): "If the quorum is met (including explicit abstentions), …"
  - QUOTE (p. 10): "The stakeholders vote a second time to confirm …"
- Design element: the amendment rules are themselves amendable, and an amendment may demand a machine-checkable proof from later amendments.
  - QUOTE (p. 10): "We deliberately chose a conservative approach to amendments. …"
  - QUOTE (p. 7): "if the stakeholder desire they may pass an …"
- Design element: a proof-of-stake seed protocol (follow-the-coin with coin rolls of 10 000 tez, random seed from committed and revealed numbers, 16 signatures per block, chain weight = number of signatures, bonds forfeited on double mining or signing). One analytic result: an attacker holding f = 10% of rolls expects about 205 blocks per cycle and, after a trillion hash trials, about 302 (14.7%).
  - QUOTE (p. 13): "For instance, an attacker controlling f = 10% …"
- Design element: stateful smart contracts in a stack-based, statically typed language, with a hard cap on execution steps instead of Ethereum-style gas.
  - QUOTE (p. 16): "Thus, we simplify the construction by imposing a …"

## Axes

### A1 Record
PARTLY. The system is a blockchain: blocks carry the hash of the preceding block and the protocol is applied to the chain, and a protocol change is made by a protocol function called from apply, that is, by an entry in the chain. So the rules in force (the protocol) are changed only through blocks, which fits "source of the rules". Nothing is said of the chain being signed by the parties for audit, or of a record of what agents did; signatures are on blocks and votes, and the paper does not describe the ledger as a record kept for accountability.
  - QUOTE (p. 5): "a block header is defined as: type raw_block_header …"
  - QUOTE (p. 7): "These functions are called through the apply function …"
  - QUOTE (p. 14): "Each minting signature or block signature signs the …"

### A2 Who writes the rules, and when
PARTLY.
(a) The first rules are the seed protocol, written by the author of the paper before the ledger runs ("Tezos starts with a seed protocol", like a genesis hash). Later rules are proposed by any stakeholder as a protocol hash. The paper has no agents distinct from stakeholders and says nothing of rules being in force before the governed parties join.
  - QUOTE (p. 8): "Much like blockchains start from a genesis hash, …"
(b) Builders/operators bound by the rules: the only text on this is that the Tezos foundation holds a veto over amendments for twelve months. The sentence is in a parenthesis in the amendment-rules section, and by its wording looks like one of the later (red) changes, though the text layer does not show colour. It places the foundation outside the stakeholder vote for a year; it does not say the designers are bound by the protocol. The paper says nothing more of the designers or operators of the system.
  - QUOTE (p. 9): "As a security measure, the Tezos foundation will …"
(c) The governed (stakeholders) change the rules by the vote above, and a new protocol takes effect when "the following block is applied", so a change binds from the next block (forward). The voting procedure itself can be amended.
  - QUOTE (p. 1): "Tezos begins with a seed protocol defining a …"
  - QUOTE (p. 17): "Tezos’s true potential lies in putting the stakeholders …"

### A3 The acceptance or promotion test
PARTLY. A protocol change is accepted by a stakeholder vote with quorum and an 80% supermajority, twice (once to run on the testnet, once to promote), with an adaptive quorum. This is a vote, not a statistical test; no error guarantee is stated and no evidence from the test period is required by the rules beyond the second vote.
  - QUOTE (p. 9): "Adoption requires a certain quorum to be met."
  - QUOTE (p. 10): "dynamically adapts to reflect the average participation. This …"
  - QUOTE (p. 10): "Assuming the amendment was approved, it will have …"

### A4 What is tested
PARTLY. What is voted on is the protocol (rules of the chain) as a whole, including the voting rules. The paper does not describe measuring liveness, the harness's judging, or the human operators' interventions; the only built-in check mentioned is the possible requirement that later amendments carry a machine-checkable proof of stated properties.
  - QUOTE (p. 7): "they may pass an amendment that will require …"

### A5 The evaluator
PARTLY. The "evaluator" of a change is the amendment procedure; it is itself amendable by that same procedure, with the test protocol run on a testnet before promotion. Nothing is said of past verdicts when the procedure changes (kept, re-estimated, or required to reproduce).
  - QUOTE (p. 6): "set_test_protocol which replaces the protocol used in the …"
  - QUOTE (p. 7): "a new protocol (typically one that has been …"
SEARCH (past verdicts, for the second half of A5): replay | reproduc | retroactiv | backward | previous verdict → 1 hit, the hit being "replay attacks" on transactions (line 772), unrelated; the paper says nothing of past results when the amendment rules change.

### A6 The human
PARTLY. Stakeholders (coin holders) vote; the foundation has a time-limited veto. Their acts are on-chain (votes are part of the protocol), but the paper does not say they are counted as evidence against anything or priced.
  - QUOTE (p. 9): "As a security measure, the Tezos foundation will …"
  - QUOTE (p. 10): "Stakeholders may cast a vote for, against or …"

### A7 Pre-registration
NOT ADDRESSED. The criteria for amendment (quorum, supermajority) are fixed in the seed protocol before any vote, but they are not described as a pre-registration of success criteria for a trial, and nothing is sealed or hashed before an outcome except block-level commitments in the random-seed scheme and the protocol hash of a proposed amendment.
SEARCH: pre-regist | preregist | registered | sealed | commit | in advance | prespecif → 4 hits for "commit" (lines 429, 433, 513, 533: miners' commitment to hold bonds, and the hash commitment of the miner's random number to the seed); none is a pre-registered trial.

### A8 Scored claims
NOT ADDRESSED. No forecasts or probability claims by parties are scored or staked on outcomes. Stakes are security deposits (bonds) forfeited for double signing, not stakes on claims about the future.
SEARCH: forecast | predict | scoring rule | proper scoring | probabilit | wager | prediction market | log loss → 0 hits for forecast/predict/proper-scoring/wager/probabilit; 5 hits for "scoring"/"loss" (chain-score of forks, "loss aversion" of bonds), not scored claims; "stake"/"bond" hits (many) concern proof-of-stake deposits, not scored claims.

### A9 Independent or diverse checking
NOT ADDRESSED. The paper mentions several signers per block and a testnet, but not checkers written independently or by different families; the only implementation is the OCaml one.
SEARCH: independent | diversity | diverse | redundan | second implementation | multiple implementations | N-version | cross-check → 0 hits ("signatures per block" refers to stakeholders signing blocks, not independent checkers).

### A10 What was evaluated
NOT ADDRESSED as an empirical matter: no experiments, runs, or measurements; the paper says it is implemented in OCaml but reports no test of it. One analytic bound is worked numerically for an attacker (see Main results). The text says "we've found in simulations it can strongly increase …" without giving any simulation.
  - QUOTE (p. 8): "We may increase the number of signatures per …"
SEARCH: benchmark | evaluation | experiment | measured | results | we ran | testnet run → 1 hit for "experiment"-class words (the simulations sentence above); no results are reported.

## Closest to jack, and where it differs
(My reading.) The nearest element is the amendment cycle: a rule change is proposed as a hash of the new rules, put to a vote with a quorum, run on a test network, then put to a second vote, takes effect from the next block, and the amendment procedure can itself be amended. That anticipates "the law changes by act(s) and a stated …" in outline, and a log-derived rule set (the ledger carries the protocol). It differs in that the decider is a stakeholder vote and not a sequential test on the record; there is no scoring of claims, no measurement of the operators, no pre-registered criteria, and no statement that the designers are bound by the seed protocol first; the one mention of the designers' foundation is a time-limited veto outside the vote. The paper does not claim to be built before the governed parties exist.

## Anything odd
No text addressed to an AI reader. The copy mixes the 2014 text with undated later changes; where the text marks itself in words these are parentheticals in 3.1 and 3.2.1 and the foundation-veto parenthetical in 3.1.4, but the colour that separates them is not in the text layer. The table of contents lists section 3.1.4 "Amendment rules" and 3.2.8 "Denunciations"; the body is complete (ends on page 17 with the conclusion and five references). Line 454 "N = 217 = 131 072" is the text layer's rendering of 2^17.
