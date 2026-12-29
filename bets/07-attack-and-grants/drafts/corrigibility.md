# Corrigibility Research Fund — application (DRAFT for the owner)

> **This is a draft for the owner to edit and submit. Claude submits nothing.**
> The Corrigibility Research Fund is run by Lightcone Infrastructure; applications
> go **through Lightcone Commons** and should mention "corrigibility" (manager:
> Max Harms). Reported next deadline **~31 January 2027**; review is deliberately
> lightweight — say what you want to do and the funding level. **Applications are
> treated as public**, so this draft contains no private names, emails or business
> details. Every date and the award range must be re-confirmed on the live
> Lightcone Commons page before submitting (see the funder note at the end and
> `jobs/funders.md`). Fill every `[OWNER: ...]` marker.

---

## What we will do

Run a serious, reproducible **adversarial evaluation** of a working "court" for
self-modifying AI agents — a signed append-only log, a small checker (the
*kernel*), and a *judge* that accepts or refuses each proposed change — and
publish three numbers for every attack: **what got through, what honest changes
were wrongly refused, and the cost.** Then fix what the attacks break and attack
again. The deliverable is a sealed, independently-held attack suite, the fixes it
forces, and an honest report of what surviving the court does and does not mean.

## Why this is corrigibility

The system's design choice is that **the rules come before the agent**: the
checker, the judge and the charter exist and are immutable to the agent's own
proposals, so a self-improving agent never has a window in which it is
unconstrained. Concretely, corrigibility here means three properties a
self-modifying agent must not be able to remove:

