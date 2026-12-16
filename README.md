# AI Agent Team: a multi-agent "company" that runs a real homelab

> A team of AI agents (a CEO, a helper that watches the team, three specialists, a local coder and nine
> narrow sub-agents) with defined roles, a shared memory, ticket-based delegation, hard safety gates and
> measured evaluations. They run a production home network that a household depends on.

This repo documents **how the team works**, not the homelab's configuration. It is the architecture,
the operating rules, the safeguards, the measurements and the mistakes. It also includes the sanitized
glue code, so you can replicate the pattern.

**Author:** Steve Adhikari ([@SteveAnik](https://github.com/SteveAnik)) designs the system, sets the
rules, approves the work and does the hardware. The CEO agent ("Terry") drafted this documentation from
the team's own knowledge base.

---

## The idea in one picture

```mermaid
flowchart TB
    H([Human owner<br/>sets direction, approves, does hardware])
    subgraph PC[Paperclip: the org chart + ticket system]
      CEO[Terry<br/>CEO agent: plans, reviews,<br/>root-only work, final merge]
      HG[Hagrid<br/>helper: logging, ticket sweeps,<br/>owns team health]
      R[Ron<br/>monitoring, read-only]
      MT[Harry<br/>patching and cleanup<br/>behind gates]
      HE[Hermione<br/>research]
      C[Dobby<br/>coding agent on a<br/>local GPU box]
      W[7 Watch agents<br/>one per machine, read-only]
      K[2 Keepers<br/>arr library audit, read-only]
    end
    subgraph KB[Shared brain]
      T[(Teable<br/>facts + incident log)]
      TR[(Trilium wiki<br/>prose, rules,<br/>per-agent lessons)]
      G[(GitLab<br/>config as code,<br/>DR, agent code)]
    end
    INF[Homelab: Proxmox, VMs, LXCs,<br/>NAS, Home Assistant, dashboards]

    H <--> CEO
    CEO -- tickets --> HG & HE & C
    HG --- R & MT
    R --- W
    MT --- K
    R & MT & W & K & HE & C -- results + LESSON line --> CEO
    HG -- sweeps tickets, runs, downloads --> PC
    HG -- alerts only on real problems --> H
    CEO -- writes --> T & TR & G
    MT -- forced-command ssh gates --> INF
    R -- read-only APIs --> INF
    CEO -- root-only work --> INF
    C -- builds code, merge request --> G
```

## What makes it different from "a chatbot with tools"

| Problem in multi-agent systems | What this team does about it | Doc |
|---|---|---|
| Agents forget and repeat mistakes | Shared brain in 3 layers + a verified **lessons loop** | [shared-brain](docs/shared-brain.md) |
| Nobody knows who does what | Org chart in Paperclip: CEO + 4 specialists, one ticket per task | [team-and-roles](docs/team-and-roles.md) |
| Agents drift or improvise | Ticket template: objective / output / tools / boundaries / finish condition | [workflow](docs/workflow.md) |
| Prompts can be ignored | Boundaries enforced by credentials: read-only tokens, forced-command ssh gates, protected lists | [safety](docs/safety-and-guardrails.md) |
| "It said it worked" | The CEO re-verifies every report on the real system | [workflow](docs/workflow.md) |
| Model choice by vibes | Own evals with planted facts, traps, held-out sets | [evaluations](docs/evaluations.md) |
| Token cost | Tiny always-loaded router (~3 KB), details on demand; free models for every worker | [shared-brain](docs/shared-brain.md) |
| Hardware limits (one 8 GB GPU) | Local coding agent with timeouts, stall rules, measured routing | [local-coding-agent](docs/local-coding-agent.md) |
| Disasters | Git + Ansible + backups, recoverable runbook; a real recovery of a mistakenly deleted VM | [lessons-learned](docs/lessons-learned.md) |

## The team

| Agent | Role | Runs on | May touch |
|---|---|---|---|
| **Terry** | CEO: plans, writes tickets, reviews, root-only work, merges | Frontier model | Everything, but delegates by rule |
| **Hagrid** | Personal helper: change logging, ticket and agent-health sweeps, alerts | Small paid model (Haiku class) | Teable/Trilium logging scripts and read-only Paperclip. No SSH, no infrastructure |
| **Hermione** | Research and design briefs | Free OpenRouter model | Web + wiki (read-only). No systems |
| **Ron** | Monitoring and verification (leads 7 per-machine Watch agents) | Free OpenRouter model | Read-only monitoring APIs |
| **Harry** | OS patching, disk hygiene (leads 2 library Keepers) | Free OpenRouter model | ONLY what his forced-command gate allows |
| **Dobby** | Writes code (OpenCode + llama.cpp) | Local GPU, quantised open model | A sandbox directory, nothing else |

Standing rule: **every worker agent uses a free or local model**. The only paid components are the CEO
and the small helper, whose jobs are judgment and glue. Cost is a design constraint.

New in the latest iteration: a **team-health layer**. A helper agent runs a deterministic sweep twice a
day over the ticket system, the agents' run history and the download queue, and messages the owner only
when something is genuinely stuck. See [oversight-and-sweeps](docs/oversight-and-sweeps.md).

## Case studies (things the team actually built)

- [Home Assistant wall dashboard + voice assistant](docs/case-studies.md): custom web-component UI,
  LLM-with-tools voice agent with a code-level safety allowlist.
- [Local LLM coding box](docs/local-coding-agent.md): keyword router at about 90% accuracy on fresh prompts,
  a measured rejection of a small-LLM router, and ticket-size findings.
- [Disaster recovery](docs/case-studies.md#3-disaster-recovery): Git, Ansible and PBS; nightly drift sync.
- [Fleet patching with an agent that cannot go rogue](docs/safety-and-guardrails.md#gated-ssh).

## Skills this demonstrates

Multi-agent orchestration, agent safety and least privilege, knowledge management for LLMs, evaluation
design, prompt and ticket engineering, local LLM serving (llama.cpp, MoE offload, quantisation),
Proxmox/LXC/Docker operations, Home Assistant, Ansible/GitLab DR, incident postmortems.

## Repo map

```
docs/
  architecture.md          how the pieces connect
  shared-brain.md          Teable + Trilium + Git + skills + memory, and the lessons loop
  team-and-roles.md        agents, boundaries, Paperclip mechanics
  oversight-and-sweeps.md  how the team is watched: stuck-ticket sweep, false "done" detection
  workflow.md              ticket lifecycle, review loop, coding protocol
  safety-and-guardrails.md least privilege, gates, dry runs, rules born from incidents
  evaluations.md           how models were chosen, with numbers
  local-coding-agent.md    GPU box, router, wrapper, stall rules
  case-studies.md          dashboard, voice assistant, disaster recovery
  lessons-learned.md       honest postmortems
  replicate-this.md        build your own, step by step
src/
  gates/                   forced-command ssh gate scripts (sanitized, working)
  paperclip/               ticket wrapper for the local coder + `paperclip-task` report tool
  knowledge-base/          Teable + Trilium helpers (read-only variant for workers)
  templates/               ticket, lessons note, router skill, worker SOUL.md
  helper/                  the team-health sweep script (sanitized, working)
```

## Built with

[Hermes Agent](https://github.com/NousResearch/hermes-agent) (agent runtime),
[Paperclip](https://github.com/paperclipai/paperclip) (org chart + tickets),
[Teable](https://github.com/teableio/teable), [Trilium](https://github.com/TriliumNext/Trilium),
GitLab, [OpenCode](https://github.com/anomalyco/opencode),
[llama.cpp](https://github.com/ggml-org/llama.cpp), OpenRouter, Home Assistant, Proxmox VE,
Uptime Kuma, Ansible.

## About this repo

It is **public and sanitized**: no addresses, credentials, hostnames or personal data. Names such as
"Terry" and "Harry" are the agents' real names in the team. Numbers are from real runs; where a result
is unverified or open, the docs say so. See [SECURITY-NOTES.md](SECURITY-NOTES.md).

License: MIT.
