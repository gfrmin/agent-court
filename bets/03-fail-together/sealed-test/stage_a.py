# Stage A (needs PyYAML): dump raw metadata.yaml/README.md of every Verified submission and the
# 500 job statements into build/*.json.  Reads only; run with an isolated interpreter (-I).
import json, os, subprocess, sys, glob, yaml
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
gitdir = os.path.join(root, 'src', 'exp.git')
blobs = {}
for line in open(os.path.join(root, 'src', 'meta_blobs.txt')):
    meta, path = line.rstrip('\n').split('\t'); oid = meta.split()[2]
    parts = path.split('/')
    if len(parts) != 4: continue
    blobs.setdefault(parts[2], {})[parts[-1]] = oid
out = {}
for name, d in sorted(blobs.items()):
    rec = {}
    for fn, oid in d.items():
        txt = subprocess.run(['git', '--git-dir', gitdir, 'cat-file', '-p', oid], capture_output=True).stdout.decode('utf-8', 'replace')
        if fn == 'metadata.yaml':
            rec['metadata_raw'] = txt
            try: rec['metadata'] = yaml.safe_load(txt)
            except Exception as e: rec['metadata'] = None; rec['metadata_error'] = str(e)
        else: rec['readme_raw'] = txt
    out[name] = rec
json.dump(out, open(os.path.join(here, 'meta_raw.json'), 'w'), default=str)
print('submissions with metadata', len(out))
# statements: (1) kimjune01/swebench-verified mirror (136 rows), (2) hyang0129/onlycodes yaml (500)
mirror = {}
for f in glob.glob(os.path.join(root, '..', '02', 'dl', 'mirror-repo', 'tasks', '*.json')):
    for r in json.load(open(f)): mirror[r['instance_id']] = r['problem_statement']
oc = {}
for f in sorted(glob.glob(os.path.join(root, 'src', 'dl_onlycodes', 'problems', 'swe', 'swebench-verified', '*.yaml'))):
    y = yaml.safe_load(open(f, encoding='utf-8'))
    oc[y['instance_id']] = {'repo': y['repo'], 'statement': y['problem_statement']}   # only id, repo, statement are read
json.dump({'mirror': mirror, 'onlycodes': oc}, open(os.path.join(here, 'statements_raw.json'), 'w'))
norm = lambda s: ' '.join(s.split())
same = sum(norm(mirror[k]) == norm(oc[k]['statement']) for k in mirror if k in oc)
print('mirror', len(mirror), 'onlycodes', len(oc), 'overlap', sum(k in oc for k in mirror), 'identical (whitespace-normalised)', same)
