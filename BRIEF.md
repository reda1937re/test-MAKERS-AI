# Take-Home Assignment: Automated Data Insights for Agro-Industry Ops

**Time budget:** 24 hours from receipt, but this should take roughly
4-6 focused hours. We are not evaluating how many hours you put in — a
tight, well-reasoned submission beats a sprawling one.

## Context

You're contracted to help **Verdalia Growers**, a fictional export-oriented
agro-industry operator, move from static weekly reports to something closer
to an automated insights tool. Verdalia runs a handful of greenhouses, open
fields, and a central packing station. Ops management wants to understand,
in near-real-time and without waiting on an analyst, things like:

- Which sites are under- or over-performing, and *why*
- Where quality problems are emerging, and whether they trace back to a
  known operational cause
- Whether shipment/logistics issues are one-offs or a pattern
- Answers to ad-hoc questions a non-technical ops manager might ask

All data in this assignment is **synthetic** — it was generated for this
exercise, it does not describe a real company, and no real client data is
involved anywhere in this task.

## The kinds of insight we expect

"Produce insights" is deliberately how ops would phrase this to you in real
life — vague. But so you're not guessing what we're grading, your tool
should be able to produce all five of these, concretely:

1. **Descriptive** — a per-site KPI summary for the report period: yield
   trend, quality/rejection rate, delivery reliability. This is the
   baseline "what happened" layer everything else sits on.

2. **Diagnostic (root cause)** — for the clearest anomaly you find, explain
   *why*, not just that it happened. A correct diagnostic insight traces
   back to something specific in `data/notes/` (a dated note, a ticket
   number) — not a guess that merely sounds plausible. We expect at least
   one of these; two is stronger.

3. **Threshold/rule-based alert** — `data/notes/quality_grading_SOP.md`
   states an explicit escalation rule: if a site's 7-day rolling rejection
   rate exceeds 15% of inspected volume, it should be flagged for
   root-cause review. Implement this rule as an actual computation over
   `quality_inspections.csv` and report which site(s), if any, are
   currently breaching it, and since when. This one has an exact right
   answer — it's here so we can check whether your tool computes things
   correctly, not just whether it writes plausible prose.

4. **Comparative** — compare a site against a meaningful baseline: another
   site growing the same crop, or its own earlier period. ("Is GH-2 worse
   than GH-1, given they grow the same crop?")

5. **Prescriptive** — given everything above, what should ops fix first?
   Rank the issues you found by estimated impact/urgency and say why.

Your ad-hoc Q&A (see below) can double as the vehicle for some of these —
e.g. one of your 3-5 questions can be "which sites are currently breaching
the quality escalation threshold?" We care that all five categories are
demonstrated somewhere in your output, not that they're five separate
disconnected sections.

## What you're given

In `data/`:

- `sites.csv` — the 6 sites (greenhouses, farms, packing station) and their
  primary crop
- `production_logs.csv` — daily yield, temperature, humidity per site (90
  days)
- `quality_inspections.csv` — per-batch inspection records with rejection
  reason codes
- `shipments.csv` — outbound shipments from the packing station, with
  delivery status and delay days
- `notes/` — a small set of **unstructured** documents: agronomist field
  notes, a maintenance/incident log, a quality-grading SOP, and a company
  overview. These are written the way real field notes are: informal,
  sometimes vague on dates, not perfectly structured.

The structured data and the unstructured notes are related — some of what
shows up as a number in the CSVs has its explanation only in the notes.
That's intentional and mirrors the real situation: the "why" behind a metric
often lives in text, not in a table.

## What we want you to build

An automated pipeline/tool — however you choose to architect it — that takes
this data and produces the five kinds of grounded insight above, not just
raw numbers. Package the output as:

1. **A short natural-language report** (weekly or whole-period, your call)
   covering yield, quality, and shipment performance across sites — this is
   mainly your vehicle for the descriptive, diagnostic, and prescriptive
   insights.
2. **Answers to 3-5 ad-hoc natural-language questions** a non-technical ops
   manager might plausibly ask — your vehicle for the comparative and
   threshold/alert insights, and a chance to show the tool handles
   questions you didn't specifically pre-script. You can invent the
   questions or use these:
   - "Which site had the worst quality this month, and what's going on there?"
   - "Which sites are currently breaching the quality escalation threshold, and since when?"
   - "Are our shipment delays a one-off or a pattern?"
   - "Did the heatwave in April actually affect yield?"
   - "What should ops prioritize fixing first?"

   Show the actual transcript/output for both — not just a description of
   what the tool *could* do.

## Architecture — up to you

We're deliberately **not** prescribing a tech stack. Use whatever LLM
provider, framework (LangChain, LlamaIndex, a bare API client, an agent
framework, no framework at all), and data approach (pure SQL/pandas, RAG
over the notes, a hybrid, a multi-step agent) you think best fits the
problem. Part of what we're evaluating is *whether the choice makes sense
for the problem*, not whether you picked a specific tool.

If you use an LLM API, you're welcome to use whatever key/account you have
access to (e.g. a free tier) and keep usage minimal — this task does not
require expensive API usage to complete well.

## Deliverables

Please submit:

1. **Code** — runnable, with a short `README.md` explaining:
   - Your architecture and why you chose it (esp. structured vs.
     unstructured handling)
   - How to run it
   - Key assumptions you made and any tradeoffs
2. **Example outputs** — the actual generated summary report + the 3-5
   Q&A transcripts, as plain text/markdown output (not just "trust me, it
   runs").
3. **"If I had more time" section** — a few bullet points on what you'd
   improve, harden, or do differently with more time. This is checked, not
   optional — we care about your self-awareness of gaps as much as the
   working code.

Submit as a zip or a link to a repo (public or with access granted).

## How this will be evaluated

Roughly in this order of importance:

1. **Grounding, not hallucination** — do the insights actually trace back
   to real data/notes, or are they plausible-sounding fabrication? We will
   spot-check specific claims against the source data.
2. **Correct requirement interpretation** — did you understand what "an
   insight" means for a non-technical ops audience, from a loosely-specified
   brief, without needing every detail spelled out?
3. **Design judgment** — was the RAG/SQL/hybrid/agent decision reasoned
   about and justified, appropriate to the problem, rather than a default
   reach for whatever's trendy?
4. **Engineering hygiene** — basic error handling, clarity of code,
   reasonable structure. We are not expecting production-grade polish in
   24 hours.
5. **Communication** — could a non-engineer reading your README and outputs
   trust and act on them?

We are explicitly *not* scoring on: framework choice for its own sake, UI
polish, or sheer volume of features.

## Questions

If anything in this brief is ambiguous, make a reasonable judgment call and
document the assumption in your README — figuring out what's actually
needed from a loosely-specified brief is itself part of what we're
assessing.
