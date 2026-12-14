#!/usr/bin/env python3
"""Paperclip process-adapter wrapper: runs assigned issues with OpenCode (server in Docker on the GPU box) using local llama.cpp models.
Per-ticket options in the issue description (own line):  MODEL: <llama.cpp model id>   e.g. MODEL: Qwen3-8B-Q4_K_M
"""
import base64
import json, os, re, subprocess, sys, urllib.request, urllib.error

API = os.environ["PAPERCLIP_API_URL"].rstrip("/") + "/api"
KEY = os.environ["PAPERCLIP_API_KEY"]
RUN = os.environ.get("PAPERCLIP_RUN_ID", "")
AGENT = os.environ["PAPERCLIP_AGENT_ID"]
CID = os.environ["PAPERCLIP_COMPANY_ID"]

OC_BIN = "/opt/paperclip-ai/opencode-cli/node_modules/.bin/opencode"
OC_URL = os.environ.get("OC_URL", "http://gpu-box.lan:4096")
DEFAULT_MODEL = "Qwen3.5-9B-Q4_K_M"
FAST_MODEL = "gemma-4-12b-it-IQ4_XS"
LLM_MODELS = os.environ.get("LLM_MODELS", "http://gpu-box.lan:18080/v1/models")
TIMEOUT_DEFAULT = 900
TIMEOUT_MAX = 1500


def load_pw():
    for line in open("/opt/paperclip-ai/opencode-cli/.env"):
        if line.startswith("OPENCODE_SERVER_PASSWORD="):
            return line.strip().split("=", 1)[1]
    raise SystemExit("no OPENCODE_SERVER_PASSWORD")


def call(method, path, body=None):
    req = urllib.request.Request(
        API + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json", "X-Paperclip-Run-Id": RUN})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            t = r.read().decode()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code} {method} {path}: {e.read().decode()[:300]}", file=sys.stderr)
        return None


def known_models():
    try:
        with urllib.request.urlopen(LLM_MODELS, timeout=15) as r:
            return [m["id"] for m in json.load(r)["data"]]
    except Exception:
        return []


def run_opencode(prompt, model, title, pw, timeout=TIMEOUT_DEFAULT):
    env = dict(os.environ, OPENCODE_SERVER_PASSWORD=pw, HOME="/home/paperclip")
    cmd = [OC_BIN, "run", "--attach", OC_URL, "--dir", "/workspace", "-m", "llamacpp/" + model,
           "--format", "json", "--title", title, prompt]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)
    except subprocess.TimeoutExpired as e:
        return 124, "", [], "", "timeout after %ss" % timeout
    texts, files, session, errs = [], [], "", []
    for line in p.stdout.splitlines():
        try:
            ev = json.loads(line)
        except Exception:
            continue
        session = ev.get("sessionID") or session
        part = ev.get("part") or {}
        t = ev.get("type")
        if t == "text" and part.get("text"):
            texts.append(part["text"])
        elif t == "tool_use":
            st = part.get("state") or {}
            inp = st.get("input") or {}
            fp = inp.get("filePath") or inp.get("path")
            tool = part.get("tool")
            if tool in ("write", "edit", "patch") and fp:
                files.append("%s %s" % (tool, fp))
            elif tool == "bash":
                files.append("bash: " + str(inp.get("command", ""))[:100])
            if st.get("status") == "error":
                errs.append("%s: %s" % (tool, str(st.get("error"))[:160]))
        elif t == "error":
            errs.append(json.dumps(ev.get("error") or ev)[:300])
    out = "\n\n".join(texts).strip()
    out = re.sub(r"<think>.*?</think>", "", out, flags=re.S).strip()
    err = p.stderr.strip()[-400:] if p.returncode != 0 else ""
    if errs:
        err = (err + " | " if err else "") + "; ".join(errs[-3:])
    return p.returncode, out, files, session, err


def abort_sessions(ident, pw):
    """Abort OpenCode sessions of this ticket (a timed-out run keeps generating on the server). Returns the count."""
    try:
        hdr = {"Authorization": "Basic " + base64.b64encode(("opencode:" + pw).encode()).decode()}
        req = urllib.request.Request(OC_URL + "/session", headers=hdr)
        sessions = json.load(urllib.request.urlopen(req, timeout=20))
        n = 0
        for ses in sessions:
            if str(ses.get("title", "")).startswith(ident):
                r = urllib.request.Request(OC_URL + "/session/" + ses["id"] + "/abort", data=b"{}", method="POST",
                                           headers=dict(hdr, **{"Content-Type": "application/json"}))
                urllib.request.urlopen(r, timeout=20)
                n += 1
        return n
    except Exception:
        return 0


