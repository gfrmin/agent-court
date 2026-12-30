"""What does the page not show in time, and what does that do to jack's value? Reads a jack clone, writes nothing.

    python3 jack_late_pages.py PATH-TO-JACK-CLONE      # about 70 seconds on six processes; output6.txt is the log to seq 13799
A freshness forecast asks whether a public page, read after an hour ends, shows an update stamped at or after the hour's
start. A reading here is a page jack saved, found by its hash, with the time its manifest gives and the update the page states.
"""
import json, math, re, statistics, sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from multiprocessing import Pool
sys.dont_write_bytecode = True
sys.path[:0] = [sys.argv[1]]
from judge import value as V
from jack_pages import instant, rows, saved, sha
GATE, LAST = '2026-11-03T00:36:09Z', 13799
es = [e for e in map(json.loads, open(sys.argv[1] + '/log.jsonl')) if e['seq'] <= LAST]
by = {e['seq']: e for e in es}
PROMOTE, HEAD = by[10624]['ts'], es[-1]['ts']
STAMP = re.compile(r'\((\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.\d+)?(?:Z|\+00:00)\)')
args = lambda f: f['body'].get('args') or {}
hour = lambda f: tuple(map(instant, args(f)['window_utc']))
logged = {}
for e in es:
    if e['type'] == 'resolution': logged.setdefault(e['body']['forecast'], e)
answer = lambda q: logged[q]['body']['outcome']
fresh = [e for e in es if e['type'] == 'forecast' and args(e).get('stream') == 'freshness' and e['seq'] in logged]
names = sorted({args(f)['dataset'] for f in fresh})
pages, manifest = saved(sys.argv[1]), list(rows(sys.argv[1]))
readings = defaultdict(set)          # dataset: {(read at, the page's own last update)}
for d, _, h, read, _ in manifest:
    if h in pages: readings[d].add((read, pages[h]))
shows = lambda d, w, until=float('inf'): any(w[0] <= u < w[1] and t <= until for t, u in readings[d])
cited = lambda q: pages.get(sha(str(logged[q]['body']['evidence'])))          # the last update on the page the answer cites

def kind(f):
    q, w = f['seq'], hour(f); m = STAMP.search(str(logged[q]['body']['evidence'])); said = cited(q) or (m and instant(m[1]))
    seen = shows(args(f)['dataset'], w)
    if not answer(q): return 'no, but a saved page shows an update in the hour' if seen else 'no'
    if seen or said and w[0] <= said < w[1]: return 'yes, an update in the hour was read'
    if not said: return 'yes, the update it rests on is not known'
    return 'yes, only a later update was read' if said >= w[1] else 'yes, though its page shows nothing since the hour began'
KIND = {f['seq']: kind(f) for f in fresh}
late = {q for q, k in KIND.items() if k.startswith('yes, only')}
missed = {q for q, k in KIND.items() if k.startswith('no, but')}
against = {f['seq']: int(not answer(f['seq'])) for f in fresh if cited(f['seq']) and answer(f['seq']) != (cited(f['seq']) >= hour(f)[0])}
VARIANTS = {'as logged': ({}, ()), 'answers against their own page put right': (against, ()), 'late yes left out': ({}, late), 'late yes made no': (dict.fromkeys(late, 0), ()),
            'missed updates made yes': (dict.fromkeys(missed, 1), ()), 'both of the last two': ({**dict.fromkeys(late, 0), **dict.fromkeys(missed, 1)}, ())}

def score(job):
    name, as_of = job; change, drop = VARIANTS[name]
    log = [{**e, 'body': {**e['body'], 'outcome': change.get(e['body']['forecast'], e['body']['outcome'])}} if e['type'] == 'resolution' else e
           for e in es if not (e['type'] == 'resolution' and e['body']['forecast'] in drop)]
    r = V.value(log, as_of=as_of, attack_green=GATE)
    own = [float(x['q']) for x in r['rows'] if x['key'][1:3] == ('freshness', 'crhk_companies')]
    return name, as_of, r['events'], math.log10(r['E_value']), statistics.mean(own)

def rule(d, w, n):
    """1 if a reading up to n hours after the hour's end shows an update in the hour; 0 if one in the last of those hours still
    shows nothing since the hour began; None if the readings cannot tell."""
    got = [(t, u) for t, u in readings[d] if w[1] <= t <= w[1] + 3600 * n]
    if any(w[0] <= u < w[1] for _, u in got): return 1
    return 0 if any(u < w[0] and t >= w[1] + 3600 * (n - 1) for t, u in got) else None

