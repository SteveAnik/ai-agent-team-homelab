# Safety and guardrails

The homelab is production: the household's network, media and smart home run on it. The system is
designed on the assumption that **a model will eventually do something wrong**, so safety never depends
on the model behaving.

## Principle: enforce at the credential, not the prompt

| Agent | Prompt says | The credential / system enforces |
|---|---|---|
| Monitor | "read-only" | Tools are read-only wrappers. No write token exists on its box. |
| Maintainer | "only update and clean up" | Its ssh key can only run a forced command (a gate script). No shell. |
| Researcher | "research only" | No credentials to any system; read-only wiki tool. |
| Coder | "stay in /workspace" | Runs in a container; Git access is a project-limited token; merges need the CEO. |
| Voice assistant | "don't switch these devices off" | Code-level allowlist + denylist **before** the call reaches Home Assistant. |

## Gated ssh

The maintenance agent never has root. His own ssh key is pinned in root's `authorized_keys` with a
**forced command**:

```
command="/usr/local/sbin/gate-guest",no-port-forwarding,no-agent-forwarding,no-X11-forwarding,no-pty ssh-ed25519 AAAA... agent
```

Whatever he types, the server runs the gate script, which sees his request in `$SSH_ORIGINAL_COMMAND`
and decides. Working copies are in [`examples/gates/`](../examples/gates/).

What the gate does:

- **Strict input**: request must match `^[A-Za-z0-9_./ -]+$` (rejects `;`, `$`, backticks) and globbing
  is switched off (`set -f`).
- **Closed command set**: `list | status | disk | health | update | cleanup | trash | purge | vmsnap`.
  Anything else prints `DENIED`.
- **Protected list**: some containers (the orchestrator, the agent's own container, DNS, VPN, the CEO) refuse
  `update`, `cleanup` and `trash`. Read-only `disk` and `health` stay allowed.
- **Snapshot first**: `update` takes a snapshot and **aborts** if it can't confirm it exists.
- **Never delete**: `trash` *moves* a file to a dated trash directory, and `purge` removes it only
  after 14 days. A trash request is refused unless: regular file, not a symlink, under an allowed
  folder, name matches `*.bak *.old *.orig *.tmp rotated-log`, older than 7 days, and not
  secrets, ssh files, database or `.env` files.
- **One script runs everywhere**: `gate-core` is piped into each container (`pct exec ... bash -s`), so
  nothing is installed inside them and the logic exists once.
- **Tested from the agent's own box**: every refusal was exercised from the agent's own machine before
  being declared done. Cases that must print DENIED: update on a protected container, `rm -rf /; echo hi`,
  `cat /etc/shadow`, trash `/etc/passwd`, trash with `..` traversal, trash `authorized_keys`, trash a
  young file. Cases that must succeed: `disk` on a protected container, trash an old test `.bak`.

## Hard-wired rules (each came from an incident)

1. **Never delete a VM, container or disk on a guess.** State the exact id / name / MAC / disk size, ask "is
   this the one you use?", check that a real backup exists, prefer `stop` + wait over `destroy`.
   (See the postmortem in [lessons-learned](lessons-learned.md).)
2. **Never print secrets.** Config files with `password:`/`key:` are never `cat`'d, only structure via
   `grep` with values masked. After one chat leak the credentials were rotated and a detector added.
3. **A bare "sure" or "ok" is not permission to remove anything.** Removals need the exact thing named
   and confirmed, and ambiguous replies get a question, not an action.
4. **Physical results need physical proof.** "The API accepted it" is not "the screen turned on". Tests
   with physical effects run only when the owner is present, and the report says *unverified* otherwise.
5. **Dangerous actions are scripts, not agents.** The NAS power-off has a pre-check, a clean shutdown
   call, a wait until services are dead, then the power cut. It's a fixed script run by the CEO because a
   free-model mistake there would hit the household.
6. **Dry-run for anything that can act.** Live agent tests set `VOICE_DRY_RUN=1`: a free model once
   turned a device on during a model comparison. The dry-run flag now makes every tool call log instead
   of act.
7. **Real shutdown automation stays in test mode** until the owner explicitly enables it (UPS clean
   shutdown exists but runs a test command).
8. **Hard stop on reboot/shutdown commands** from the agent's terminal; the owner restarts machines.
9. **Snapshot or backup before** firewall, VM or reboot work; cluster nodes one at a time; the node hosting
   the CEO goes last.
10. **Free models only for workers, and tell the owner before any paid test.** After any model change, grep
    every agent config for slugs without `:free`.

## Secrets hygiene

- Credentials live in mode-600 env files outside any repository, one per integration.
- Per-agent keys, not shared ones: revoking one agent doesn't affect others.
- The Git sync detects secret-looking lines (case-insensitive: password, token, key, username...) and
  refuses to commit them; sensitive files are encrypted with `ansible-vault`, with the vault password kept
  outside Git.
- Documentation (like this repo) is written with placeholders: no addresses, hostnames or tokens.

## Open hardening items

- Workers' prompts could be fuzz-tested against injection from web pages (the research agent reads the
  open web).
- The owner-facing approval for destructive CEO actions is a convention (rules + review), not a technical
  second-person control.
