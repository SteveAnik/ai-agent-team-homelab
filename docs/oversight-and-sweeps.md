# Oversight: who watches the agents?

Delegating to agents moves the risk instead of removing it: the CEO stops doing the work but still has to
know it was done. Three failures made the gap obvious:

1. A monitoring ticket **timed out after 10 minutes with no output**. It sat blocked for 16 hours and nobody
   noticed. The CEO had said "I'll review it" and never looked.
2. Tickets get marked **done when the agent could not do the job** ("done, but I have no access to X").
3. A "real download status" ticket came back clean for two agents that **could not see the data at all**:
   their forced-command gate printed a fixed report that did not include it.

## The sweep

A scheduled Paperclip routine wakes the helper agent at 08:30 and 17:30. The helper runs one script and
does one of two things:

- Output is `ALL QUIET` -> close the ticket, **tell nobody**.
- Anything else -> send the owner a short message, then close the ticket with the full output.

The script is plain Python, not a model, so the verdict does not depend on a small model's judgment
([src/helper/ticket_sweep.py](../src/helper/ticket_sweep.py)). It reads the ticket API with the helper's own
key and flags:

| Flag | Rule |
|---|---|
| STUCK | ticket blocked over 1 h, or todo / in-progress and silent over 2 h |
| DOUBTFUL | ticket marked done in the last 30 h whose last comments contain phrases like "could not", "unable", "no access", "permission denied", "not confirmed" |
| TEAM | an agent under the helper is in error / paused / terminated, or had failed or timed-out runs in the last 12 h |
| STUCK (download) | a download has been stalled across sweeps for 12 h or more (state kept in a small file) |

Design choices worth noting:

- **Quiet by default.** An alert channel that fires daily gets ignored. Silence is the normal result.
- **Heuristic, not intelligence, for "done but didn't".** A phrase list catches most false completions and
  costs nothing. Phrases that agents use *by design* (for example the word "unsure" in a report format that
  asks for it) were removed after producing noise.
- **Reports must be visible.** The agents' data source is a fixed gate report. When an agent cannot see
  something, the fix is to extend that read-only report, never to give the agent a shell.
- **First run results:** it surfaced 20 forgotten blocked tickets (some weeks old), one "done" ticket that
  had not delivered, and the missing download data in the gate report.

## Pitfall that made the first version blind

The ticket API's list call with a limit of 200 silently returned an arbitrary 200 of 305 tickets and missed
the newest ones. Asking for 500 returned all of them. A monitor that reads a paginated API must assert it
saw everything (for example by comparing the highest ticket number with a count).
