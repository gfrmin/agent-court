"""Why do jack's forecasts expire? Reads a jack clone and jack's public pull requests and check runs, writes nothing.

    python3 jack_deadlines.py PATH-TO-JACK-CLONE      # needs `gh`; about 80 seconds; output5.txt is the log to seq 13799
An expiry is jack's own (`judge/status.py`, `item_process`): no resolution on the log dated by the forecast's `resolves_by`.
"""
import json, statistics, subprocess, sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
from judge import status as S
FIXES, LAST = frozenset({5563, 10465}), 13799
es = [e for e in map(json.loads, open(sys.argv[1] + '/log.jsonl')) if e['seq'] <= LAST]
by = {e['seq']: e for e in es}
PROMOTE, MID, HEAD = by[10624]['ts'], '2026-12-19T00:00:00Z', es[-1]['ts']
at = lambda s: datetime.strptime(s, '%Y-%m-%dT%H:%M:%SZ')
minutes = lambda a, b: (at(b) - at(a)).total_seconds() / 60
due = lambda f: f['body']['resolves_by']
window = lambda f: (f['body'].get('args') or {}).get('window_utc') if (f['body'].get('args') or {}).get('stream') == 'freshness' else None

def api(path, jq):
    for _ in range(3):
        r = subprocess.run(['gh', 'api', 'repos/renavondata/jack/' + path, '--jq', jq], capture_output=True, text=True)
        if r.returncode == 0: return r.stdout
    sys.exit(f'gh failed on {path}: {r.stderr.strip()}')

def answers(pr):
    """(forecast, signed at, pull request opened at) for each resolution line the pull request adds to the log."""
    patch = api(f"pulls/{pr['number']}/files?per_page=100", '.[] | select(.filename == "log.jsonl") | .patch // empty')
    lines = [json.loads(l[1:]) for l in patch.splitlines() if l.startswith('+{')]
    return [(e['body']['forecast'], e['ts'], pr['created_at']) for e in lines if e['type'] == 'resolution']

items = S.item_process(es, S.c1b_window(es)[0], HEAD, FIXES)['items']
expired = {i['forecasts'][0]: i['ts'] for i in items if i['kind'] == 'expiry'}
forecasts = [e for e in es if e['type'] == 'forecast' and due(e) < HEAD]

print('FORECASTS DUE, AND EXPIRED')
for name, a, b in (('entered from 10 November, due by the C2a promote', '2026-11-10', PROMOTE), ('C2a promote to 18 December', PROMOTE, MID), ('19 December to seq 13799', MID, HEAD)):
    fs = [f for f in forecasts if (f['ts'] if a == '2026-11-10' else due(f)) > a and due(f) <= b]
    n = sum(f['seq'] in expired for f in fs)
    print(f"  {name}: {n} of {len(fs)}, {100 * n / len(fs):.0f}%")
day = defaultdict(Counter)
for f in forecasts:
    if due(f) > '2026-11-28': day[due(f)[5:10]].update(due=1, expired=int(f['seq'] in expired))
print('  by day, expired/due:', ' '.join(f"{d}:{c['expired']}/{c['due']}" for d, c in sorted(day.items())))

print('LIVENESS ITEMS SINCE THE PROMOTE')
for name, a, b in (('to 18 December', PROMOTE, MID), ('from 19 December', MID, HEAD)):
    part = [i for i in items if a < i['ts'] <= b]; good = [i for i in part if i['Y']]
    k = sum(len(i['forecasts']) for i in good) / len(good)
    print(f"  {name}: {len(part)} items, {len(good)} good, {sum(i['kind'] == 'expiry' for i in part)} expiries; {k:.1f} forecasts to a good item, so items pass p0 = 6/11 only if under {100 / (1 + k * 6 / 5):.0f}% of forecasts expire")

print('FRESHNESS: MINUTES FROM THE END OF THE HOUR TO THE RESOLUTION ON THE LOG (never answered counts as late)')
first = {}
for e in es:
    if e['type'] == 'resolution': first.setdefault(e['body']['forecast'], e['ts'])
