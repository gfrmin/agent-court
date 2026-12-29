# Stage B: build public/ and sealed/ from the local SWE-bench/experiments checkout + build/*.json.
import json, os, re, hashlib, secrets, numpy as np
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
D = os.path.join(root, '..', '..', 'trials', 'evals', 'data', 'repo', 'evaluation', 'verified')
meta = json.load(open(os.path.join(here, 'meta_raw.json')))
st = json.load(open(os.path.join(here, 'statements_raw.json')))
job_ids = sorted(st['onlycodes']); assert len(job_ids) == 500
jx = {j: i for i, j in enumerate(job_ids)}
KNOWN_SEED = 2026122703          # public: fixes which 300 jobs are known
CUT_DATE = '20250803'            # old: folder date <= CUT_DATE (nearest date boundary to two thirds)

# ---- results -------------------------------------------------------------------------------
names, rows, src = [], [], []
for s in sorted(os.listdir(D)):
    rj = os.path.join(D, s, 'results', 'results.json'); pj = os.path.join(D, s, 'per_instance_details.json')
    if os.path.exists(rj): res = set(json.load(open(rj))['resolved']); so = 'results.json'
    elif os.path.exists(pj): res = {k for k, v in json.load(open(pj)).items() if v.get('resolved')}; so = 'per_instance_details.json'
    else: continue
    assert res <= set(job_ids), s
    r = np.zeros(500, np.int8); r[[jx[t] for t in res]] = 1
    names.append(s); rows.append(r); src.append(so)
M = np.array(rows); names = np.array(names); dates = np.array([n[:8] for n in names])
order = np.lexsort((names, dates)); M, names, dates = M[order], names[order], dates[order]; src = [src[i] for i in order]
old = dates <= CUT_DATE; new = ~old
rng = np.random.default_rng(KNOWN_SEED)
known_idx = np.sort(rng.choice(500, 300, replace=False)); unseen_idx = np.setdiff1d(np.arange(500), known_idx)
known_ids = [job_ids[i] for i in known_idx]; unseen_ids = [job_ids[i] for i in unseen_idx]

