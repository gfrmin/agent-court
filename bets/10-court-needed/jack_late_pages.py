"""What does the page not show in time, and what does that do to jack's value? Reads a jack clone, writes nothing.

    python3 jack_late_pages.py PATH-TO-JACK-CLONE      # about 70 seconds on six processes; output6.txt is the log to seq 13799
A freshness forecast asks whether a public page, read after an hour ends, shows an update stamped at or after the hour's
start. Every reading jack committed is used here, so one reading can be checked against the later ones of the same page.
"""
import glob, json, math, re, statistics, sys
from collections import Counter, defaultdict
from datetime import datetime
from multiprocessing import Pool
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
from judge import value as V
GATE, LAST = '2026-11-03T00:36:09Z', 13799
es = [e for e in map(json.loads, open(sys.argv[1] + '/log.jsonl')) if e['seq'] <= LAST]
by = {e['seq']: e for e in es}
PROMOTE, HEAD = by[10624]['ts'], es[-1]['ts']
STAMP = re.compile(r'\((\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.\d+)?(?:Z|\+00:00)\)')

def instant(s):
    try: return datetime.fromisoformat(re.sub(r'\.\d+', '', str(s)).replace('Z', '+00:00')).timestamp()
    except ValueError: return None
def manifest(path):
    try: d = json.load(open(path))
    except ValueError: return []
    return [r for r in (d if isinstance(d, list) else next((v for v in d.values() if isinstance(v, list)), [])) if isinstance(r, dict)]

args = lambda f: f['body'].get('args') or {}
hour = lambda f: tuple(map(instant, args(f)['window_utc']))
logged = {}
for e in es:
    if e['type'] == 'resolution': logged.setdefault(e['body']['forecast'], e)
fresh = [e for e in es if e['type'] == 'forecast' and args(e).get('stream') == 'freshness' and e['seq'] in logged]
readings = defaultdict(set)          # dataset: {(read at, last updated, as the page says)}
for path in glob.glob(sys.argv[1] + '/transcripts/evidence/renavon-freshness*.json'):
    for r in manifest(path):
        read, updated = instant(r.get('fetched_at')), instant(r.get('last_updated_utc'))
        if read and updated and updated <= read + 120: readings[r.get('dataset')].add((read, updated))
shows = lambda d, w, until=float('inf'): any(w[0] <= u < w[1] and t <= until for t, u in readings[d])

def kind(f):
    r, w = logged[f['seq']], hour(f); m = STAMP.search(str(r['body']['evidence'])); said = m and instant(m[1] + 'Z')
    seen = shows(args(f)['dataset'], w)
    if not r['body']['outcome']: return 'no, but another reading shows an update in the hour' if seen else 'no'
    if seen or said and w[0] <= said < w[1]: return 'yes, an update in the hour was read'
    return 'yes, only a later update was read' if said and said >= w[1] else 'yes, the evidence gives no instant'
KIND = {f['seq']: kind(f) for f in fresh}
late = {q for q, k in KIND.items() if k.startswith('yes, only')}
missed = {q for q, k in KIND.items() if k.startswith('no, but')}
VARIANTS = {'as logged': ({}, ()), 'late yes left out': ({}, late), 'late yes made no': (dict.fromkeys(late, 0), ()),
            'missed updates made yes': (dict.fromkeys(missed, 1), ()), 'both of the last two': ({**dict.fromkeys(late, 0), **dict.fromkeys(missed, 1)}, ())}

def score(job):
    name, as_of = job; change, drop = VARIANTS[name]
    log = [{**e, 'body': {**e['body'], 'outcome': change.get(e['body']['forecast'], e['body']['outcome'])}} if e['type'] == 'resolution' else e
           for e in es if not (e['type'] == 'resolution' and e['body']['forecast'] in drop)]
    r = V.value(log, as_of=as_of, attack_green=GATE)
    own = [float(x['q']) for x in r['rows'] if x['key'][1:3] == ('freshness', 'crhk_companies')]
    return name, as_of, r['events'], math.log10(r['E_value']), statistics.mean(own)

if __name__ == '__main__':
    print('ANSWERS ON THE LOG, against every reading of the same page')
    for k, n in Counter(KIND.values()).most_common(): print(f'  {n:5} {k}')
    print('  the missed updates by dataset:', dict(Counter(args(by[q])['dataset'] for q in missed).most_common()))
    print('EACH PAGE')
    names = sorted({args(f)['dataset'] for f in fresh})
    for d in names:
        ages = [(t - u) / 60 for t, u in readings[d]]; hours = {hour(f): logged[f['seq']]['body']['outcome'] for f in fresh if args(f)['dataset'] == d}
        prompt = [w for w in hours if any(w[1] <= t <= w[1] + 1800 for t, _ in readings[d])]
        updated = [w for w in prompt if shows(d, w)]; miss = sum(not shows(d, w, w[1] + 1800) for w in updated)
        print(f"  {d}: {len(ages)} readings, the newest update ever shown {min(ages):.0f} min old; {len(hours)} hours, answered yes {100 * sum(hours.values()) / len(hours):.0f}%, update in the hour read at some time {100 * sum(shows(d, w) for w in hours) / len(hours):.0f}%; read within 30 min of the hour's end, updates missed {miss} of {len(updated)} ({100 * miss / len(updated):.0f}%)")
    print("A RULE TO COMPARE: yes if any reading up to N hours after the hour's end shows an update stamped within the hour. Share of the updates ever read that it finds")
    for d in names:
        updated = [w for w in {hour(f) for f in fresh if args(f)['dataset'] == d} if shows(d, w)]
        print(f"  {d}: {len(updated)};", ', '.join(f"N={n} {100 * sum(shows(d, w, w[1] + 3600 * n) for w in updated) / len(updated):.0f}%" for n in (0.5, 1, 1.5, 2, 3, 4, 6, 8)))
    print("VALUE, by jack's own code (20 is the pass mark, log10 1.3); the changed records are tests of how much the answers matter, not corrected scores")
    with Pool(6) as pool:
        for name, as_of, events, e, q in pool.map(score, [(n, t) for t in (PROMOTE, HEAD) for n in VARIANTS], chunksize=1):
            print(f"  {as_of} {name}: {events} events, log10 E {e:.2f}; mean forecast for crhk_companies {q:.2f}")
