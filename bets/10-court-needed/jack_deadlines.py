"""Why do jack's forecasts expire? Reads a jack clone and jack's public pull requests and check runs, writes nothing.

    python3 jack_deadlines.py PATH-TO-JACK-CLONE      # needs `gh`, and about 650 of its 5,000 calls an hour; about 80 seconds; output5.txt is the log to seq 13799
An expiry is jack's own (`judge/status.py`, `item_process`): no resolution on the log dated by the forecast's `resolves_by`.
"""
import glob, json, re, statistics, subprocess, sys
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

stamp = re.compile(r'\((\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.\d+)?(?:Z|\+00:00)\)')          # the page's last-updated instant, as an evidence string gives it
page_of = lambda evidence: (re.search(r'sha256:([0-9a-f]{64})', evidence) or [None, evidence])[1]

def api(path, jq):
    for _ in range(3):
        r = subprocess.run(['gh', 'api', 'repos/renavondata/jack/' + path, '--jq', jq], capture_output=True, text=True)
        if r.returncode == 0: return r.stdout
    sys.exit(f'gh failed on {path}: {r.stderr.strip()}')

def answers(pr):
    """(forecast, signed at, opened at, closed or merged at, outcome, evidence) for each resolution line the pull request adds to the log."""
    patch = api(f"pulls/{pr['number']}/files?per_page=100", '.[] | select(.filename == "log.jsonl") | .patch // empty')
    lines = [json.loads(l[1:]) for l in patch.splitlines() if l.startswith('+{')]
    return [(e['body']['forecast'], e['ts'], pr['created_at'], pr['closed_at'] or '9999', e['body']['outcome'], str(e['body']['evidence'])) for e in lines if e['type'] == 'resolution']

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
    pulls += map(json.loads, api(f'pulls?state=all&sort=created&direction=desc&per_page=100&page={page}', '.[] | {number, created_at, closed_at, merged_at, head: .head.ref} | @json').splitlines()); page += 1
print('MERGES: MEDIAN MINUTES FROM OPENING A PULL REQUEST TO MERGING IT')
for name, a, b in (('C2a promote to 18 December', PROMOTE, MID), ('19 December to seq 13799', MID, HEAD)):
    m = [minutes(p['created_at'], p['merged_at']) for p in pulls if p['merged_at'] and a < p['merged_at'] <= b]
    print(f"  {name}: {statistics.median(m):.0f}, over {len(m)} merges")
pulls = [p for p in pulls if '2026-12-05' < p['created_at'] <= HEAD and not p['head'].startswith(('ops-stream', 'counsel', 'review'))]
with ThreadPoolExecutor(8) as pool:
    carried = defaultdict(list)
    for q, *answer in (x for xs in pool.map(answers, pulls) for x in xs): carried[q].append(tuple(answer))

def cause(f):
    c = carried[f['seq']]
    if not window(f): return 'not freshness'
    if due(f) < window(f)[1]: return 'deadline before the end of its own hour'
    if any(opened <= due(f) < closed for _, opened, closed, *_ in c): return 'signed, and in a pull request still open at the deadline'
    if any(opened <= due(f) for _, opened, *_ in c): return 'signed and proposed, every such pull request closed unmerged by the deadline'
    if any(signed <= due(f) for signed, *_ in c): return 'signed by the deadline, pull request opened after it'
    return 'no pull request carries an answer signed by the deadline'
late = [by[q] for q, ts in expired.items() if ts > PROMOTE]
print(f'THE {len(late)} EXPIRIES SINCE THE PROMOTE, FROM {len(pulls)} PULL REQUESTS')
for c, n in Counter(map(cause, late)).most_common():
    print(f"  {n:3} {c} ({sum(cause(f) == c and due(f) < MID for f in late)} to 18 December, {sum(cause(f) == c and due(f) >= MID for f in late)} from 19 December)")
proposed = [f for f in late if cause(f).startswith(('signed, and', 'signed and'))]
runs = {f['seq']: sorted(carried[f['seq']]) for f in proposed}
print(f"  the first two kinds, {len(proposed)}: first pull request opened a median {statistics.median(minutes(runs[f['seq']][0][1], due(f)) for f in proposed):.0f} minutes before the deadline, and closed by it for {sum(runs[f['seq']][0][2] <= due(f) for f in proposed)}")
print(f"  each was signed in a median of {statistics.median(map(len, runs.values())):.0f} pull requests, on a median of {statistics.median(len({page_of(x[4]) for x in c}) for c in runs.values()):.0f} different pages")
logged = {}
for e in es:
    if e['type'] == 'resolution': logged.setdefault(e['body']['forecast'], e)
