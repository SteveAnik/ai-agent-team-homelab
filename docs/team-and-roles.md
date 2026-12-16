# Team and roles

## The org chart (Paperclip company)

```mermaid
flowchart TB
    O([Owner]) --> T
    T[Terry<br/>CEO and infrastructure owner]
    T --> HG[Hagrid<br/>Helper and team health]
    T --> HE[Hermione<br/>Research and knowledge]
    T --> L[Dobby<br/>Coding agent, local GPU]
    HG --> R[Ron<br/>Monitoring and verification<br/>read-only]
    HG --> HA[Harry<br/>Fleet updates and maintenance]
    R --> W[7 Watch agents<br/>one per machine, read-only]
    HA --> K[2 Keepers<br/>library audits, read-only]
```

In Paperclip each agent has a **role** (ceo, researcher, devops, engineer...), a **title**, a **capabilities**
text, a **reports-to** link, and an adapter that says how to wake it. Roles and instructions can be set
in the UI or directly in its database. The org chart isn't decorative: reports-to decides who reviews
whose tickets.

## Who does what

### Terry: CEO / infrastructure owner
- Plans, writes tickets, reviews every result, sends work back until it meets the bar, approves and
  deploys. **Sole merger** of agent-written code.
- Does only what needs root or his own access: hypervisor snapshots and backups, DNS/firewall, a few
  protected power operations.
- Owns the shared brain: updates Teable, Trilium, Git, monitoring after every change.
- Never builds solo. Even a CSS tweak becomes a ticket. (This rule exists because he once did it himself and
  the owner corrected him.)
- Never assigns a ticket to his *own* agent record. That wakes a second Terry session that repeats the work.

### Hermione: research and knowledge
- All web research, benchmarks, price checks and design briefs go through her. The CEO files the ticket
  *before* searching on his own.
- Limits per ticket: max 2 questions, max 6 searches, short answer. A 6-question ticket timed out.
- Findings are fact-checked by the CEO afterwards against live APIs (for example model prices from the
  OpenRouter models endpoint, file sizes from the Hugging Face API), because her numbers sometimes arrive
  garbled.

### Ron: monitoring and verification (read-only)
- Takes a BASELINE before a change and an AFTER check; reports a diff.
- Read-only tools only: monitoring API, metrics, backup status.
- His reports are re-checked: once he reported 37 monitors where the database held 32.

### Harry: fleet updates and maintenance
- OS patching (`apt upgrade`, never dist-upgrade, never reboot), disk reports, safe cleanup of VMs and
  containers.
- Reaches machines only through **forced-command ssh gates** (see
  [safety](safety-and-guardrails.md#gated-ssh)). He holds no root credentials.
- Staged trust: report-only first, real deletions enabled only after the owner saw the report.

### Dobby (local AI): coder
- Renamed from "Local AI" in the latest iteration; older documents in this repo still say "Local AI" for the same agent.
- OpenCode + llama.cpp on a separate GPU machine. Writes code in a sandbox directory, runs and tests it,
  returns a summary.
- Delivers via branch + merge request; Terry reviews and merges. See
  [local-coding-agent](local-coding-agent.md).

### Hagrid: personal helper and team health
- A small paid model (Haiku class) running as its own Hermes profile with a tiny toolset (terminal, files,
  skills, notes) and no browser, web, code execution or scheduled-job tools. Its instructions forbid ssh,
  secrets and configuration changes. These are soft limits, and the CEO spot-checks its writes.
- Does the repeat jobs the CEO should not spend tokens on: logging each change to the fact database and the
  wiki, creating exact tickets, formatting short reports.
- Owns **team health** for Ron, Harry and the nine sub-agents under them: a scheduled routine runs a
  deterministic sweep (see [oversight-and-sweeps](oversight-and-sweeps.md)) and the helper alerts the owner
  only when something is stuck. It reports; it never restarts or fixes.
- Its first test was a one-line ticket (write one incident row), then verified by the CEO reading the
  database. It knows the owner and the homelab from two short memory files and looks details up on demand.

### Sub-agents under Ron and Harry
- **Watch agents** (one per machine: three hypervisor nodes, backup, NAS, network, AI box) and **Keepers**
  (one each for the movie and TV libraries). Each is a real Paperclip agent with its own Hermes profile
  and a different free model. They read a fixed report from a forced-command gate and interpret it. They
  hold no keys and no shell. Anything they cannot see through the gate they must report as "cannot access".

## Why this split

- **Capability matching.** Research needs web access and breadth; maintenance needs narrow powers and
  discipline; coding needs a GPU; a CEO needs judgment. One agent with everything would be both
  expensive and dangerous.
- **Cost.** Only the CEO and the small helper run on paid models; the workers do bounded, checkable tasks that free models
  handle when the ticket is well written.
- **Blast radius.** A mistake by a free-model worker is bounded by its credential, and the CEO's
  review catches it before it matters.

## Paperclip mechanics worth knowing

- **Adapters.** Hermes agents connect through the `hermes_gateway` adapter (HTTP to the agent's API
  server). The local coder uses the generic `process` adapter running a wrapper script.
- **Routines** = cron-like triggers that create tickets (for example a morning status brief, a bi-weekly soft
  update check, a monthly deep check). Used *instead of* cron jobs, so every scheduled action
  is visible and auditable as a ticket.
- **Reporting.** Agents report via `paperclip-task done|comment <ticket> "text"`, which finds the agent's
  active run id, posts the comment and sets the status. Models don't reliably pass the run header
  Paperclip requires; the wrapper does it for them. See `src/paperclip/paperclip-task.py`.
- **Gotchas found while connecting agents:**
  - The gateway adapter refuses plain `http://` to non-loopback hosts; a loopback `socat` forwarder per
    agent solved it.
  - Each agent needs its own Paperclip API key to post results; board-level tokens are for the CEO.
  - A tool that merely prints "ok" looks like success. One worker's report tool was such a stub, so none
    of its tickets ever closed, until the real script replaced it and a test ticket proved it.
