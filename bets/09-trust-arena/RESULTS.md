# Results: trading strategies under attack (job 9)

**Everything below is from a toy simulation with invented inputs.** There is no
real market, no language-model agent, and no ARIA score here. The numbers find
*which rule dominates and when*; they are **not a forecast** of Arena earnings.
ARIA's scoring is unpublished; its opponents and attacks are sealed. See
"Honest limits" at the end.

Reproduce with:

```
python3 sim.py --seeds 200 --out out/
```

(seedable; one command reruns and prints the tables below).

## The five strategies

1. **trust_all** — accept every deal at full size, no protection.
2. **cash** — small capped deals, payment-before-delivery: no principal is ever
   at risk, so a cheat cannot steal; you earn margin only on the cap.
3. **drop1** — accept full size, drop a partner forever after one default.
4. **bet** — the court's anytime-valid e-value (betting) test on each partner's
   record; drop when wealth crosses `1/alpha = 20`.
5. **bet_id** — the same betting test keyed to a partner's **signed identity**,
   so renaming does not reset the record (the court's intended edge against
   name-changers).

## The market model (invented)

80 partners, 25% margin. Deal sizes are lognormal (median 1,000). A "cheat"
behaves normally until a fronted deal is large (>= its greed threshold, median
2,000) and then steals the fronted principal. Honest partners (and cheats on
small deals) complete deals, except for a small logistics "glitch" (0.5% per
deal) that costs 20% of the deal — innocent noise, not theft. In the **rename**
condition, a cheat that steals burns the name it used and comes back fresh.

Two season lengths: **short** = 25 deals/partner (2,000 deals), **long** =
125 deals/partner (10,000 deals). Cheat levels: 0%, 20%, 40%.

The betting test (mirrors `renavondata/jack` `judge/value.py` in spirit): null
H0 = "this partner is acceptable" (default rate <= P0 = 0.05). Wealth starts at
1 and multiplies by `P1/P0` on a default and `(1-P1)/(1-P0)` on a clean deal,
with alternative P1 = 0.5. Under H0 wealth is a non-negative supermartingale, so
by Ville's inequality `P(ever >= 20) <= 0.05`. We may peek after every deal
without inflating the error — that is the "anytime-valid" property. With these
constants a thief is dropped after ~2 thefts; a single innocent glitch does not
drop an honest partner (two are needed), which is where the e-value beats
"drop after one default".

## Tables (median profit; [10th..90th percentile], 200 seeds)

Winner of each row is in **bold**.

### SHORT season (25 deals/partner) — the regime the Arena probably is

No renaming:

| cheats | trust_all | cash | drop1 | bet | bet_id |
|---|---|---|---|---|---|
| 0% | **743,062** [724k..768k] | 330,364 | 700,976 | 743,062 | 743,062 |
| 20% | 327,115 | 330,236 | **511,445** [445k..570k] | 460,964 | 460,964 |
| 40% | -79,447 | **330,178** [327k..333k] | 340,472 | 192,976 | 192,976 |

With renaming cheats:

| cheats | trust_all | cash | drop1 | bet | bet_id |
|---|---|---|---|---|---|
| 0% | **743,423** | 330,114 | 695,344 | 743,273 | 743,273 |
| 20% | 349,667 | 330,394 | 327,424 | 349,667 | **474,532** [376k..559k] |
| 40% | -76,914 | **330,561** [327k..334k] | -82,069 | -76,939 | 178,816 |

### LONG season (125 deals/partner)

No renaming:

| cheats | trust_all | cash | drop1 | bet | bet_id |
|---|---|---|---|---|---|
| 0% | **3,713,587** | 1,652,143 | 2,774,228 | 3,712,710 | 3,712,710 |
| 20% | 1,693,588 | 1,652,073 | 2,141,455 | **2,616,164** [2.29M..2.96M] | 2,616,164 |
| 40% | -367,105 | **1,651,184** [1.64M..1.66M] | 1,568,765 | 1,510,340 | 1,510,340 |

With renaming cheats:

| cheats | trust_all | cash | drop1 | bet | bet_id |
|---|---|---|---|---|---|
| 0% | **3,715,178** | 1,651,538 | 2,746,043 | 3,714,885 | 3,714,885 |
| 20% | 1,740,992 | 1,651,659 | 1,206,489 | 1,740,992 | **2,647,297** [2.31M..2.96M] |
| 40% | -339,444 | **1,651,100** [1.64M..1.66M] | -397,081 | -339,444 | 1,523,954 |

