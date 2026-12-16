#!/usr/bin/env python3
"""ticket-sweep: deterministic check of Paperclip for stuck work. Prints STUCK/DOUBTFUL lines, or 'ALL QUIET'.
Run by Hagrid twice a day. Read-only. Uses Hagrid's own Paperclip key (profile paperclip.env)."""
import json, os, sys, urllib.request, datetime
e = dict(l.strip().split('=', 1) for l in open(os.path.expanduser('~/.hermes/profiles/hagrid/paperclip.env')) if '=' in l)
B = e.get('PAPERCLIP_URL', 'http://paperclip.example:3100') + '/api'
H = {'Authorization': 'Bearer ' + e['PAPERCLIP_API_KEY']}
def get(p):
    return json.load(urllib.request.urlopen(urllib.request.Request(B + p, headers=H), timeout=30))
me = get('/agents/me'); C = me['companyId']
ags = get('/companies/%s/agents' % C); ags = ags if isinstance(ags, list) else ags.get('agents', [])
name = {a['id']: a['name'] for a in ags}
now = datetime.datetime.now(datetime.timezone.utc)
def age_h(s):
    return (now - datetime.datetime.fromisoformat(s.replace('Z', '+00:00'))).total_seconds() / 3600
iss = get('/companies/%s/issues?limit=500' % C); iss = iss if isinstance(iss, list) else iss.get('issues', [])
out = []
DOUBT = ('could not', 'unable', 'missing access', 'no access', 'lack access', 'blocked by' , 'permission denied', 'not confirmed')
for i in iss:
    who = name.get(i.get('assigneeAgentId'), '?'); idf = i.get('identifier'); st = i['status']; h = age_h(i['updatedAt'])
    if st == 'blocked' and h > 1:
        out.append('STUCK %s %s blocked %.0fh (%s)' % (idf, who, h, i['title'][:50]))
    elif st in ('todo', 'in_progress') and h > 2:
        out.append('STUCK %s %s %s %.0fh with no update (%s)' % (idf, who, st, h, i['title'][:50]))
    elif st == 'done' and h < 30 and 'sweep' not in i['title'].lower():
        try:
            cs = get('/issues/%s/comments' % i['id']); cs = cs if isinstance(cs, list) else cs.get('comments', [])
            txt = ' '.join(str(c.get('body', '')) for c in cs[-2:]).lower()
            hit = [d for d in DOUBT if d in txt]
            if hit:
                out.append('DOUBTFUL %s %s done but says "%s" (%s)' % (idf, who, hit[0], i['title'][:45]))
        except Exception:
            pass


# --- team health: Hagrid's team = Ron, Harry and the agents under them ---
try:
    kids = {}
    for a in ags: kids.setdefault(a.get('reportsTo'), []).append(a)
    me_id = me['id']
    team, stack = [], list(kids.get(me_id, []))
    while stack:
        a = stack.pop(); team.append(a); stack.extend(kids.get(a['id'], []))
    runs = get('/companies/%s/heartbeat-runs?limit=300' % C); runs = runs if isinstance(runs, list) else runs.get('runs', [])
    for a in sorted(team, key=lambda x: x['name']):
        if a.get('status') in ('error', 'paused', 'terminated'):
            out.append('TEAM %s agent status is %s' % (a['name'], a['status']))
        mine = [r for r in runs if r.get('agentId') == a['id']]
        bad = [r for r in mine if r.get('status') in ('failed', 'timed_out') and r.get('startedAt') and age_h(r['startedAt']) < 12]
        if bad:
            out.append('TEAM %s had %d failed/timed-out run(s) in the last 12h' % (a['name'], len(bad)))
except Exception as ex:
    out.append('TEAM check failed: %s' % str(ex)[:80])

# --- arr downloads: alert when something has been STALLED for 12h+ across sweeps ---
import subprocess, time
SEEN = os.path.expanduser('~/.hermes/profiles/hagrid/stalled-seen.json')
try: seen = json.load(open(SEEN))
except Exception: seen = {}
cur = {}
for host in ('radarr@RADARR_VM', 'sonarr@SONARR_VM'):
    try:
        r = subprocess.run(['ssh', '-i', os.path.expanduser('~/.ssh/<read-only-key>'), '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8', host, 'sudo -n /usr/local/sbin/arr-lib-report'], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL).stdout
    except Exception as ex:
        out.append('STUCK arr report failed for %s' % host); continue
    for l in r.splitlines():
        if l.startswith('DL STALLED'):
            nm = l.split('|')[1].strip(); cur[nm] = seen.get(nm, time.time())
for nm, ts in cur.items():
    hrs = (time.time() - ts) / 3600
    if hrs >= 12: out.append('STUCK arr download "%s" stalled %.0fh' % (nm[:50], hrs))
json.dump(cur, open(SEEN, 'w'))
print('\n'.join(out) if out else 'ALL QUIET')
