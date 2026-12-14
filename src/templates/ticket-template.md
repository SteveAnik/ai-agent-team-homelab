# Ticket template (what the CEO agent writes for every worker)

A ticket is ONE bounded task with a finish condition. Short beats thorough: workers (especially
small local models) follow the letter of the spec and stall on long ones.

```
Title: <verb + object, e.g. "Check disk usage on the media VMs">
Assignee: <researcher | monitor | maintainer | coder>

(first line for worker agents with a knowledge base)
Run `kb-trilium get "Lessons: <your name>"` FIRST and follow it.

(first line for the local coding agent -- it has no KB access, so the CEO pastes its lessons in)
MODEL: <model id>          # which local model to use
SIZE: small                # optional: routes to the fast model
TIMEOUT: 600               # optional: seconds, wrapper aborts the session after this

OBJECTIVE   one sentence: what is true when this is done.
OUTPUT      exact format of the answer (plain text in the ticket comment, file path, JSON shape...).
TOOLS       the only commands / files / URLs the agent may use.
BOUNDARIES  what it must NOT touch ("read-only", "never reboot", "max 6 web searches").
FINISH      the check that proves it is done (py_compile passes, 3 numbers reported, ...).
SELF-CHECK  what the agent verifies before reporting.

End your final comment with one line:  LESSON: <one sentence: what to do or avoid next time>
Write money as "USD 1.50" -- never with a dollar sign (shells eat "$1").
```

## Review loop (CEO agent)

1. Read ALL comments -- results sometimes land in a "recovery" comment, and tickets can end `blocked`
   while containing the correct answer.
2. Re-verify on the real system. Never trust the report alone (a stub tool that only prints "ok" looks
   exactly like success).
3. Not good enough -> send back with specific feedback (new ticket / cancel + re-create; never comment
   on a *finished* coding-agent ticket, it re-wakes the agent).
4. Good -> verify the LESSON line, append it (dated) to the worker's lessons note, update the facts
   (Teable), the prose (Trilium) and, if config changed, Git.