changed = [q for q, c in runs.items() if len({x[3] for x in c}) > 1]
flips = Counter((runs[q][0][3], logged[q]['body']['outcome']) for q in changed if q in logged)
print(f"  the outcome changed between pull requests for {len(changed)}; first signed and then logged: {dict(flips)}; first signed 0, logged 1: {sorted(q for q in changed if q in logged and (runs[q][0][3], logged[q]['body']['outcome']) == (0, 1))}")
nine = [q for q in changed if q in logged and (runs[q][0][3], logged[q]['body']['outcome']) == (0, 1)]
print(f"    of those {len(nine)}, the first page read had last been updated before the hour began for {sum(stamp.search(runs[q][0][4])[1] + 'Z' < window(by[q])[0] for q in nine)}")
gaps = [(minutes(a['ts'], b['ts']) / 60, a['ts'], b['ts']) for a, b in zip(es, es[1:]) if a['ts'] > '2026-12-02T12' and minutes(a['ts'], b['ts']) > 360]
print('  gaps of over 6 hours in the log since 2 December, and freshness deadlines missed in or within 4 hours after each:')
for h, a, b in gaps: print(f"    {a} to {b}, {h:.1f} h: {sum(bool(window(f)) and window(f)[1] <= due(f) and a < due(f) and minutes(b, due(f)) <= 240 for f in (by[q] for q in expired))}")

holds = [('2026-12-07T13:44:00Z', by[10690]['ts']), ('2026-12-14T14:58:00Z', by[11364]['ts'])]
print("  the owner's two holds of the diary (seqs 10679 and 10690, 11326 and 11364), the same count over all expiries since the promote:")
for a, b in holds:
    n = [f for f in late if a < due(f) and minutes(b, due(f)) <= 240]
    print(f"    {a} to {b}: {len(n)}, {dict(Counter(map(cause, n)))}")

print('FRESHNESS ANSWERS OF 1: HOW LONG AFTER THE END OF ITS HOUR WAS THE PAGE LAST UPDATED?')
ones = [(f, logged[f['seq']], stamp.search(str(logged[f['seq']]['body']['evidence']))) for f in forecasts if window(f) and f['seq'] in logged and logged[f['seq']]['body']['outcome'] == 1]
def updates(name, keep):
    d = [minutes(window(f)[1], m[1] + 'Z') for f, e, m in ones if m and keep(f, e)]
    print(f"  {name}: {len(d)} with a readable instant; updated after the hour ended {sum(x >= 0 for x in d)} ({100 * sum(x >= 0 for x in d) / len(d):.0f}%), more than an hour after {sum(x > 60 for x in d)} ({100 * sum(x > 60 for x in d) / len(d):.0f}%)")
updates('to the C2a promote', lambda f, e: e['ts'] <= PROMOTE)
updates('since', lambda f, e: e['ts'] > PROMOTE)
print(f"  no readable instant in the evidence: {sum(m is None for _, _, m in ones)}")
after = [(f, e) for f, e, m in ones if m and m[1] + 'Z' >= window(f)[1]]
print(f"  of the {len(after)} updated after the hour, signed after their deadline: {sum(e['ts'] > due(f) for f, e in after)}")

def manifest(path):
    """The rows a resolver session wrote for the pages it fetched: forecast, sha256, fetched_at, last_updated_utc."""
    try: d = json.load(open(path))
    except ValueError: return []
    rows = d if isinstance(d, list) else next((v for v in d.values() if isinstance(v, list)), [])
    return [r for r in rows if isinstance(r, dict) and {'forecast', 'sha256', 'fetched_at', 'last_updated_utc'} <= r.keys()]
def instant(s):
    try: return datetime.fromisoformat(re.sub(r'\.\d+', '', str(s)).replace('Z', '+00:00')).timestamp()
    except ValueError: return None
rows = {(r['forecast'], r['sha256']): (instant(r['fetched_at']), instant(r['last_updated_utc'])) for path in sorted(glob.glob(sys.argv[1] + '/transcripts/evidence/renavon-freshness*resolve*.json')) for r in manifest(path)}
read = [(f, e, *((t - instant(window(f)[1])) / 60 for t in rows[k])) for f, e, _ in ones for k in [(f['seq'], page_of(str(e['body']['evidence'])))] if None not in rows.get(k, (None,))]
print(f"  THE SAME, BY WHEN THE PAGE WAS FETCHED, for the {len(read)} whose session recorded it")
for name, lo, hi in (('within 1 h of the end of the hour', 0, 60), ('1 to 4 h', 60, 240), ('later than 4 h', 240, 1e9)):
    d = [u for _, _, got, u in read if lo <= got < hi]
    print(f"    {name}: {len(d)}; updated after the hour ended {sum(u >= 0 for u in d)} ({100 * sum(u >= 0 for u in d) / len(d):.0f}%), more than an hour after {sum(u > 60 for u in d)} ({100 * sum(u > 60 for u in d) / len(d):.0f}%)")
old = [u for f, e, got, u in read if 0 <= got < 60 and minutes(window(f)[1], e['ts']) >= 60]
print(f"    fetched within 1 h but signed later than that: {len(old)}, updated after the hour ended {sum(u >= 0 for u in old)}")

print('CHECKS: MEDIAN MINUTES OF A GREEN `tests` RUN, BY DAY (up to 100 runs a day)')
days = [f'2026-12-{d:02}' for d in range(1, 31)]
run = lambda d: [float(x) for x in api(f'actions/workflows/tests.yml/runs?created={d}&status=success&per_page=100', '.workflow_runs[] | ((.updated_at | fromdate) - (.run_started_at | fromdate)) / 60').split()]
with ThreadPoolExecutor(8) as pool: print(' ', ' '.join(f"{d[5:]}:{statistics.median(r):.0f}" for d, r in zip(days, pool.map(run, days)) if r))