# ---- model extraction ----------------------------------------------------------------------
PAT = [  # (regex on normalised text, canonical model, maker)
 (r'claude-?3-?5-?sonnet', 'claude-3-5-sonnet', 'Anthropic'), (r'claude-?3-?7-?sonnet', 'claude-3-7-sonnet', 'Anthropic'),
 (r'claude-?3-?5-?haiku', 'claude-3-5-haiku', 'Anthropic'), (r'claude-?3-?haiku', 'claude-3-haiku', 'Anthropic'),
 (r'claude-?3-?opus', 'claude-3-opus', 'Anthropic'),
 (r'claude-?(4-?6-?opus|opus-?4-?6)', 'claude-opus-4-6', 'Anthropic'), (r'claude-?(4-?5-?opus|opus-?4-?5)', 'claude-opus-4-5', 'Anthropic'),
 (r'claude-?(4-?5-?sonnet|sonnet-?4-?5)', 'claude-sonnet-4-5', 'Anthropic'), (r'claude-?(4-?5-?haiku|haiku-?4-?5)', 'claude-haiku-4-5', 'Anthropic'),
 (r'claude-?(4-?1-?opus|opus-?4-?1)', 'claude-opus-4-1', 'Anthropic'),
 (r'claude-?(4-?sonnet|sonnet-?4)', 'claude-sonnet-4', 'Anthropic'), (r'claude-?(4-?opus|opus-?4)', 'claude-opus-4', 'Anthropic'),
 (r'claude-?3-?7', 'claude-3-7-sonnet', 'Anthropic'), (r'claude-?2', 'claude-2', 'Anthropic'),
 (r'gpt-?5-?2(?!\d)', 'gpt-5-2', 'OpenAI'), (r'gpt-?5-?1-codex', 'gpt-5-1-codex', 'OpenAI'), (r'gpt-?5-?1(?!\d)', 'gpt-5-1', 'OpenAI'),
 (r'gpt-?5-mini', 'gpt-5-mini', 'OpenAI'), (r'gpt-?5-nano', 'gpt-5-nano', 'OpenAI'), (r'gpt-?5', 'gpt-5', 'OpenAI'),
 (r'gpt-?4-1(?!\d)', 'gpt-4-1', 'OpenAI'), (r'gpt-?4o-mini', 'gpt-4o-mini', 'OpenAI'),
 (r'gpt-?4o-2024-05-13', 'gpt-4o-2024-05-13', 'OpenAI'), (r'gpt-?4o-2024-08-06', 'gpt-4o-2024-08-06', 'OpenAI'),
 (r'gpt-?4o-2024-11-20', 'gpt-4o-2024-11-20', 'OpenAI'), (r'gpt-?4o', 'gpt-4o', 'OpenAI'),
 (r'gpt-?4-1106', 'gpt-4-1106-preview', 'OpenAI'), (r'gpt-?4-turbo', 'gpt-4-turbo', 'OpenAI'), (r'gpt-?4-0125', 'gpt-4-0125-preview', 'OpenAI'),
 (r'gpt-?3-?5', 'gpt-3-5', 'OpenAI'), (r'gpt-oss-120b', 'gpt-oss-120b', 'OpenAI'), (r'(?<![a-z0-9])gpt-?4(?![a-z0-9])', 'gpt-4', 'OpenAI'),
 (r'(?<![a-z0-9])o1-preview', 'o1-preview', 'OpenAI'), (r'(?<![a-z0-9])o1-mini', 'o1-mini', 'OpenAI'), (r'(?<![a-z0-9])o1(?![a-z0-9])', 'o1', 'OpenAI'),
 (r'(?<![a-z0-9])o3-mini', 'o3-mini', 'OpenAI'), (r'(?<![a-z0-9])o3(?![a-z0-9])', 'o3', 'OpenAI'), (r'(?<![a-z0-9])o4-mini', 'o4-mini', 'OpenAI'),
 (r'gemini-3-5-flash', 'gemini-3-5-flash', 'Google'), (r'gemini-3-pro', 'gemini-3-pro', 'Google'), (r'gemini-3-flash', 'gemini-3-flash', 'Google'),
 (r'gemini-2-5-pro', 'gemini-2-5-pro', 'Google'), (r'gemini-2-5-flash', 'gemini-2-5-flash', 'Google'), (r'gemini-2-0-flash', 'gemini-2-0-flash', 'Google'),
 (r'lingma-swe-gpt-72b', 'lingma-swe-gpt-72b', 'Alibaba'), (r'lingma-swe-gpt-7b', 'lingma-swe-gpt-7b', 'Alibaba'),
 (r'swe-agent-lm-32b', 'swe-agent-lm-32b', 'SWE-agent (Qwen fine-tune)'),
 (r'qwen3-coder-480b', 'qwen3-coder-480b', 'Alibaba'), (r'qwen3-coder-30b', 'qwen3-coder-30b', 'Alibaba'),
 (r'qwen-?2-5-coder-32b', 'qwen2-5-coder-32b', 'Alibaba'), (r'qwen-?2-5-72b', 'qwen2-5-72b', 'Alibaba'), (r'qwen-?2-5', 'qwen2-5', 'Alibaba'),
 (r'deepseek-v3-2-reasoner', 'deepseek-v3-2-reasoner', 'DeepSeek'), (r'deepseek-v3-2', 'deepseek-v3-2', 'DeepSeek'),
 (r'deepseek-v3', 'deepseek-v3', 'DeepSeek'), (r'deepseek-r1', 'deepseek-r1', 'DeepSeek'),
 (r'kimi-k2-5', 'kimi-k2-5', 'Moonshot'), (r'kimi-k2-thinking', 'kimi-k2-thinking', 'Moonshot'), (r'kimi-k2', 'kimi-k2', 'Moonshot'),
 (r'glm-?4-5', 'glm-4-5', 'Zhipu'), (r'glm-4-6', 'glm-4-6', 'Zhipu'), (r'glm-5', 'glm-5', 'Zhipu'),
 (r'devstral-small-2505', 'devstral-small-2505', 'Mistral'), (r'devstral-small-2507', 'devstral-small-2507', 'Mistral'),
 (r'devstral-small-2512', 'devstral-small-2512', 'Mistral'), (r'devstral-2512', 'devstral-2512', 'Mistral'),
 (r'minimax-m?2-5', 'minimax-m2-5', 'MiniMax'), (r'minimax-m?2', 'minimax-m2', 'MiniMax'),
 (r'doubao-seed-code', 'doubao-seed-code', 'ByteDance'), (r'doubao-seed-1-6', 'doubao-seed-1-6', 'ByteDance'), (r'doubao', 'doubao', 'ByteDance'),
 (r'llama-4-maverick', 'llama-4-maverick', 'Meta'), (r'llama-3-1-405b', 'llama-3-1-405b', 'Meta'), (r'llama-3-3-70b', 'llama-3-3-70b', 'Meta'),
 (r'llama3-swe-rl-70b', 'llama3-swe-rl-70b', 'Meta'), (r'swe-?llama-?13b', 'swe-llama-13b', 'Princeton (Llama fine-tune)'),
 (r'swe-?llama', 'swe-llama-7b', 'Princeton (Llama fine-tune)'), (r'llama-3-1', 'llama-3-1', 'Meta'),
 (r'nova-premier', 'amazon-nova-premier', 'Amazon'), (r'deepswe-preview', 'deepswe-preview', 'Agentica (Qwen fine-tune)'),
 (r'frogboss-32b', 'frogboss-32b', 'Microsoft'), (r'frogmini-14b', 'frogmini-14b', 'Microsoft'), (r'mcts-refine-7b', 'mcts-refine-7b', 'unknown'),
 (r'co-patcher', 'co-patcher', 'unknown'), (r'nv-embedcode', None, None),   # an embedding model, not a generator: skipped
]
def norm(s): return re.sub(r'[._\s]+', '-', str(s).lower())
def extract(text, date):
    """All canonical models named in a text, in order of appearance."""
    t = norm(text); found = []
    used = [False] * len(t)
    for rx, canon, maker in PAT:
        for m in re.finditer(rx, t):
            if any(used[m.start():m.end()]): continue
            for i in range(m.start(), m.end()): used[i] = True
            if canon is None: continue
            c = canon
            if c == 'claude-3-5-sonnet':   # two different models share this name
                tail = t[m.end():m.end() + 12]
                if '20240620' in tail: c += '-20240620'
                elif '20241022' in tail or date >= '20241022': c += '-20241022'
                else: c += '-20240620'
            found.append((m.start(), c, maker))
    found.sort(); out = []
    for _, c, mk in found:
        if (c, mk) not in out: out.append((c, mk))
    return out
