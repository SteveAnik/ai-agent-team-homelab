#!/usr/bin/env python3
# paperclip-task: report back to Paperclip ($PAPERCLIP_URL). Uses ~/.hermes/paperclip.env.
#   paperclip-task done <ISSUE> "full result text"       post the result as a comment and mark the task done
#   paperclip-task comment <ISSUE> "text"                just comment
# ISSUE = task id from your prompt (e.g. HOM-12). The run id is found automatically. Put the FULL deliverable text in the message (markdown ok). Call once per task.
import sys,json,os,urllib.request
e=dict(l.strip().split('=',1) for l in open(os.path.expanduser('~/.hermes/paperclip.env')) if '=' in l)
if len(sys.argv)<4 or sys.argv[1] not in("done","comment"): print(__doc__); sys.exit(2)
H={"Authorization":"Bearer "+e["PAPERCLIP_API_KEY"],"Content-Type":"application/json"}
B=e.get("PAPERCLIP_URL","http://paperclip.lan:3100")+"/api"
def call(m,p,d=None,h=None):
    r=urllib.request.Request(B+p,json.dumps(d).encode() if d is not None else None,h or H,method=m)
    try: return json.load(urllib.request.urlopen(r,timeout=30))
    except urllib.error.HTTPError as x: print("ERR",x.code,x.read().decode()[:300]); sys.exit(1)
me=call("GET","/agents/me"); run=None
for r in call("GET",f"/companies/{me['companyId']}/heartbeat-runs?status=running&limit=20"):
    if r.get("agentId")==me["id"]: run=r["id"]; break
if len(sys.argv)>4: run=sys.argv[4]
if run: H["X-Paperclip-Run-Id"]=run
iss,text=sys.argv[2],sys.argv[3]
call("POST",f"/issues/{iss}/comments",{"body":text})
if sys.argv[1]=="done": call("PATCH",f"/issues/{iss}",{"status":"done"})
print("ok",sys.argv[1],iss,"run",run)
