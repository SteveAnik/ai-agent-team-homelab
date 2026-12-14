# The shared brain

Agents are stateless between sessions. What makes them a *team* is that they all read from, and (through
the CEO) write to, the same knowledge layers. Each layer holds one kind of information, so nothing is
duplicated and nothing has to be loaded whole.

```mermaid
flowchart TB
    subgraph always[Always loaded: tiny]
      MEM[Agent memory<br/>~2 KB: pointers + must-always rules]
      RT[Skill router SKILL.md<br/>~3 KB: hard rules + task to file table]
    end
    subgraph ondemand[Opened only when the task needs it]
      REF[Skill reference files<br/>~45 recipes]
      TF[(Teable<br/>assets + incident log<br/>+ context map)]
      TW[(Trilium wiki<br/>index, preferences,<br/>runbooks, lessons)]
    end
    subgraph code[Source of truth for config + code]
      GL[(GitLab<br/>DR repo, agent code,<br/>nightly drift sync)]
    end
    MEM --> RT --> REF
    RT --> TF
    RT --> TW
    TW -. Index note maps everything .-> REF
    GL -. restore .-> INF[Infrastructure]
```

## What lives where

| Layer | Holds | Why this tool | Who writes | Who reads |
|---|---|---|---|---|
| **Agent memory** | A few durable facts + pointers | Injected into every turn, so it must stay tiny (hard char budget) | The agent that owns it | That agent |
| **Skills** | Router (~3 KB) + reference files (recipes) | Procedures load only when relevant | CEO agent | CEO agent (workers use their own) |
| **Teable** (database) | Machine inventory, incident log, context map | Structured rows: filter, update one field, query by name | CEO (write token) | CEO; a worker can be given a read-only token |
| **Trilium** (wiki) | Preferences, runbooks, decisions, the Index, per-agent lessons | Prose with links; humans read and edit it too | CEO | Everyone (workers read-only) |
| **GitLab** | Compose files, Ansible, HA config, agent wrapper code, DR runbook | Versioned, restorable, diffable | CEO + merge requests from the coder | Humans, Ansible |
| **Paperclip** | Tickets, comments, run history | The audit trail of who did what | Everyone via tickets | Everyone |

The split between **Teable and Trilium** is the key choice: a question like "what's on this machine?" is
one database row (`kb_teable.py get <name>`), while "how does the owner want X done?" is a short wiki
page. Putting both in one wiki made agents load huge pages; putting both in a database lost the
reasoning.

## The index pattern

The wiki has one note called **"Index (start here)"**. It's a map: for each kind of information it says
*where it lives* and *when to open it*. A mirror of the same map lives in a Teable "Context Map" table.
The rule for every agent is: **read the index, open only what the task needs, never load everything.**
Adding a page or reference file means adding one line to the index and one row to the context map.

Result: the always-loaded context stays about 5 KB while the knowledge behind it is hundreds of KB.

## Token-cost rule

Every byte in memory or in the router costs tokens on *every* turn. So:

- Memory = pointers + must-always rules. Anything else goes to a skill or a note.
- A new procedure goes into `references/<topic>.md` plus one line in the router table, never into the
  router body.
- Large reference files are grepped, not read whole.

## The lessons loop (how the team gets better without retraining)

```mermaid
sequenceDiagram
    participant W as Worker agent
    participant K as Wiki: Lessons note
    participant C as CEO agent
    C->>W: ticket ("run kb-trilium get Lessons: <you> first")
    W->>K: read lessons (read-only)
    W->>W: do the task, self-check
    W->>C: report + "LESSON: ..." line
    C->>C: verify the lesson on the real system
    C->>K: append dated lesson, merge duplicates
```

- Each worker has its own note (~2 KB cap). Workers cannot edit it; their wiki tool is read-only.
- Only **verified** lessons are saved. A free model can be confidently wrong, so the CEO checks the claim
  against the real system first.
- The local coder has no wiki access. The CEO pastes its lessons into the ticket.
- Real examples of lessons that got saved: "write prices as USD 0.15, a `$` gets shell-expanded"; "quote
  the live API price, not the cheapest provider"; "a comment on a finished coding ticket re-wakes the agent,
  cancel instead"; "give exact short specs; it follows the letter of them".

## Multiple sources of truth? No: one per kind

| Question | Answer lives in |
|---|---|
| What is machine X, what version, what changed? | Teable row + incident log |
| How does the owner want things done? | Trilium "About" note |
| How do I do task Y? | Skill reference file |
| Is the config backed up? | GitLab (nightly sync only commits when something changed) |
| What did agent Z do last Tuesday? | Paperclip ticket |

**After every change** the CEO updates: the Teable row + an incident entry, the Trilium note,
monitoring, and Git if a config changed. Skipping one was a recurring mistake, so it's now a hard rule.

## Memory-layer experiments (honest status)

- Considered and **rejected**: a second notes app (agents can't reach a vault without sync), and an
  enterprise document-search product (many containers for a single user).
- **Trial** (not adopted yet): a dedicated agent-memory service (Hindsight) for the research agent, with a
  review date. The plan was to remove it if it wasn't clearly better than the lessons notes.
  Per-agent lessons notes cover about 80% of the need.