RES_LINE = re.compile(r'(resolved|resolve rate|% ?resolved|\d+(\.\d+)?\s?%|\d+\s?/\s?\d+|score|accuracy|pass rate|instances)', re.I)
def redact_readme(txt):
    """Drop every README line that could carry a result figure (the published totals cover unseen jobs too)."""
    if not txt: return txt
    out = []; in_code = False; n = 0
    for line in txt.split('\n'):
        if line.strip().startswith('```'): in_code = not in_code; continue
        if in_code or RES_LINE.search(line) or re.search(r'__\w+-\d+|\d{3,}', line): n += 1; continue
        out.append(line)
    return '\n'.join(out) + ('\n[holder: %d lines withheld (code blocks, figures, task ids)]' % n if n else '')
DROP_INFO = {'resolved', 'instance_calls', 'instance_cost', 'cost', 'logo', 'commit'}
def system_record(name, date):
    m = meta.get(name, {}); y = m.get('metadata') or {}
    info = {k: v for k, v in (y.get('info') or {}).items() if k not in DROP_INFO}
    tags = y.get('tags') or {}
    tm = tags.get('model'); tm_list = tm if isinstance(tm, list) else ([tm] if tm else [])
    source = None; models = []
    for s_name, text in (('tags.model', ' | '.join(map(str, tm_list))), ('tags.model_display', tags.get('model_display') or ''),
                         ('info.name', info.get('name') or ''), ('folder name', name[9:])):
        if text: models = extract(text, date)
        if models: source = s_name; break
    if not models and tm_list:   # named, but not in the pattern table: keep the cleaned string
        models = [(re.sub(r'-?(20\d{6}|\d{4}-\d{2}-\d{2})$', '', norm(str(x).split('/')[-1])), tags.get('model_org')) for x in tm_list]; source = 'tags.model (unmapped)'
    return {'name': name, 'date': date, 'results_source': None,
            'published': {'info': info, 'tags': tags, 'readme_redacted': redact_readme(m.get('readme_raw'))},
            'extracted': {'models': [c for c, _ in models], 'makers': [mk for _, mk in models],
                          'primary_model': models[0][0] if models else None, 'primary_maker': models[0][1] if models else None,
                          'n_models': len(models), 'source': source,
                          'agent': tags.get('agent'), 'attempts': str((tags.get('system') or {}).get('attempts'))}}