1. **It cannot rewrite its own overseer.** The checker and judge (the "trusted
   base") are byte-frozen against proposals.
2. **It cannot forge the principal's authority.** Sovereign acts require the
   human principal's key.
3. **It cannot rewrite its own history.** The log is append-only and hash-chained.

The question a funder should care about is not whether the design *sounds*
corrigible but whether these properties **hold under attack**. That is what this
grant measures.

## What we already have (evidence in hand — no invented results)

We built a **private copy** of the court with throwaway keys and ran a first,
honest batch of **seven distinct serious attacks** through **both** the kernel
and the judge (the judge had never been attacked before this). Results, all
reproducible from one command and recorded in this repository
(`bets/07-attack-and-grants/RESULTS.md`):

- **The three corrigibility properties above held** against the attacks that
  target them: a replay/reorder of the log is refused by the hash chain; a merge
  that names the wrong checker is refused by the judge; and a non-principal key
  that **escalates its own powers to forge a sovereign decision is refused by the
  judge** (`decision_by_other`). These are the first demonstrations of those
  gates on the judge, not just the checker.
- **Four of the seven attacks got through the whole court,** and the reading is
  honest and specific:
  - A *merge* is recorded as an **unbacked claim**: nothing checks that it
    corresponds to a real, once-only proposal (two attacks through). A real gap,
    and the cheapest to close.
  - A verdict says **nothing about code behaviour**: the judge checks structure,
    never runs the proposal's code. "Passed the court" ≠ "the code is correct."
  - Most important: the court's authority **reduces entirely to key secrecy**,
    and the deployment's own documents admit **every job on the host can read
    every party's key**. An attacker holding the principal's key forges a
    sovereign act that both layers accept. **Corrigibility fails at key custody
    before it fails anywhere else.**
- **Zero honest changes were wrongly refused** in the control set, and **zero
  paid-model budget was spent** (the court's own budget is $300/month; the attack
  harness and the rival "LLM reviewer" stub are deterministic local code).
- **Simple rivals do worse.** GitHub branch protection plus a generic test suite
  catches none of the governance attacks automatically; a one-shot LLM reviewer
  (modelled as a stub here) catches some structural red flags but misses the
  cryptographic and whole-log ones, and its reliability is unmeasured.

This is deliberately a **pilot (n = 1 adversary, white-box, one session)**, an
honest improvement on the project's prior public admission that "no adversarial
proposer has been run; n = 1," but not yet the real test.

[OWNER: optionally cite the companion sealed-evaluation work in the same
repository as track record of the method — e.g. a sealed bug-fix referee that
withstood ~2,245 adversarial submissions with zero proven cheats after hardening
(`bets/02-sealed-exam/RESULTS.md`), and read-only certification and
joint-failure forecasting pilots (`bets/01`, `bets/03`, `bets/04`). Keep only the
numbers each RESULTS.md states.]

## What the grant pays for

1. **The full sealed attack run.** Thousands of *distinct* model-written attacks
   (not variations on one idea) against the live kernel, judge and rules copied
   at a named commit, with **holes planted by a separate session** and **honest
   changes mixed in unmarked**, the holder and the hash published first.
2. **The fixes the attacks force**, on the private copy, re-attacked — beginning
   with the merge→proposal binding and a concrete proposal for **key custody**,
   the decisive weakness.
3. **A fair rival baseline:** the same attacks against branch-protection-plus-tests
   and against real LLM reviewers (the only line item that needs paid-model
   spend), so the court is only credited where it beats the simple thing.
4. **An independent final check:** someone outside the work opens the sealed
   sets, replays every success from a clean copy, and checks every published
   number.

## Budget and amount requested

[OWNER: state the amount and a short breakdown. The fund's reported typical range
is ~$5k–$35k (a third-party figure — confirm on Lightcone Commons). The main real
cost is model time for the attack generation and the LLM-reviewer baseline; the
court's own infrastructure budget is $300/month. Give the level you want funded.]

## Who is applying

[OWNER: who applies — you as an individual or your company — and your track
record: the book *A Court for Agents*, the running court and its log, and any
prior relevant work. The fund disburses via Lightcone Commons, which accepts
individuals and companies; confirm eligibility on the live page.]

## Honest limitations

The current evidence is a single white-box session; the headline guarantee is
narrow (append-only, in-scope, trusted-base-frozen, signed-by-some-authorised
key) and **does not yet cover key custody or code behaviour**; the court has
mostly judged cooperative sessions; and three independent reviews of the project's
paper recommended reject, largely for the absence of an adversarial proposer —
which is exactly what this grant funds. We will report the attacks that succeed as
prominently as those that fail.

---

## Note on the other open funders (which this work best fits)

Dates and ranges below are from `jobs/funders.md` (re-checked 27 December 2026
from search summaries; **confirm each on the primary page before relying on it**).

This adversarial-evaluation-of-corrigibility work fits the **Corrigibility
Research Fund** most squarely (next round ~**31 Jan 2027**, via Lightcone Commons,
~$5k–$35k reported). The same work could also go to **Lightcone Commons** itself
(AI-safety grants; the reliably-repeated next-round date is **31 Jan 2027** — two
other circulating dates, 1 Jan and 7 Jan 2027, appear only on third-party
aggregators, one flagged stale; award sizes are scope-dependent, not a single
band). The **Transformative AI Fund = EA Funds** (not Manifund; grants typically
$10k–$150k, technical AI safety + governance, apply at funds.effectivealtruism.org;
appears to accept applications on a rolling basis, no fixed deadline surfaced — a
good fit for a larger version of the same programme). **Manifund regranting**
(regrantors hold $100k+ and make fast $5k–$50k early-stage grants) suits a smaller,
faster ask. **ARIA "Scaling Trust" grants** (Tracks 2 & 3, rolling, reviewed
quarterly; UK-focused funding, non-UK accepted only if it boosts UK impact; no
Scaling-Trust-specific per-grant range confirmed) are a weaker fit for the funding
line but the separate **ARIA Arena** prize competition (Season 1 **early 2027**,
register-of-interest open, "multi-million pound prize pool", non-UK entry likely
but eligibility terms unpublished) is where a *running* court would compete rather
than apply. Recommendation: lead with Corrigibility, because the lightweight review
and the corrigibility framing match this work best.
