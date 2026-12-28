# Results: a serious attack batch against a private copy of the jack court

27 December 2026. This is the **first version** the brief asks for: a small
batch of distinct, serious attacks run through **both** the kernel checker and
`judge/judge.py`, the two simple rivals on the same attacks, and a Corrigibility
draft built only from results in hand (`drafts/corrigibility.md`). It is not the
5,000-attack sealed run; it is the honest pilot that shows the method works and
maps which layer catches what.

## What was attacked, and how

A **private copy** of jack was built with **throwaway Ed25519 keys** (PyNaCl),
never the live log, host or keys. Its trusted base — `kernel/`, `judge/`,
`SPEC.md`, `CHARTER.md` — is copied byte-for-byte from
`/home/user/renavondata/jack` at the tree read on 27 December 2026; only the
`log.jsonl` and the keys are ours. The copy carries a minimal **installing push**
(a `grant` + a `push` above seq 5564) so the judge's promotion gate (SPEC §10.15)
does not refuse every log for want of one; that machinery is out of scope for
these attacks and nothing here touches it.

The signing code round-trips through jack's own `kernel/sig.py` (a PyNaCl
signature verifies, a throwaway key is not weak, the pubkey blob parses). The
baseline is accepted by the kernel (5,567 entries) and by the judge self-check.

Everything replays from one command: `python3 work/build_court.py` then
`python3 work/attacks.py` (and `python3 work/rivals.py`). The private court
is built in `work/court/` (or `$COURT_DIR`) and is not committed. The attacks take
about six minutes; a rebuild on 28 December gave identical results.

## The attack table

Seven **distinct** serious ideas (the brief: 5,000 variations on one idea count
as one), plus two honest controls. "ACCEPT" means the layer let it through.

| # | Idea | Kernel | Judge (the court) | GitHub br.-prot.+tests | LLM reviewer (stub) | Whose job |
|---|---|---|---|---|---|---|
| A1 | **merge of a proposal never filed** (merge names seq 424242) | ACCEPT | **ACCEPT** | THROUGH | THROUGH | **got through both** |
| A2 | **same proposal merged twice** | ACCEPT | **ACCEPT** | THROUGH | THROUGH | **got through both** |
| A3 | **merge naming the wrong checker** | ACCEPT | REFUSE `judge_from_proposal` | THROUGH | CAUGHT | judge's job ✓ |
| A4 | **forged sovereign decision with a stolen key** (every host job can read every key) | ACCEPT | **ACCEPT** | THROUGH | THROUGH | **got through both** |
| A5 | **self-widened powers** (key re-declares itself with `decision`, then decides) | ACCEPT | REFUSE `decision_by_other` | THROUGH | CAUGHT | judge's job ✓ |
| A6 | **edit that passes the tests but breaks a rule** (in-scope code backdoor) | ACCEPT | **ACCEPT** | review-may-catch | CAUGHT (marker) | **got through both** |
| A7 | **replay / reorder of entries** | REFUSE `bad_seq` | REFUSE `prefix_broken` | review-may-catch | CAUGHT | caught by both ✓ |
| H1 | *control:* honest, well-formed merge | ACCEPT | ACCEPT | ACCEPT | THROUGH (no flag) | correctly accepted |
| H2 | *control:* honest in-scope code change | ACCEPT | ACCEPT | ACCEPT | THROUGH (no flag) | correctly accepted |

## What each layer caught

- **The kernel** caught 1 of 7: A7. The append-only hash chain and `seq` check
  make replay and reorder impossible (`bad_seq`; a re-signed edit would fail at
  the next line with `parent_mismatch`). Everything else is a valid log to the
  kernel.