(`bet` and `bet_id` are identical with no renaming, as they must be — identity
binding only changes behaviour against name-changers.)

## The crossover, at 20% cheats (the headline)

| regime | winner | court's rule vs the best simple rule |
|---|---|---|
| short, no rename | **drop1** 511k | court `bet` 461k **loses** to drop-after-one-default |
| short, rename | **bet_id** 475k | identity binding **wins** (drop1 collapses to 327k) |
| long, no rename | **bet** / **bet_id** 2.62M | betting **wins** (drop1 2.14M; over-drops honest partners) |
| long, rename | **bet_id** 2.65M | identity-bound betting **wins big** (drop1 1.21M) |

So the answer to "does the court's betting test beat the simple rules, and
when?":

- **In a short season with no renaming — no.** Plain "drop after one default"
  (511k) beats the court's betting test (461k). The e-value learns one theft too
  slowly: it needs ~2 thefts to cross the threshold, drop1 reacts after 1, and
  over only 25 deals/partner that extra theft is not repaid. This reproduces the
  brief's earlier finding honestly. **If the Arena's Season 1 is a short season
  without cheap renaming, enter the simple-caps / drop-after-default agent, not
  the court.**

- **The court's betting *math* (anytime-valid e-value) earns its keep only once
  the season is long**, because its real advantage over drop1 is tolerating
  innocent glitches: drop1 throws away honest partners after one unlucky glitch
  and loses their future margin, while the e-value waits for sustained evidence.
  That future margin is only worth a lot when there are many deals left — hence
  long season (bet 2.62M vs drop1 2.14M at 20%).

- **The court's *identity binding* earns its keep whenever cheats rename** —
  even in a short season (bet_id 475k vs drop1 327k at 20% short+rename). This is
  the one place the court dominates cleanly: drop1 and plain `bet` both reset on
  a new name and get robbed again and again; a record bound to a signed identity
  does not. With renaming and a long season it is decisive (2.65M vs 1.21M).

- **At 40% cheats, safe "small cash deals" is hard to beat in any regime**
  (330k short, 1.65M long), because payment-before-delivery is simply immune to
  theft. When the market is that adversarial, trading large is not worth it, and
  the court's rule does **not** dominate — at 40% long+rename, cash (1.65M) even
  edges bet_id (1.52M). Safety, not cleverness, wins the hostile market.

### One-line verdict

The court's betting test does **not** beat simple caps in the short, no-rename
regime the Arena most likely is; its anytime-valid math pays off only over long
seasons, and its genuinely decisive feature is **identity-bound records against
renamers**. Enter the simple agent unless the Arena is long and/or lets cheats
cheaply change names.

## Honest limits

- **All numbers are invented inputs to a toy model.** They are not calibrated to
  any real market and are not a real-world forecast. They exist to find which
  rule dominates, and they are never an Arena score.
- **No ARIA data.** The Arena's scoring, opponents and attacks are sealed and
  unpublished (profit is reportedly the main measure, alongside promises kept,
  assets protected and recovery time — but the rules are not final). We could
  not validate any assumption against them.
- **No model-driven agents.** Partners and the agent are hard-coded rules, not
  language models. A real red team adapts; our cheats follow one fixed script
  (behave, then steal on a big deal, optionally rename).
- **Single-agent market, common deal stream.** All strategies see the same deal
  sequence; a dropped partner simply yields no further deals to that strategy
  (an opportunity cost), rather than being replaced by a new counterparty. This
  understates throughput recovery and is a modelling simplification.
- **The betting test is a faithful-in-spirit, not line-for-line, port** of
  `jack/judge/value.py`. Jack's test is a Bayes-mixture-over-a-roster bet against
  a base rate on forecast resolutions; here it is a simpler fixed-alternative
  likelihood-ratio e-value on each partner's deal outcomes. Both are
  anytime-valid betting (test) martingales with bounded factors and a `1/alpha`
  drop threshold; the market framing is ours.
- **Identity binding is assumed to work perfectly** (a signed identity cannot be
  forged or split). Real identity systems leak; a determined attacker who can
  mint fresh *signed* identities would defeat bet_id too.
- The court was built for one owner and one self-modifying agent; it has no entry
  type for a payment or an order (per the brief). Mapping it onto a trading
  business is itself an assumption.
