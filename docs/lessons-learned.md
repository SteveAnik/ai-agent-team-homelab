# Lessons learned (honest postmortems)

A team that publishes only its wins isn't learning. These are the real failures, what they cost, and
the rule each produced. Each rule is now in the CEO agent's always-loaded router or in a worker's
lessons note.

## 1. Deleted the wrong VM after an ambiguous "yes delete"

- **What happened:** the owner said "yes delete" about an "old VM". The agent deleted a VM it assumed was
  the old one. It was a *different* VM the owner still used. The nightly backup job didn't cover that
  node, and the disk was purged.
- **Recovery:** the thin-provisioned volume's old metadata was still on disk. A read-only device-mapper
  rebuild of the orphaned metadata, mounted read-only, then `rsync` recovered the data into a rebuilt VM.
  The procedure is now a documented recipe.
- **Rules:** state exact id / name / IP / MAC / size and ask "is this the one you use at <address>?"
  before any destroy; check for a real backup; prefer `stop` + wait over `destroy`; a DHCP-moved IP tells
  you nothing about which machine is which, so match by MAC; extend backup coverage to every node.

## 2. A bare "sure" treated as permission

- **What happened:** the owner replied "sure" to an *offer of a drift report*. The agent stopped and removed
  an application he still used.
- **Rule:** a short affirmative answering an offer of a report is never permission to stop or delete.
  Removals need the exact thing named and confirmed; ambiguous replies get a question, not an action.
  (The app was restored.)

## 3. Secrets in chat and in Git

- **What happened:** the agent displayed a configuration file that contained storage-system credentials,
  and later a sync job committed another such file to a private repository.
- **Fix:** rotate the credentials; case-insensitive secret detector in the sync; history re-initialised;
  encrypted secrets; never `cat` a config that may contain `password:` or `key:` (use `grep` for structure
  with values masked).

## 4. A model test acted on the real house

- **What happened:** comparing free models for the voice assistant, the test used the live `call_service`
  tool and a model turned a real device on.
- **Rule:** `VOICE_DRY_RUN=1` for every test that can call a service; compare device state before and
  after; check the logbook.

## 5. "Verified" from indirect signals

- **What happened:** the agent reported a display-off/on cycle as working because the API accepted the
  command and ssh answered. The screen stayed black with no remote wake.
- **Rule:** physical results need physical confirmation (the owner or a fresh screenshot). Run such tests
  only while the owner is at the screen, and write *unverified* otherwise.

## 6. The CEO built things himself

- **What happened:** asked to restyle a page, the CEO wrote a full stylesheet as a "draft". The owner:
  "use the local server for this kind of coding".
- **Rule:** the CEO plans and reviews; any coding or design goes through tickets, even "preview only".
  Read-only inspection and screenshots are fine before the protocol starts.

## 7. A model silently running on its fallback

- Described in [evaluations](evaluations.md#1-dont-trust-an-agents-report-about-itself): the agent's
  report named a model her config didn't use; the real primary was dead. Rule: read the config and the
  error log, not the agent's answer.

## 8. A stub that looked like success

- A worker's report tool only printed "ok". None of its tickets ever closed. Rule: verify that a worker's
  report tool is the real thing (test ticket whose only job is to call it) before trusting "done".

## 9. Unexplained reboot: "not by me" was a guess

- **What happened:** after all hypervisors rebooted at the same minute, the agent said "it wasn't a
  shutdown by me". The owner hadn't shut anything down either: it was a **power cut**.
- **Rule:** before explaining a reboot, check in order: `last -x reboot shutdown` on every node (same
  minute everywhere = power, not a person), the UPS history in the home-automation system (0 V input =
  mains cut), the gap in the logbook, and the previous boot's journal. Report "power cut" or "unknown"
  with evidence. Afterwards verify recovery yourself (filesystem recovery lines, failed units, guests
  running, quorum, databases). The monitoring agent's after-incident report had said "all good" and
  missed it, so he now gets boot times and failed units in his checks.

## 10. Wrong disk verdict from drive letters

- **What happened:** one failing disk showed as five CRITICAL alerts under different drive letters
  (letters change between boots) and the agent told the owner "two/five bad disks".
- **Rule:** identify disks by **serial number**, match the SMART hour stamps, read per-disk results, and
  say "unconfirmed" until done.

## 11. Smaller process lessons

- `$` in agent output is shell-expanded: write "USD 1.65". (A price of "$1,650" arrived as ",650".)
- Never `pkill -f` / kill-by-name from the agent's own terminal; it matches its own shell. Stop a background
  job through the process manager.
- A model's config can contain a *dead* slug in more than one place; edit all of them.
- A fresh-data measurement beats a tuned-data measurement every time (routing accuracy 99% vs ~90%).
- Keep scripts in a permanent directory, never `/tmp`.
- Replies to the owner must be **short**; detail belongs in the wiki and Git. (He asked for this twice.)

## Later lessons (iteration 2)

- **The CEO kept doing the work itself, three times, after being told not to.** Writing the rule down was not
  enough; the fix was a short **delegation gate** at the top of the always-loaded router: "decide who owns the
  task before doing anything; the CEO does only root-only work and review; file the ticket first". It also
  says never to open a reply with an apology for repeating the mistake.
- **A ticket that is too big times out silently.** Keep every worker ticket to one task under ten minutes.
- **A list call can silently truncate** (see [oversight-and-sweeps](oversight-and-sweeps.md)).
- **A gate that does not print something makes the agent blind to it.** Two agents "completed" a ticket
  without ever seeing the data. Extend the fixed report instead of widening access.
- **Do not test a switch on the only live path.** A test of whether a fixed debug port survives
  the wireless-debug toggle closed the only remote connection to a wall device and needed the owner's hands
  to recover. Redundancy (two independent control paths for the same device) is what saved the feature.
- **Per-user UI limits are not security.** A home-automation server has no per-user entity
  permissions. Hiding every page except one for a given user is a UI convenience, and the docs say so.
  Also: the per-user "default dashboard" setting only worked once the correct key name was found by reading
  the frontend bundle, because the documentation and the first guess were wrong.
- **Renaming agents is a multi-system change.** A rename touched the org chart, the runtime profile, the
  gateway service, a port forwarder, a stored secret, helper scripts, three knowledge stores and the router.
  Do it as a checklist, and keep a "names changed" note so old text is not misread.

## What the pattern shows

Almost every failure was an agent acting on an **assumption** (which VM, what "sure" meant, whether the
screen was on, who rebooted). The fixes are about forcing a *check* between the assumption and the
action, and about making the system refuse by construction where a check can't be trusted to a model.
