# Case studies

Three projects the team delivered, each showing the process end to end.

## 1. Wall dashboard (Home Assistant)

**Brief from the owner:** a wall-mounted touch screen: calendars matter most; tap for detail popups;
dark blue/black with one accent colour; modern, "not AI-generic"; no scrolling on the first screen; zero
cut-off text.

**Team flow:** Hermione researched design references and wrote briefs (one font, 4 px grid, one hero element,
thin-weight big numbers, one accent for live state, red only for alerts, line icons only, motion only for
state). Local AI built widgets as web components from exact short specs. Harry ran QA. Terry reviewed,
fixed spec deviations, deployed.

**Architecture:**
- One JS module of own widgets (clock, weather, agenda, status, media, dock, glance, lists), a shared
  `core.js` with design tokens and a base class that re-renders only on state change, and a `layout.js`
  with two layouts (fixed canvas scaled to the screen; single phone column).
- Dashboards were built as **staging dashboards first**; the live one was untouched until approval.
  Backups before the swap.
- A single module resource registered the right way (a "classic js" resource produced a configuration error;
  a "module" resource worked).

**Quality gates (added after the owner caught cut-off text in a photo):**
- Programmatic check: zero clipped / ellipsized / off-screen text across layouts.
- Click test for every tap target.
- Cache-busting deploy + kiosk restart + a real screenshot from the target machine (DPI-aware: an early
  screenshot was a 1024x768 crop of a 2736x1824 screen).
- Report wording: "not seen on the real screen" until a real photo confirms.

**Mistakes that became rules:** v1 of a different dashboard was deployed untested and broke the page
("very broken; the old one worked; work as a real team"), which led to the staging and testing rules.
The CEO wrote CSS himself once as a "draft", which led to the "never builds solo" rule.

## 2. Voice assistant

**Goal:** talk to the house from the wall screen: "Hey Jarvis" wake word, answer anything, control devices.

**Design decisions:**
- Ears and mouth run **on the wall machine** (openWakeWord, faster-whisper `tiny.en`, local TTS); the
  home-automation VM has no speech add-ons.
- **No per-phrase scripts.** The owner's rule: "answer whatever I ask". Fixed Assist sentences stay only as a fast
  first path (time, weather, calendar); everything else goes to an **LLM agent with tools**:
  `find_entities`, `get_state`, `call_service`, `get_calendar` (max 4 tool steps, then a final no-tools call).
- **Free OpenRouter models only**, and *nothing* in the voice path may depend on the GPU box, which is often
  off and reserved for coding.
- **Safety in code, not in the prompt:** a dedicated non-admin voice user with a scoped token (tested:
  state read OK, admin/restart calls refused with 401); the dangerous power switches are removed from
  the built-in assistant's exposure; an allowlist before any service call; off-commands for the storage and
  GPU machines are refused with a spoken reason.

**What went wrong, and the fix:**
- "It responds but gives no answer": the log showed `nospeech after 3.0s`. The silence threshold was too high
  for quiet speech (measured: background 270-500, speech peak 1000-1900). Add numbers to the log line
  *before* guessing; threshold multiplier lowered, end-of-speech window raised so sentences weren't cut.
- Slowness measured per step: speech-to-text was the bottleneck (3.8-4.1 s), HA call ~0 s.
- A "thin" answer ("Your NAS is on") was **thin data, not a dumb model**: the home-automation system only
  knows the NAS as a smart plug. Fix = give the agent a path to the storage system's API, not a
  bigger model.
- A live model test **switched a real device on**. Fix: dry-run flag on every tool, check the logbook after tests.

## 3. Disaster recovery

**Goal ("if something happens I want to spin the lab back up quickly"):** layers, each with one job:

| Layer | Protects |
|---|---|
| Backup server (PBS), nightly | data and whole-machine images |
| Private Git (GitLab) | recipes: compose files, dashboards, HA config, hypervisor guest configs |
| Ansible | redeploy: Docker apps from Git, guests restored from backups (default restores to a *new* id, stopped, NIC link-down, so a restore can't collide with the original) |
| Public registry | only images built in-house |

**Pieces:** an inventory of every host/guest, playbooks for docker apps and for guest restore, a DR runbook
(one app / one guest / one node / the whole site), and a **nightly drift sync** that pulls config from
the live machines and commits **only when something changed**.

**Pitfall (security):** the first sync missed a config file with credentials and pushed it in clear text to
the *private* repo. The detector regex became case-insensitive and includes `username`/`key`; the repo
history was re-initialised and force-pushed; sensitive files are now `ansible-vault`-encrypted with the
vault password stored outside Git; the owner was told to rotate the credentials.

**Pitfall (data loss, recovered):** see the postmortem in [lessons-learned](lessons-learned.md).
