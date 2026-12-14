# Architecture

## Layers

```mermaid
flowchart LR
    subgraph L1[1 Humans]
      O[Owner]
    end
    subgraph L2[2 Orchestration: Paperclip]
      ORG[Company + org chart<br/>reports-to, roles]
      TK[Projects, tickets HOM-n,<br/>routines = scheduled tickets]
      AD[Adapters: hermes_gateway<br/>for Hermes agents, process<br/>for the local coder]
    end
    subgraph L3[3 Agents]
      A1[CEO agent]
      A2[Research]
      A3[Monitor]
      A4[Maintainer]
      A5[Coder]
    end
    subgraph L4[4 Shared brain]
      F[(Facts: Teable)]
      P[(Prose: Trilium)]
      GIT[(Code: GitLab)]
      SK[Skills: router + references]
    end
    subgraph L5[5 Models]
      FR[Frontier model: CEO only]
      FREE[Free OpenRouter models:<br/>research, monitor, maintainer]
      LOC[Local llama.cpp on GPU:<br/>coder]
    end
    subgraph L6[6 Infrastructure]
      INF[Hypervisors, VMs, LXCs,<br/>NAS, smart home]
    end
    O --> ORG --> TK --> AD --> A1 & A2 & A3 & A4 & A5
    A1 & A2 & A3 & A4 --> L4
    A1 --> FR
    A2 & A3 & A4 --> FREE
    A5 --> LOC
    A1 & A3 & A4 --> INF
```

## Where each agent runs

Every Hermes-based agent (CEO, research, monitor, maintainer) lives in its **own LXC container** on a
Proxmox node, with its own API server, its own config, and its own model choice. Isolation is the first
safety layer: a misbehaving agent can't see another agent's keys or files.

- Paperclip connects to each agent through its **Hermes Gateway** adapter (an HTTP API server the agent
  already exposes), so the agents keep their own memory, skills and tools.
- The **local coder** is not a Hermes agent. It is OpenCode (open-source coding agent) in a container on a
  separate GPU machine, driven by a small Python wrapper registered as a Paperclip `process` adapter.
  The wrapper turns a ticket into an OpenCode session and the session's result back into a comment.
- Everything agents *do* flows through tickets, so Paperclip's ticket history is the audit log.

## Data flow of one task

1. Owner tells the CEO agent what he wants (chat / voice / Telegram).
2. CEO checks the shared brain (index note, Teable row, relevant skill reference), then creates a
   **project + tickets** in Paperclip, one per specialist.
3. Paperclip wakes each assignee through its adapter. A worker reads **its own lessons note** first.
4. Workers do their bounded task and report via `paperclip-task done <ticket> "<result>"` (comment +
   status in one call). Their last line is `LESSON: ...`.
5. CEO reads the comments, **re-verifies on the real system**, and either sends it back or accepts.
6. On acceptance the CEO updates facts (Teable), prose (Trilium), Git if config changed, monitoring, and
   appends the verified lesson to the worker's note.
7. Next time any worker starts a similar ticket it begins with that lesson.

## Design principles

1. **One boss, many specialists.** The CEO agent plans and reviews; it does not do work a specialist can do.
2. **Boundaries by credential, not by prompt.** See [safety](safety-and-guardrails.md).
3. **Facts and prose are different data.** Rows go in a database, reasoning goes in a wiki.
4. **Small always-loaded context, big on-demand context.** The router file stays about 3 KB.
5. **Trust, then verify on the real system.** Reports are claims, not evidence.
6. **Measure before choosing.** Models, routers and settings are chosen with tests, not reputation.
7. **Free by default.** Anything a worker does must run on a free model or local hardware.
8. **Everything reversible.** Snapshots before changes, move-to-trash instead of delete, rollback copies.
