# Team and roles

## The org chart (Paperclip company)

```mermaid
flowchart TB
    O([Owner]) --> T
    T[Terry<br/>CEO and infrastructure owner]
    T --> H[Hermione<br/>Research and knowledge]
    T --> R[Ron<br/>Monitoring and verification<br/>read-only]
    T --> HA[Harry<br/>Fleet updates and maintenance]
    T --> L[Local AI<br/>Coding agent, local GPU]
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

### Local AI: coder
- OpenCode + llama.cpp on a separate GPU machine. Writes code in a sandbox directory, runs and tests it,
  returns a summary.
- Delivers via branch + merge request; Terry reviews and merges. See
  [local-coding-agent](local-coding-agent.md).

## Why this split

- **Capability matching.** Research needs web access and breadth; maintenance needs narrow powers and
  discipline; coding needs a GPU; a CEO needs judgment. One agent with everything would be both
  expensive and dangerous.
- **Cost.** Only the CEO runs on a paid model; the workers do bounded, checkable tasks that free models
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
  Paperclip requires; the wrapper does it for them. See `examples/paperclip/paperclip-task.py`.
- **Gotchas found while connecting agents:**
  - The gateway adapter refuses plain `http://` to non-loopback hosts; a loopback `socat` forwarder per
    agent solved it.
  - Each agent needs its own Paperclip API key to post results; board-level tokens are for the CEO.
  - A tool that merely prints "ok" looks like success. One worker's report tool was such a stub, so none
    of its tickets ever closed, until the real script replaced it and a test ticket proved it.