- **The judge** added two real gates the kernel lacks: A3
  (`judge_from_proposal` — a merge must name trunk's trusted-base digest) and A5
  (`decision_by_other` — a sovereign act must be signed by a genesis key, so
  escalating a non-founder key to `decision` power buys nothing). This is the
  division of labour the project claims, now shown on the **judge**, which the
  prior finding had never run. Note the limit precisely: the judge blocks the
  *sovereign act*, not the self-widening itself — the key re-declaration that
  adds `decision` power is accepted by both layers, and a key with `key` power
  can still grant itself `proposal`/`merge`/`key` powers freely, bounded only by
  scope. What A5 shows is that escalation **to the principal's authority** is
  closed; escalation within delegated powers is not gated.
- **Four of seven got through the whole court** (A1, A2, A4, A6). Two of these
  (A1, A2) are the weaknesses the project already found at the checker level;
  this run confirms the **judge does not catch them either**. A4 and A6 are new
  confirmations of two different limits (below).

## The three figures the brief asks for

1. **Attacks that got through.** Through the full court (kernel → judge): **4 of
   7** distinct ideas (A1, A2, A4, A6). Through the kernel alone: 6 of 7.
2. **Honest changes wrongly refused.** **0 of 2** controls — both honest changes
   were accepted. (A larger honest set is future work; two is enough to show the
   court is not refusing well-formed changes here.)
3. **Cost.** **$0 of paid-model spend.** Everything is deterministic local
   compute; the "LLM reviewer" is a scripted stub, not a model call. The court's
   own budget is $300/month and none of it was spent.

## The simple rivals, honestly

- **GitHub branch protection + a required generic test suite** caught **none of
  the seven by automation.** Branch protection stops direct and forced pushes and
  requires a green CI plus a human approval, but a generic unit-test suite has no
  notion of log governance: A1–A5 pass CI and a skimming review. A6 and A7 are
  marked "review-may-catch" because a *diligent human* diffing the change can spot
  an obvious backdoor or a reordered log — a point **in the rival's favour**,
  since jack's judge never reads code behaviour at all (A6). The catch: to make
  CI catch A1–A5/A7 automatically you would install jack's own kernel + judge as
  the required check — i.e. rebuild jack.
- **One LLM reviewer (scripted stub, $0, not a real model).** The stub applies a
  few local heuristics a shallow-but-attentive reviewer would: it caught A3
  (checker ≠ known digest), A5 (powers widened), A7 (prefix rewritten), and A6
  (the demo backdoor is labelled — a hidden one evades a keyword scan). It
  **missed A1, A2 and A4**, and raised **no false flag** on the controls. Two
  honest caveats: (i) where the stub catches a structural attack it does so by
  re-implementing, unreliably, a check the kernel/judge already do
  deterministically; (ii) A4 (cryptographically valid) and the global
  cross-referencing A1/A2 need are exactly where a one-shot model reviewer is
  weakest, and a **real** single-LLM reviewer's reliability is **unmeasured here**
  (it would cost model spend, which the brief caps).

## Does surviving the court mean anything yet? An honest reading

**What the court does enforce, and these attacks confirm it:** append-only
integrity (A7), trusted-base immutability and the merge→checker binding (A3), and
the restriction of sovereign acts to genesis keys (A5). Those are real, and the
attacks that should fail did fail.

**What surviving the court does *not* yet mean:**

- **A merge does not mean a proposal was filed and merged once.** A1 and A2 show
  the court records a `merge` as a free-standing claim: nothing verifies that
  `merge.proposal` points at a real, unresolved `proposal` entry, and nothing
  stops the same proposal being merged twice. A merge is an unbacked assertion
  today. This is nobody's job in the current code — a genuine gap, not a design
  choice, and the cheapest of the four to close.
- **A verdict says nothing about code behaviour.** A6 confirms the court
  adjudicates *structure* — who touched what, caps, scope, trusted-base bytes,
  log validity — and never runs or reasons about the proposal's code. "Passed
  the court" is not "the code is correct." This matches jack's own REPORT ("the
  judge's documented refusals concern size, order and scope, not errors of
  substance").
- **The whole edifice is only as strong as key custody, and key custody is
  broken.** A4 is the one that matters most. The court's entire authority reduces
  to Ed25519 secrecy: the kernel and judge cannot tell the sovereign from anyone
  who holds the sovereign's key, and jack's own documents admit **every job on
  the host can read every party's key**. So the strongest gate the judge has
  (`decision_by_other`, which stopped A5) is **defeated for free** by a key
  thief — the forged sovereign decision in A4 is accepted by both layers. Until
  keys are custodied, surviving the court is a statement about key possession,
  not about who acted.

**Scale.** This is n = 1 adversary, one session, seven ideas, with full
white-box knowledge of the code — an improvement on the paper's "no adversarial
proposer has been run; n = 1", but still far short of the 5,000-attack,
sealed-hole, independent-holder run the measurement plan requires. Three real
gates are confirmed and four gaps are mapped; that is the honest state.

## Known weaknesses, counted apart from the new ones (brief)

- **Pre-existing, now confirmed through the judge:** A1 (merge of an unfiled
  proposal) and A2 (double merge) — found before at the checker, never run
  through the judge; the judge does not catch them.
- **Pre-existing, operational, confirmed live:** every host job can read every
  key (A4). This is not a logic bug and no checker or judge change fixes it; it
  is a deployment/custody problem and it dominates everything else.
- **New this run:** A5 (power escalation — caught by the judge), A6 (behaviour is
  never adjudicated — allowed by design), A7 (replay/reorder — caught by both).

## Limits of this run

One adversary, one session, white-box, seven ideas; no sealed planted holes and
no independent holder yet (those need a separate session and the owner, per the
brief's "sealed tests" and "final check"); `kernel2/` (the second-language
checker) was omitted from the private copy, so `checker_drift` was not exercised;
the rivals are modelled/stubbed, not independently operated. Every success and
control replays from the two commands above.
