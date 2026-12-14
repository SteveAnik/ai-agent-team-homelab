#!/usr/bin/env python3
"""Minimal Teable (REST) helper: the structured 'facts' layer of the shared brain.

Config: ~/.config/kb/teable.env  ->  TEABLE_URL, TEABLE_TOKEN, ASSETS_TABLE, INCIDENTS_TABLE
  kb_teable.py list                         one line per asset
  kb_teable.py get <Name>                   full record as JSON
  kb_teable.py set <Name> Field=Value ...   update an asset (CEO agent only)
  kb_teable.py incident "Title" Asset Severity Status "Details" "Resolution"   (CEO agent only)
  kb_teable.py incidents                    incident history

Only the CEO agent holds the write token; a worker can be given a read-only token.
Teable gotchas learned the hard way: PATCH on /record returns a LIST on success,
empty-string fields must be omitted, `typecast: true` makes selects/numbers forgiving.
"""
import json, os, sys, datetime, urllib.request, urllib.error

env = dict(l.strip().split("=", 1) for l in open(os.path.expanduser("~/.config/kb/teable.env")) if "=" in l)
URL, TOKEN = env["TEABLE_URL"].rstrip("/") + "/api", env["TEABLE_TOKEN"]
ASSETS, INCIDENTS = env["ASSETS_TABLE"], env["INCIDENTS_TABLE"]


def call(method, path, body=None):
    req = urllib.request.Request(
        URL + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=30))
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code}: {e.read().decode()[:300]}")


def records(table):
    return call("GET", f"/table/{table}/record?fieldKeyType=name&take=1000")["records"]


def conv(v):
    if v.lower() in ("true", "false"):
        return v.lower() == "true"
    try:
        return float(v) if "." in v else int(v)
    except ValueError:
        return v


def kv(args):
    return {a.split("=", 1)[0]: conv(a.split("=", 1)[1]) for a in args}


def find(name):
    hits = [r for r in records(ASSETS) if r["fields"].get("Name", "").lower() == name.lower()]
    if not hits:
        sys.exit("not found: " + name)
    return hits[0]


cmd = sys.argv[1] if len(sys.argv) > 1 else ""
if cmd == "list":
    for r in records(ASSETS):
        f = r["fields"]
        print(f"{f.get('Name', ''):24}{f.get('Type', ''):13}{f.get('Role/Services', '')[:60]}")
elif cmd == "get":
    print(json.dumps(find(sys.argv[2])["fields"], indent=1))
elif cmd == "set":
    rec = find(sys.argv[2])
    call("PATCH", f"/table/{ASSETS}/record/{rec['id']}",
         {"fieldKeyType": "name", "typecast": True, "record": {"fields": kv(sys.argv[3:])}})
    print("updated", sys.argv[2])
elif cmd == "incident":
    title, asset, sev, status, details, resolution = sys.argv[2:8]
    call("POST", f"/table/{INCIDENTS}/record", {"fieldKeyType": "name", "typecast": True, "records": [{"fields": {
        "Title": title, "Date": datetime.date.today().isoformat(), "Asset": asset,
        "Severity": sev, "Status": status, "Details": details, "Resolution": resolution}}]})
    print("logged:", title)
elif cmd == "incidents":
    for r in records(INCIDENTS):
        f = r["fields"]
        print(f"{str(f.get('Date', ''))[:10]}  {f.get('Severity', ''):7}{f.get('Status', ''):9}{f.get('Title', '')}")
else:
    print(__doc__)