def main():
    pw = load_pw()
    issues = call("GET", f"/companies/{CID}/issues?assigneeAgentId={AGENT}&status=todo,in_progress,backlog") or []
    if isinstance(issues, dict):
        issues = issues.get("issues") or issues.get("items") or []
    if not issues:
        print("no assigned open issues")
        return 0
    for it in issues[:2]:
        iid, ident = it["id"], it.get("identifier", it["id"])
        print("working on", ident, it.get("title"))
        call("POST", f"/issues/{iid}/checkout",
             {"agentId": AGENT, "expectedStatuses": ["todo", "backlog", "blocked", "in_review", "in_progress"]})
        full = call("GET", f"/issues/{iid}") or it
        comments = call("GET", f"/issues/{iid}/comments") or []
        if isinstance(comments, dict):
            comments = comments.get("comments") or []
        ctx = "\n".join(f"- {c.get('body','')[:1500]}" for c in comments[-4:])
        desc = full.get("description") or ""
        model = DEFAULT_MODEL
        m = re.search(r"^\s*MODEL:\s*(\S+)", desc, re.M | re.I)
        if m:
            want = m.group(1).replace("llamacpp/", "")
            km = known_models()
            if not km or want in km:
                model = want
            else:
                print("unknown model", want, "using default; known:", km)
        tm = re.search(r"^\s*TIMEOUT:\s*(\d+)", desc, re.M | re.I)
        timeout = TIMEOUT_DEFAULT
        if tm:
            timeout = max(120, min(int(tm.group(1)), TIMEOUT_MAX))
        if not m and re.search(r"^\s*SIZE:\s*small", desc, re.M | re.I) and FAST_MODEL in known_models():
            model = FAST_MODEL
            print("small task -> fast model", model)
        prompt = (
            "You are Local AI, the coding agent of the company, reporting to Terry (CEO). "
            f"Work inside /workspace/{ident}/ (create it). Do the task for real with your tools: write the files, then RUN them "
            "or test them (python, node, curl, shell) and fix any errors you see. Keep tool output small (use head/grep, never cat big files). "
            "Do not touch anything outside /workspace. Do not use the network except to fetch documentation. "
            "When finished, reply in plain text with: 1) what you built or changed, 2) exact file paths, 3) how you verified it and the result, "
            "4) anything unfinished or uncertain. Be honest: if a test failed, say so.\n\n"
            "STOP RULE: as soon as the requested files are written and the check you ran (python3 -m py_compile for .py, node --check for .js if node exists) passes, STOP. Do not re-read files, polish, refactor or re-verify. Reply with the final summary immediately. For a one-line or small edit make exactly that edit and nothing else.\n\n"
            f"TASK {ident}: {full.get('title','')}\n\n{desc}\n\n"
            + (f"Recent comments (may contain review feedback to fix):\n{ctx}\n" if ctx else ""))
        rc, out, files, session, err = 1, "", [], "", ""
        for attempt in (1, 2):  # first request after a model swap can fail
            rc, out, files, session, err = run_opencode(prompt, model, f"{ident} {full.get('title','')[:60]}", pw, timeout)
            if rc == 124:
                n = abort_sessions(ident, pw)
                print("aborted sessions:", n)
                err = (err + " | " if err else "") + "runaway session aborted: %s" % n
                break
            if rc == 0 and (out or files):  # small models may write the files and return no text
                break
            print("attempt", attempt, "failed:", err[:200])
        if not out and files and rc == 0:
            out = "(the model returned no text summary; it did the actions listed below, check the files)"
        if not out:
            call("POST", f"/issues/{iid}/comments",
                 {"body": f"Local AI (OpenCode) failed (rc={rc}, model {model}): {err[:600] or 'empty output'}"})
            call("PATCH", f"/issues/{iid}", {"status": "blocked"})
            print("failed", ident)
            continue
        tail = "\n\n---\nModel: %s | Session: %s | Workspace: <opencode workspace>/%s\n" % (model, session, ident)
        if files:
            seen, uniq = set(), []
            for f in files:
                if f not in seen:
                    seen.add(f); uniq.append(f)
            tail += "Actions:\n" + "\n".join("- " + f for f in uniq[:25]) + "\n"
        if err:
            tail += "Tool errors seen: " + err[:300] + "\n"
        r = call("PATCH", f"/issues/{iid}", {"status": "done", "comment": (out[:9000] + tail)})
        print("done", ident, "ok" if r is not None else "PATCH failed")
    return 0


sys.exit(main())
