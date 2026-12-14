# Replicate this

A reproducible recipe for the pattern. You can scale it down: it works with two agents and a single
server. Prerequisites: a Proxmox host (or any VM/container runtime), a free OpenRouter key, and about a
weekend.

## 0. Pick your pieces

| Need | Used here | Alternatives |
|---|---|---|
| Agent runtime | [Hermes Agent](https://github.com/NousResearch/hermes-agent) | any agent that exposes an HTTP API |
| Org chart + tickets | [Paperclip](https://github.com/paperclipai/paperclip) | Linear/GitHub Issues + webhooks |
| Facts DB | [Teable](https://github.com/teableio/teable) | Baserow, NocoDB, SQLite |
| Wiki | [Trilium](https://github.com/TriliumNext/Trilium) (ETAPI) | any wiki with a token API |
| Code + DR | GitLab | GitHub |
| Local coder | [OpenCode](https://github.com/anomalyco/opencode) + [llama.cpp](https://github.com/ggml-org/llama.cpp) | any OpenAI-compatible server |

Choose a wiki and a database with a **token API**. One wiki candidate was dropped because it only had a
cookie-login internal API and silently dropped content on update.

## 1. Provision one container per agent

Give each agent its own LXC/VM: OS user, its own config, its own API server, its own model, its own
secrets. Name roles clearly (CEO, researcher, monitor, maintainer).

## 2. Connect them to the ticket system

1. Create a company and a project in Paperclip.
2. Attach each agent with the Hermes Gateway adapter (base URL + that agent's API key).
   If the adapter refuses plain HTTP to a non-loopback host, run a small `socat` forwarder on the
   Paperclip machine, one loopback port per agent.
3. Set role, title, capabilities and reports-to for each agent.
4. Mint a Paperclip API key per agent and give the agent `paperclip-task`
   ([`examples/paperclip/paperclip-task.py`](../examples/paperclip/paperclip-task.py)) so it can close its own
   tickets. Test with a ticket whose only job is to call it.

## 3. Build the shared brain

1. Teable: tables **Assets**, **Incident Log**, **Context Map**.
2. Trilium: notes **Index (start here)**, **About the owner**, **Runbooks**, **Services**, one
   **Lessons: <agent>** per agent.
3. Install [`kb_teable.py`](../examples/knowledge-base/kb_teable.py) and
   [`kb_trilium_rw.py`](../examples/knowledge-base/kb_trilium_rw.py) on the CEO; give workers the
   **read-only** variant ([`kb_trilium_ro.py`](../examples/knowledge-base/kb_trilium_ro.py)).
4. Write the router skill ([`skill-router-example.md`](../examples/templates/skill-router-example.md))
   and keep it small. Put procedures in reference files.
5. Keep agent memory minimal: pointers and must-always rules.

## 4. Draw the boundaries in credentials

- Monitor: read-only tokens only.
- Maintainer: forced-command ssh gate ([`examples/gates/`](../examples/gates/)); test every refusal from
  the maintainer's own machine.
- Researcher: no credentials to systems.
- Coder: sandbox directory, project-limited Git token, merges by the CEO only.
- Put the dangerous operations in **scripts** the CEO runs.

## 5. Make tickets small and checkable

Use [`ticket-template.md`](../examples/templates/ticket-template.md). Every ticket ends with a
`LESSON:` line. The CEO verifies and appends lessons to the worker's note.

## 6. Add the local coder (optional)

1. llama.cpp server with an OpenAI-compatible API; OpenCode server in a container.
2. Register the wrapper ([`opencode-agent.py`](../examples/paperclip/opencode-agent.py)) as a Paperclip
   `process` adapter.
3. Add a stop rule, a per-ticket timeout and session abort, and test with a `SIZE: small` ticket and a
   `TIMEOUT: 120` ticket on an oversized task.

## 7. Measure

Before settling on a model, run the tests in [evaluations](evaluations.md): fake-tool traps, planted-fact
retrieval, hidden-test coding evals, held-out routing prompts.

## 8. Make it recoverable

Git for config, backups for data, an Ansible restore that defaults to a *new* id, a runbook, and a
nightly drift sync that commits only on change and refuses secret-looking lines.

## Checklist before you let it touch anything real

- [ ] Every worker credential is the least privilege that works
- [ ] A gate refusal test list exists and passes
- [ ] Destructive operations are moves, snapshots or scripts, never raw commands
- [ ] Tests that can act have a dry-run switch
- [ ] "Done" requires verification on the real system
- [ ] Lessons are saved only after verification
- [ ] Secrets never appear in git, logs or chat
