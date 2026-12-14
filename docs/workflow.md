# Workflow: how work moves through the team

## The rule

> Every task is a **Paperclip project + tickets**, infrastructure work included, not only coding. The CEO
> plans, reviews and does root-only work. Everything else is a ticket to a specialist, even when the owner
> doesn't say so.

Before doing anything himself, the CEO asks: *does this need root or my own access?* If not, it's a ticket.

## Ticket lifecycle

```mermaid
stateDiagram-v2
    [*] --> Planned: CEO creates project + tickets
    Planned --> Working: agent woken by Paperclip
    Working --> Reported: paperclip-task done (result + LESSON)
    Reported --> Verified: CEO re-checks on the real system
    Verified --> Working: not good enough, send back with feedback
    Verified --> Closed: accepted, deployed
    Closed --> [*]: Teable + Trilium + monitoring updated, lesson saved
```

A good ticket has five parts (full template in
[`examples/templates/ticket-template.md`](../examples/templates/ticket-template.md)):

1. **Objective**: one sentence, what's true when done
2. **Output format**: exact shape of the answer
3. **Allowed tools**: and nothing else
4. **Boundaries**: what it must not touch
5. **Finish condition + self-check**: so the worker stops by itself (`py_compile` passes, three numbers reported)

This five-part brief came from research the team ran on itself: the research agent summarised Anthropic's
published guidance on building effective agents and on their multi-agent research system, and the five
ticket rules were adopted after the owner reviewed them.

## Coding-task protocol

For anything that is code, CSS or design:

1. Power on the GPU box (on-demand, not 24/7) and **verify the model is really on the GPU**. A model
   silently running on CPU once went unnoticed until the owner asked; the power-on helper now checks.
2. Create a Paperclip project with tickets like a real dev team: research and design brief (Hermione),
   build (Local AI), QA (Harry), data (Ron).
3. CEO reviews each result against the owner's quality bar and sends it back until it's right.
4. Deploy, verify, close.
5. Power the box off *only when the whole project is done* (and never mid-project).

Code lands via **branch + merge request** in the Git host; the CEO is the sole merger.

## Review discipline

- **Read all comments.** Results sometimes land in an automatic "recovery" comment; tickets often end
  `blocked` while containing the correct answer.
- **Verify on the real system.** After a patching ticket, run `docker ps` and `apt list --upgradable`
  yourself.
- **Check the actual file, not the comment.** A coding ticket marked done once had an *unchanged* output
  file (a write error); compare against the base before reviewing.
- **Never comment on a finished coding ticket.** It wakes the agent and the work is redone; two duplicate
  runs held the GPU for ten minutes. Cancel instead.
- **One coding ticket at a time.** One GPU; parallel tickets all stall.
- **Stall rule.** If the coder shows no file change for about 8 minutes, cancel, restart its app, finish the
  remainder yourself and keep its work as the first commit.

## Scheduled work = Paperclip routines, not cron

- Morning status brief (monitoring) and morning news brief (research): daily.
- Soft update check every two weeks, deep check monthly, one-off night jobs.

Routines create tickets assigned to an agent; the result appears as a comment, visible to everyone.
Proactive alerting stays off: the owner gets notified only when something breaks.

## UI / dashboard work: "done" means measured

Screenshots aren't proof. Before reporting a dashboard change as finished: a programmatic **text-clipping
check** (zero clipped / ellipsized / off-screen elements), a click test for every interactive element, a
test in both layouts, cache-busted deploy, and a real screenshot from the target screen. Until then the
report says "not seen on the real screen".
