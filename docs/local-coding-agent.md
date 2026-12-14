# Local coding agent

The coder is the only agent that doesn't call a hosted model. It runs on a dedicated GPU machine in the
rack (8 GB consumer card), so coding costs electricity, not tokens, and the code
never leaves the house.

```mermaid
flowchart LR
    P[Paperclip ticket] --> W[Wrapper: opencode-agent<br/>process adapter]
    W -->|opencode run --attach| OC[OpenCode server<br/>container on GPU box]
    OC -->|OpenAI-compatible API| RT[Router :auto<br/>keyword rules]
    RT -->|heavy tasks| BIG[Qwen-family 35B MoE<br/>IQ3, experts in RAM]
    RT -->|short code questions| FAST[Gemma 12B IQ4<br/>fits the GPU]
    OC --> WS[/workspace/HOM-n/]
    W -->|summary + actions list| P
    WS -. review .-> CEO[CEO agent] -->|merge request| GIT[(Git)]
```

## The wrapper (`examples/paperclip/opencode-agent.py`)

A Paperclip `process` adapter: Paperclip runs this script when the coder has an open ticket.

- Picks up open tickets assigned to the coder (max 2 per wake), checks them out, builds a prompt from
  the title, description and the last comments (review feedback).
- Ticket description lines act as parameters:
  - `MODEL: <id>`: validated against the server's live model list; unknown ids fall back to the default.
  - `SIZE: small`: use the fast model.
  - `TIMEOUT: <s>`: default 900, clamped to 120-1500.
- The prompt carries a **STOP RULE**: once the requested files are written and `py_compile` / `node --check`
  passes, stop. No re-reading, polishing, refactoring. It was added because the model otherwise kept
  "improving" working code until it ran out of time.
- Parses OpenCode's JSON event stream into: final text, files written/edited, shell commands, tool errors.
- **Timeout handling**: a timed-out `opencode run` keeps generating on the server, so the wrapper lists the
  server's sessions and **aborts** those belonging to the ticket, and doesn't retry after a timeout.
- Small models sometimes write the files and return no text; the wrapper then marks the ticket done with
  the actions list ("read the file, not the comment").
- Posts the result as a ticket comment with model, session id, workspace and action list.

## What was learned about working with a small local model

| Finding | Rule |
|---|---|
| Tickets over about 3 KB, or with a whole file pasted, produce a "work state" summary and no file | Put the file on the box, name the path, ask for small in-place edits |
| Each in-place edit costs about 3 minutes; 8+ edits stall | Split by edit group; after the 2nd stall the CEO finishes and keeps its edits as the base |
| Long fix specs timed out or produced nothing for 17-25 minutes; a short exact spec produced a good file in about 6 minutes | Exact, short specs: DOM tree, CSS values, data shapes. It follows the letter of the spec |
| Parallel tickets all stall on one GPU | One coding ticket at a time |
| A comment on a finished ticket re-wakes the agent | Cancel, don't comment |
| A "done" ticket can have an unchanged file | Diff against the base before reviewing |
| The container has no git/curl | A small helper does the merge-request call; the CEO is the sole merger |
| Never merge a compose/infra file before running it on the real box | Review is not execution |
| Dead free models appear in logs as "no longer available" | Check the live model list when an agent times out with no output |

## Serving stack and tuning

- llama.cpp (CUDA) in a container; a keyword router in front exposes one `auto` model name.
- MoE models run with experts partly in system RAM (`--n-cpu-moe`); presets file for per-model flags;
  idle unload.
- GPU **power cap** at 115 W costs about 2.6% speed (quiet, cooler, lower draw).
- The box is **on-demand** (switched on by a smart plug when coding starts, clean shutdown via its API
  when a project is done). A check after every power-on verifies the GPU is really used. If the GPU device node
  is missing, the fix is a power cycle, not an app restart.
- Hard-won operating notes: save the compose file *before* experiments; never sweep memory settings
  without restoring a known-good preset after each failure; a llama.cpp image update once left the
  container stuck in "Created" (port already allocated), which was fixed with a documented recovery;
  scripts live in a permanent work directory, never `/tmp` (a benchmark suite vanished once).
- Hardware finding: the GPU negotiated PCIe x1 instead of x16 (measured two ways). Root cause still open;
  the owner is testing the card in another machine. This caps prompt-processing speed.

## Why a coder agent at all?

Because the *process* is the point: tickets with finish conditions, a review loop, merge requests, and
logged lessons. The same flow works with any coding backend; only the wrapper changes.
