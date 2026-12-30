"""The freshness pages jack saved, read directly. Used by jack_deadlines.py and jack_late_pages.py.

A resolver session writes a manifest of what it read, but it sometimes worked the page's last update out from the words
"1 hour ago", or copied another field. The saved page states it once, as `dateModified`, so the page is what is used here.
"""
import glob, hashlib, json, re
from datetime import datetime

def instant(s):
    """Seconds since 1970, or None; a time with no zone is read as UTC."""
    s = re.sub(r'\.\d+', '', str(s)).replace('Z', '+00:00')
    try: return datetime.fromisoformat(s if re.search(r'[+-]\d\d:\d\d$', s) else s + '+00:00').timestamp()
    except ValueError: return None

def sha(text):
    m = re.search(r'(?:sha256:|^)([0-9a-f]{64})\b', str(text)); return m and m[1]

def saved(clone):
    """{sha256: the page's own last update} for every saved page that states exactly one."""
    pages = (open(p, 'rb').read() for p in glob.glob(clone + '/transcripts/evidence/renavon-freshness/**/*.html', recursive=True))
    return {hashlib.sha256(b).hexdigest(): instant(m[0].decode()) for b in pages for m in [re.findall(rb'"dateModified"\s*:\s*"([^"]+)"', b)] if len(m) == 1}

def rows(clone):
    """(dataset, forecast, sha256, read at, last update as the session wrote it) for each manifest row with a hash and a time."""
    for path in sorted(glob.glob(clone + '/transcripts/evidence/renavon-freshness-*resolve.json')):
        try: d = json.load(open(path))
        except ValueError: continue
        for r in d if isinstance(d, list) else next((v for v in d.values() if isinstance(v, list)), []):
            if isinstance(r, dict) and sha(r.get('sha256')) and instant(r.get('fetched_at')):
                yield r.get('dataset'), r.get('forecast'), sha(r['sha256']), instant(r['fetched_at']), instant(r.get('last_updated_utc'))