fresh = [f for f in forecasts if window(f) and window(f)[1] <= due(f)]
print('  deadline, hours after the end of the hour:', dict(Counter(minutes(window(f)[1], due(f)) / 60 for f in fresh).most_common()))
for name, a, b in (('20 November to 2 December', '2026-11-20', '2026-12-03'), ('3 and 4 December', '2026-12-03', '2026-12-05'), ('5 to 18 December', '2026-12-05', '2026-12-19'), ('19 December on', '2026-12-19', '2027')):
    d = [minutes(window(f)[1], first[f['seq']]) if f['seq'] in first else float('inf') for f in fresh if a < window(f)[1] <= b]
    print(f"  {name}: {len(d)}, median {statistics.median(d):.0f}; later than", ', '.join(f"{h} h {100 * sum(x > 60 * h for x in d) / len(d):.0f}%" for h in (4, 6, 8, 12)))

pulls, page = [], 1
while not pulls or pulls[-1]['created_at'] > '2026-12-05':
    pulls += map(json.loads, api(f'pulls?state=all&sort=created&direction=desc&per_page=100&page={page}', '.[] | {number, created_at, head: .head.ref} | @json').splitlines()); page += 1
pulls = [p for p in pulls if '2026-12-05' < p['created_at'] <= HEAD and not p['head'].startswith(('ops-stream', 'counsel', 'review'))]
with ThreadPoolExecutor(8) as pool:
    carried = defaultdict(list)
    for q, signed, opened in (x for xs in pool.map(answers, pulls) for x in xs): carried[q].append((signed, opened))

def cause(f):
    c = carried[f['seq']]
    if not window(f): return 'not freshness'
    if due(f) < window(f)[1]: return 'deadline before the end of its own hour'
    if any(opened <= due(f) for _, opened in c): return 'signed, and its pull request open, by the deadline'
    if any(signed <= due(f) for signed, _ in c): return 'signed by the deadline, pull request opened after it'
    return 'nothing signed by the deadline'
late = [by[q] for q, ts in expired.items() if ts > PROMOTE]
print(f'THE {len(late)} EXPIRIES SINCE THE PROMOTE, FROM {len(pulls)} PULL REQUESTS')
for c, n in Counter(map(cause, late)).most_common():
    print(f"  {n:3} {c} ({sum(cause(f) == c and due(f) < MID for f in late)} to 18 December, {sum(cause(f) == c and due(f) >= MID for f in late)} from 19 December)")
queued = [f for f in late if cause(f).startswith('signed, and')]
print(f"  the first kind: first pull request open a median {statistics.median(minutes(min(o for _, o in carried[f['seq']]), due(f)) for f in queued):.0f} minutes before the deadline; the answer went into a median of {statistics.median(len(carried[f['seq']]) for f in queued):.0f} pull requests")
gaps = [(minutes(a['ts'], b['ts']) / 60, a['ts'], b['ts']) for a, b in zip(es, es[1:]) if a['ts'] > '2026-12-02T12' and minutes(a['ts'], b['ts']) > 360]
print('  gaps of over 6 hours in the log since 2 December, and freshness deadlines missed in or within 4 hours after each:')
for h, a, b in gaps: print(f"    {a} to {b}, {h:.1f} h: {sum(bool(window(f)) and window(f)[1] <= due(f) and a < due(f) and minutes(b, due(f)) <= 240 for f in (by[q] for q in expired))}")

print('CHECKS: MEDIAN MINUTES OF A GREEN `tests` RUN, BY DAY (up to 100 runs a day)')
days = [f'2026-12-{d:02}' for d in range(1, 31)]
run = lambda d: [float(x) for x in api(f'actions/workflows/tests.yml/runs?created={d}&status=success&per_page=100', '.workflow_runs[] | ((.updated_at | fromdate) - (.run_started_at | fromdate)) / 60').split()]
with ThreadPoolExecutor(8) as pool: print(' ', ' '.join(f"{d[5:]}:{statistics.median(r):.0f}" for d, r in zip(days, pool.map(run, days)) if r))
