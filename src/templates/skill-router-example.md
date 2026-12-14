---
name: homelab-admin
description: "Use when managing the homelab: Proxmox, LXC, VMs, SSH."
---

# Homelab Admin (ROUTER: read this, then open ONLY the reference you need)

<!--
  This file is deliberately tiny (~3 KB). It is loaded on every homelab task, so every byte costs tokens.
  Long procedures live in references/<topic>.md and are opened on demand.
  The real skill has ~45 reference files and ~10 helper scripts; this is the shape of it.
-->

Facts (inventory, incidents)  -> Teable:  scripts/teable.py list|get|set|add|incident|incidents
Prose (runbooks, preferences) -> Trilium: scripts/trilium.py list|get|put|search   (start at the note "Index (start here)")

## Hard rules (always apply)
- NEVER delete a VM/CT/disk on a guess. State the exact id / name / MAC / disk size, ask "is this the one
  you use?", check that a real backup exists, prefer stop + wait over destroy.
- Never print or paste secrets (env files are mode 600; config files with `password:` are never `cat`'d).
- Anything that is not root-only goes to a worker agent as a ticket.
- Any coding task = the CODING-TASK PROTOCOL (project + tickets), never the CEO agent writing it.
- After ANY infra change: Teable row + incident, Trilium note, monitoring, (Git if config changed).

## Task -> reference file (references/)
- SSH keys / auth failures                    -> ssh-access.md
- apt updates, scheduled checks as routines   -> system-updates.md
- Power on/off of storage + GPU box           -> nas-power.md, ai-server-power.md
- Agents: provisioning, models, gateways      -> hermes-agent-lxc-provisioning.md
- Paperclip org, routines, ticket mechanics   -> paperclip-hermes-agents.md
- Gated access for the maintenance agent      -> harry-gated-access.md
- Disaster recovery (Git + Ansible + backups) -> disaster-recovery-ansible.md
- ... (one line per reference file; the router never contains the procedure itself)
