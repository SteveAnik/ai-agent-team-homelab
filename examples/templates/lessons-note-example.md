# Example per-agent "Lessons" note (lives in the wiki, ~2 KB max)

Every worker reads its own note BEFORE starting a ticket. The agent can't edit it (its wiki tool is
read-only); it ends its report with `LESSON: ...` and the CEO agent verifies the claim on the real
system before appending it, with a date. Unverified lessons are never saved. The CEO keeps each note
small by merging duplicates and deleting stale lines.

---

**Lessons: Researcher**

Role: research and design briefs. Research only: never change systems.

- Plain text only in briefs: no backticks, no tables (they break when posted through a shell).
- Cite a URL for every claim. Say plainly when unsure.
- Max 2 questions and 6 web searches per ticket (a 6-question ticket timed out at 10 minutes).
- Write prices as "USD 0.15" -- a literal dollar sign got shell-expanded into garbage.
- When asked "which model do you run", read it from your own config. Do not answer from memory.
- (2026-12-05) Quote the live API price, not the cheapest single provider.

**Lessons: Maintainer**

Role: OS patching and disk hygiene via gated ssh. Nothing outside the commands the gate allows.

- Record `docker ps` before and after; report `apt list --upgradable` after the upgrade.
- ONE machine at a time. Never reboot. STOP and report if EXIT != 0.
- If a ticket ends `blocked`, still post the real result in a comment.

**Lessons: Local coder**  (pasted into the ticket by the CEO; this agent has no wiki access)

- Put the model id on line 1. One ticket at a time (one GPU; parallel tickets all stall).
- Give exact, short specs (DOM tree, data shapes). It follows the letter of the spec.
- Big files: put the file on the box, ask for small in-place edits. After the 2nd stall the CEO takes over.
