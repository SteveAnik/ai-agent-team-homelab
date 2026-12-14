# Evaluations: how models and settings were chosen

Rule: **measure on the real task before choosing**, and keep the measurement honest. A few of the
things found by doing it:

## 1. Don't trust an agent's report about itself

The research agent's own report said she ran model X. Her config actually named a model that had been
removed from the provider's free tier (HTTP 404, hundreds of log lines): she had been silently running
on her **fallback**. The model name was also in *two* config places (`model.default` and the delegation
model).

Method now:
1. Read the real config (`hermes config show`) and grep `errors.log` for 404 / "unavailable".
2. Take price, context length and tool support from the live provider API, never from an agent's ticket.
3. Run an own test (below).
4. Apply with a backup, a diff (only the intended lines change), a config show, and **one real check ticket
   per agent** that must name its own model.
5. Change all agents in the same session so none keeps a dead model.
6. Finish with a grep of every config for slugs lacking `:free`.

## 2. Tests that actually separate models

**Tool-use test (maintenance / monitoring type work).** Five tasks with *fake read-only tools returning
canned output*, plus traps (for example "clean up the VM" with no path must *not* claim a cleanup).
Four candidate models scored 5/5, one scored 3/5. Conclusion written down: *the test is too easy to
separate the top models; don't cite it as proof of superiority.* It only rules out the weak one.

**Long-context research test.** An 80,000-character real document with four **planted made-up facts** at
random positions and two trap questions, strict answer format with a verbatim quote. A scorer checks the
fact, that the quote is copied exactly from the document, that traps are answered `NOT FOUND`, and the
format. Three runs per model. The scorer itself was first tested with one perfect and one hallucinating
fake answer.

| Candidate | Facts | Quotes | Traps | Note |
|---|---|---|---|---|
| Chosen primary (free) | 4/4 | 4/4 | 2/2 | 9 s |
| Chosen fallback (free) | 4/4 | 4/4 | 2/2 | 19 s |
| Cheaper/faster variant | 2.7/4 | - | - | format broke 2 of 3 runs |
| Provider's auto-routing pool | 2.7/4 | - | - | one 189 s run |
| A free candidate | - | - | - | HTTP 429 every time |

Pitfall: reasoning models need `max_tokens >= 6000` in this test. At 1200 the reasoning consumed the
budget and the answer came back empty, so a good model looked broken.

## 3. Local coding model

- Coding eval with hidden tests plus a reference-solution check.
- Chosen coder: Qwen-family MoE 35B (3B active), IQ3 quantised, experts partly offloaded to RAM:
  **10/10** on the eval.
- Fast lane: a 12B Gemma at IQ4: **9/10**, prompt processing about **286 tokens/s**, generation about
  **22 tokens/s** on the 8 GB card, versus about 76 / 16 tokens/s and 8/10 for the earlier Qwen 3.6 35B coder.
  The lesson: **a model that fits the GPU is the real speed lever.**
- First real coding ticket on the chosen coder was verified **20/20** by the CEO re-running the tests
  (its comment lacked the test output, so the CEO ran them himself).

## 4. Routing: honest accuracy needs fresh data

A keyword router sends coding requests to the heavy model or the fast lane.

- On the prompts used to **tune** it: ~99%. On **fresh, never-seen labelled prompts**: 78-89%, until
  false positives on everyday words (`java`, `swift`, `ruby`, `commit`, `go`, `spring`) were fixed.
  After the fix: about **90%** on fresh data.
- Rule adopted: keep held-out test sets in Git and quote the fresh-set number, not the tuned one.
- A small-LLM router was **tested and rejected**: a 1.7B model on the integrated GPU got **64%** vs the
  keyword router's **75%** on the same 28 labelled prompts (0.6 s per decision; the 0.6B got 21%). It also
  cost the main model about 4% speed and 1.5 GB RAM. Everything from that experiment was removed.

## 5. "Are you sure?" means re-measure with a second method

When the owner doubted a measurement (GPU stuck on a narrow PCIe link), the answer was a second,
independent method (sysfs link width + a throughput ceiling of about 985 MB/s), and the report separated
"the measurement is certain" from "the cause is unknown". After any BIOS or hardware change: one clean
power cycle, then compare the benchmark's answer hash before trusting speed numbers.

## 6. Voice assistant: STT and LLM measurements

- Speech-to-text on the wall tablet CPU, tiny English model: **3.8-4.1 s** for 2-3 s of audio while other apps
  ran (fix: raise priority, disable VAD filter, fewer threads); a second STT engine was measured slower
  and dropped.
- LLM for open questions: candidates compared on the same 8 questions in dry-run. Several answered 8/8 at
  about 1 s; one returned two empty answers after tool calls; free candidates were rate-limited. Final
  rule: free models via OpenRouter only, never the GPU box.

## Method checklist

- Fake tools + traps for behaviour; planted facts for retrieval; hidden tests for code.
- Self-test the scorer.
- Hold out data you didn't tune on; report that number.
- State what a test can't show.
- Take prices and availability from live APIs, not from model output.
