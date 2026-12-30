"""How far does jack's carried evidence (CHARTER A4.1) reach past a promotion? Reads a jack clone, writes nothing.

    python3 jack_carry.py PATH-TO-JACK-CLONE      # about a minute; output4.txt is the log to seq 13773
Uses jack's own item_process, score_items, value and stake. The attack gate and the registered fix (5563) are the
ones that reproduce the figures of the C2a promote (agent-court data/recompute-20261206.md).
"""
import json, random, sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
from judge import status as S, value as V
GATE, FIXES = '2026-11-03T00:36:09Z', frozenset({5563, 10465})
es = [json.loads(l) for l in open(sys.argv[1] + '/log.jsonl')]
es = [e for e in es if e['seq'] <= 13773]
ts = {e['seq']: e['ts'] for e in es}
PROMOTE, HEAD = ts[10624], es[-1]['ts']

def live(as_of, after=0):
    items = S.item_process([e for e in es if e['ts'] <= as_of], S.c1b_window(es)[0], as_of, FIXES)['items']
    return S.score_items(i for i in items if i['ts'] > GATE and i['seq'] > after)

def fresh_value(rows):
    E, prior, first = 1.0, [], None
    for n, r in enumerate(rows, 1):
        E *= 1 + V.stake(prior) * r['D_over_B']; prior.append(r['D_over_B'])
        if E >= 20 and first is None: first = (n, ts[r['resolution_seq']])
    return E, first

p, h = live(PROMOTE), live(HEAD)
good = lambda r: f"{sum(i['Y'] for i in r['items'])} of {len(r['items'])} items good"
print(f"LIVENESS at the C2a promote {PROMOTE}: E {float(p['E']):.4g}, {good(p)}")
print(f"  at seq 13773 {HEAD}: E {float(h['E']):.4g}, {good(h)}")
after = [i for i in h['items'] if i['seq'] > 10624]
k = next(n for n, i in enumerate(after) if i['E'] < 20)
print(f"  carried book first below 20 at {after[k]['ts']}, item {k + 1} after the promote; good until then {sum(i['Y'] for i in after[:k + 1])} of {k + 1}")
f = S.score_items(dict(seq=i['seq'], ts=i['ts'], Y=i['Y']) for i in after)
print(f"  fresh book from the promote: highest E {float(max(i['E'] for i in f['items'])):.4g}, {good(f)}")
for name, part in (('first %d' % (k + 1), after[:k + 1]), ('all %d' % len(after), after)):
    bad = [i for i in part if not i['Y']]; ex = [i for i in bad if i['kind'] == 'expiry']
    print(f"  bad items, {name}: {len(bad)}; expired {len(ex)}, of which also marked by a sovereign repair {sum(bool(i['repairs']) for i in ex)}; not expired {len(bad) - len(ex)}")
clean = [dict(seq=i['seq'], ts=i['ts'], Y=int(i['Y'] or i['seq'] > 10624 and i['kind'] == 'batch' and bool(i['repairs']))) for i in h['items']]
print(f"  repairs after the promote ignored: carried book ends at {float(S.score_items(iter(clean))['E']):.4g}; "
      f"fresh book highest {float(max(i['E'] for i in S.score_items(i for i in clean if i['seq'] > 10624)['items'])):.4g}")
starts = []
for j in range(len(after)):
    r = S.score_items(dict(seq=i['seq'], ts=i['ts'], Y=i['Y']) for i in after[j:])
    c = next((n + 1 for n, i in enumerate(r['items']) if i['E'] >= 20), None)
    if c: starts.append((after[j]['ts'], c, float(r['E'])))
print(f"  fresh book opened at each later item: {len(starts)} of {len(after)} starts reach 20; first start {starts[0][0]}, fewest items {min(c for _, c, _ in starts)}; still at 20 or more at the end {sum(e >= 20 for *_, e in starts)}, below 1 {sum(e < 1 for *_, e in starts)}")
late = [i for i in after if i['ts'] >= starts[0][0]]
print(f"  items from that first start on: {sum(i['Y'] for i in late)} of {len(late)} good, {sum(i['Y'] for i in late) / len(late):.1%}, against p0 {float(S.P0):.1%}")
last = max(n for n, i in enumerate(h['items']) if i['stake'] > 0)
g, n = sum(i['Y'] for i in h['items']), len(h['items'])
print(f"  carried book's last bet above zero {h['items'][last]['ts']}; good items in a row before it bets again {next(k for k in range(10 ** 4) if S.Fraction(g + k + 1, n + k + 2) > S.P0)}")
w = live(PROMOTE, 10555); print(f"  fresh book on the third window alone: E {float(w['E']):.4g}, {good(w)}")
rp, rh = (V.value(es, as_of=t, attack_green=GATE) for t in (PROMOTE, HEAD))
print(f"VALUE at the promote: E {rp['E_value']:.3g} over {rp['events']} events; at seq 13773: {rh['E_value']:.3g} over {rh['events']}")
w = [r for r in rp['rows'] if r['cutoff'] > ts[10555]]
print(f"  fresh book on the third window alone: E {fresh_value(w)[0]:.4g} over {len(w)} events")
for name, seq in (('C2a opening', 367), ('C2a-prime opening', 5564), ('C2a-3 opening', 10555), ('C2a promote', 10624)):
    print(f"  fresh book from {name} {ts[seq]}: first at 20 or more after (event, resolved at) {fresh_value([r for r in rh['rows'] if r['cutoff'] > ts[seq]])[1]}")
D = [r['D_over_B'] for r in rp['rows']]; s, q, n, E, g, k = sum(D), sum(x * x for x in D), len(D), rp['E_value'], random.Random(1), 0
while E >= 20:
    lam = min(max(0, s / (2 + q)), 1 - 1 / (n + 2)); d = -g.choice(D); E *= 1 + lam * d; s += d; q += d * d; n += 1; k += 1
print(f"  invented decline: if every event after the promote were a past one with its sign flipped, below 20 after {k} events")