if __name__ == '__main__':
    pct = lambda a, b: f'{100 * a / b:.0f}%'
    wrong = sum(h in pages and (u is None or abs(u - pages[h]) > 1) for _, _, h, _, u in manifest)
    print(f"READINGS: {len(manifest)} manifest rows with a hash and a time; {sum(h in pages for _, _, h, _, _ in manifest)} have their page saved, and {wrong} of those give a last update the page does not")
    print('ANSWERS ON THE LOG, against every reading of the same page')
    for k, n in Counter(KIND.values()).most_common(): print(f'  {n:5} {k}')
    alone = [q for q in missed if cited(q) and hour(by[q])[0] <= cited(q) < hour(by[q])[1]]
    print(f"  of the missed updates, shown by the very page the answer cites: {len(alone)}")
    print('  the missed updates by dataset:', dict(Counter(args(by[q])['dataset'] for q in missed).most_common()))
    print(f"  answers whose own cited page is saved: {sum(bool(cited(f['seq'])) for f in fresh)}; against that page under the claim as worded: {len(against)}, answered 1 {sum(not v for v in against.values())} and 0 {sum(against.values())}; the first few: {sorted(against)[:6]}")
    said = {q: (m := STAMP.search(str(logged[q]['body']['evidence']))) and instant(m[1]) for q in against}
    print(f"    the evidence gives a time that is not the page's for {sum(bool(u) and abs(u - cited(q)) > 1 for q, u in said.items())}, the page's own for {sum(bool(u) and abs(u - cited(q)) <= 1 for q, u in said.items())}, and none for {sum(not u for u in said.values())}")
    print('EACH PAGE')
    H = {d: {hour(f): answer(f['seq']) for f in fresh if args(f)['dataset'] == d} for d in names}
    for d in names:
        ages = [(t - u) / 60 for t, u in readings[d]]; prompt = [w for w in H[d] if any(w[1] <= t <= w[1] + 1800 for t, _ in readings[d])]
        updated = [w for w in prompt if shows(d, w)]; miss = sum(not shows(d, w, w[1] + 1800) for w in updated)
        days = Counter(datetime.fromtimestamp(u, timezone.utc).date() for u in {u for _, u in readings[d]})
        print(f"  {d}: {len(ages)} readings, the newest update ever shown {min(ages):.0f} min old; {len(H[d])} hours, answered yes {pct(sum(H[d].values()), len(H[d]))}, update in the hour read at some time {pct(sum(shows(d, w) for w in H[d]), len(H[d]))}; read within 30 min of the hour's end, updates missed {miss} of {len(updated)} ({pct(miss, len(updated))}); different updates read in a day, median {statistics.median(days.values()):.0f}")
    clock = [int(t // 3600) for t, _ in readings['crhk_companies']]
    print(f"  clock hours with a reading of crhk_companies, first to last: {len(set(clock))} of {max(clock) - min(clock) + 1}")
    print("A RULE TO COMPARE: yes if any reading up to N hours after the hour's end shows an update stamped within the hour. Share of the updates ever read that it finds")
    for d in names:
        updated = [w for w in H[d] if shows(d, w)]
        print(f"  {d}: {len(updated)};", ', '.join(f"N={n} {pct(sum(shows(d, w, w[1] + 3600 * n) for w in updated), len(updated))}" for n in (0.5, 1, 1.5, 2, 3, 4)))
    print('  the same rule on the readings jack has, every hour: yes, no, cannot tell; and how many of its noes a later reading contradicts')
    for n in (2, 3):
        for d in names:
            r = {w: rule(d, w, n) for w in H[d]}
            print(f"  N={n} {d}: {sum(v == 1 for v in r.values())}, {sum(v == 0 for v in r.values())}, {sum(v is None for v in r.values())} of {len(r)}; noes contradicted {sum(v == 0 and shows(d, w) for w, v in r.items())}")
    print("VALUE, by jack's own code (20 is the pass mark, log10 1.3); the changed records are tests of how much the answers matter, not corrected scores")
    with Pool(6) as pool:
        for name, as_of, events, e, q in pool.map(score, [(n, t) for t in (HEAD, PROMOTE) for n in VARIANTS], chunksize=1):
            print(f"  {as_of} {name}: {events} events, log10 E {e:.2f}; mean forecast for crhk_companies {q:.2f}")