systems = [system_record(n, d) for n, d in zip(names, dates)]
for s, so in zip(systems, src): s['results_source'] = so

# ---- write ---------------------------------------------------------------------------------
P = os.path.join(root, 'public'); S = os.path.join(root, 'sealed'); os.makedirs(P, exist_ok=True); os.makedirs(S, exist_ok=True)
np.savez(os.path.join(P, 'old_known.npz'), M=M[old][:, known_idx], systems=names[old], dates=dates[old], job_ids=np.array(known_ids))
json.dump([s for s, o in zip(systems, old) if o], open(os.path.join(P, 'systems_old.json'), 'w'), indent=1, default=str)
kn = set(known_ids)
json.dump([{'id': j, 'repo': st['onlycodes'][j]['repo'], 'statement': st['onlycodes'][j]['statement'], 'known': j in kn} for j in job_ids],
          open(os.path.join(P, 'jobs.json'), 'w'), indent=1)
json.dump(known_ids, open(os.path.join(P, 'known_ids.json'), 'w'), indent=1)
np.savez(os.path.join(S, 'new_known.npz'), M=M[new][:, known_idx], systems=names[new], dates=dates[new], job_ids=np.array(known_ids))
np.savez(os.path.join(S, 'all_unseen.npz'), M=M[:, unseen_idx], systems=names, dates=dates, is_new=new, job_ids=np.array(unseen_ids))
json.dump([s for s, o in zip(systems, new) if o], open(os.path.join(S, 'systems_new.json'), 'w'), indent=1, default=str)
seed_path = os.path.join(S, 'seed.json')
if not os.path.exists(seed_path):
    json.dump({'draw_seed': secrets.randbits(63), 'note': 'seed of the 2,000 draws; reveal only after the model files are hashed'}, open(seed_path, 'w'))
json.dump({'n_systems': int(len(names)), 'n_old': int(old.sum()), 'n_new': int(new.sum()), 'cut_date': CUT_DATE, 'known_seed': KNOWN_SEED,
           'results_json': src.count('results.json'), 'per_instance_only': src.count('per_instance_details.json'),
           'old_date_range': [min(dates[old]), max(dates[old])], 'new_date_range': [min(dates[new]), max(dates[new])],
           'old_no_model': sum(1 for s, o in zip(systems, old) if o and not s['extracted']['primary_model']),
           'old_multi_model': sum(1 for s, o in zip(systems, old) if o and s['extracted']['n_models'] > 1),
           'exact_duplicate_rows': int(len(M) - len(np.unique(M, axis=0)))}, open(os.path.join(here, 'counts.json'), 'w'), indent=1)
print(open(os.path.join(here, 'counts.json')).read())
import collections
c = collections.Counter((s['extracted']['primary_model'], s['extracted']['primary_maker']) for s, o in zip(systems, old) if o)
print(sorted(c.items(), key=lambda x: -x[1]))
print([(s['name'], s['extracted']['source']) for s, o in zip(systems, old) if o and not s['extracted']['primary_model']])
