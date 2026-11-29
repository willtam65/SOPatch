# SOPatch

SOPatch keeps Confluence SOPs in step with product changes. When a Jira release
ships, or an issue is labelled as a policy or process change, it works out which
SOPs the change affects, drafts edits to the sections that are now out of date,
and puts them in a review queue. Nothing is written to Confluence until someone
approves it.

[![CI](https://github.com/willtam65/SOPatch/actions/workflows/ci.yml/badge.svg)](https://github.com/willtam65/SOPatch/actions/workflows/ci.yml) ![version](https://img.shields.io/badge/version-0.2-blue) ![Python](https://img.shields.io/badge/python-3.12-green) ![evals](https://img.shields.io/badge/tagger%20eval-20%20cases-informational)

![SOPatch after a Jira release, with the flagged SOPs and a link to the review](docs/demo.png)

## How it works

```mermaid
flowchart LR
  J["Jira: version released<br/>or labelled issue"] -->|webhook| T["Tagger · Haiku<br/>which SOPs are affected"]
  C[("Confluence SOPs")] --> T
  T --> A["Analyzer · Sonnet<br/>draft section rewrites"]
  A --> G{"Grounding guard<br/>quote exists in source?"}
  G -->|no| X["drop the edit"]
  G -->|yes| R["Review queue<br/>+ audit trail"]
  R --> H["Human approves"]
  H --> P["Push to Confluence<br/>with version tracking"]
```

1. Jira posts to `/webhook/jira` when a version is released or an issue gets one
   of the trigger labels. You can also paste a release note into the app.
2. Haiku extracts tags from the change, and a token-aware matcher compares them
   with each SOP's Confluence labels.
3. For each matched SOP, Sonnet proposes edits to the sections the change makes
   outdated. Every edit quotes the text it replaces.
4. The grounding guard drops any edit whose quoted text isn't in the SOP. It is a
   string comparison in `core/grounding.py` that runs after the model replies, so
   an edit to text that doesn't exist never reaches a reviewer.
5. The run is saved, and a reviewer gets a link to approve or reject it.
   Approving pushes each SOP to Confluence with version tracking. Each step is
   logged, so an edit can be traced from the Jira issue to whoever approved it.

## Stack

Python and Flask, the Claude API (Haiku for tagging, Sonnet for analysis), the
Confluence REST API, SQLite for the review queue, and plain JavaScript in the
browser. The analysis step uses a forced tool call and the content gate uses
structured outputs, so both return JSON that is validated before it is used.

## Evaluation

Choosing which SOPs a change affects is a set prediction problem, so the tagger is
scored with precision and recall against hand-labelled cases in `evals/`.

```bash
python -m evals.run_eval --dry-run   # validate the dataset, no API key needed
python -m evals.run_eval --live      # real metrics (needs ANTHROPIC_API_KEY)
python -m evals.run_eval --replay    # re-score saved model outputs, no API calls
```

The first version matched tags to labels by exact string, and the eval caught it
missing real cases: the model extracted `weekly-cx-reporting` where the label was
`weekly-reporting`. A token-aware matcher (`core/matching.py`) fixed those. These
numbers replay the same saved model outputs on the original 14 cases, so the
matcher is the only thing that changed:

| Matcher | Precision | Recall | F1 | Exact-match |
| --- | --- | --- | --- | --- |
| Exact string | 1.00 | 0.81 | 0.90 | 12/14 |
| Token-aware | 1.00 | 1.00 | 1.00 | 14/14 |

On the full set of 20 cases a single live run moves by a case or two, so these
are eight runs per model, taken on 2026-11-28:

| Tagger model | Precision | Recall | F1 (range) | Exact-match (mean) |
| --- | --- | --- | --- | --- |
| Haiku 4.5 | 0.99 | 0.93 | 0.96 (0.92 to 1.00) | 18.5/20 |
| Haiku 5.5, low effort (used) | 0.96 | 0.96 | 0.96 (0.90 to 1.00) | 18.5/20 |

They tie on F1 and fail on different cases. Haiku 4.5 missed the case where an SOP
had been renamed in 7 of 8 runs, and Haiku 5.5 never missed it. Haiku 5.5 flagged
the triage SOP for the chatbot launch note in 7 of 8 runs; the gold label says
triage is unaffected, but chat escalations do land in the triage queue, so I'd call
that one arguable. I went with Haiku 5.5 because a missed stale SOP costs more than
an extra one in the review queue, and its list price per token is a tenth of
Haiku 4.5's.

The SOP labels in the eval are fixed fixtures, so the numbers say how well each
model's tags overlap one set of labels. In a real install `setup_tags.py` writes
the labels with the same model. I also tried a version of the tagger that used
structured outputs with a reworded prompt. It scored lower on Haiku 5.5 (F1 0.93
over six runs), so the tagger still asks for a plain JSON array.

### Content gate

Labels miss SOPs whose wording drifted away from the tags. At a few dozen SOPs a
vector index is more than the problem needs, so there is an optional second pass
(`SOPATCH_CONTENT_GATE=1`, or `run_eval --gate`) that gives the model the content
of the SOPs the labels missed and asks which ones the change affects.

| Matching (Haiku 5.5) | Precision | Recall | F1 | Runs |
| --- | --- | --- | --- | --- |
| Label match (default) | 0.96 | 0.96 | 0.96 | 8 |
| Label match + content gate | 0.88 | 1.00 | 0.93 | 3 |

The gate found every stale SOP in all three runs, but it also flagged SOPs that
didn't need changes and its F1 is lower, so it is off by default. It is much better
on Haiku 5.5 than it was on Haiku 4.5, where single runs gave a precision of 0.68
and 0.70. Scoring is pure and unit-tested, so CI runs it without an API key.

### Cost and the analysis step

Tagging runs on Haiku and only the section analysis runs on Sonnet. When the work
was first split this way instead of running everything on Opus, token cost fell by
about 75%, and the tagger eval showed no drop.

The analysis step has no eval yet. It moved from Sonnet 4.6 to Sonnet 5 in
September after a live check on one SOP. In November I tried Sonnet 5.5 on the
three demo SOPs, two runs each. It flagged the same sections as Sonnet 5 on two of
them and a different set on the third, which isn't enough to justify a switch, so
analysis stays on Sonnet 5. Sonnet 5.5 also rejects the forced tool call the
analyzer uses, so moving to it means rewriting that call and comparing the output
again.

## Setup

```bash
git clone https://github.com/willtam65/SOPatch.git
cd SOPatch
pip install -r requirements.txt
cp .env.example .env
# Fill in your credentials in .env
python3 app.py
```

Open `http://localhost:5001`.

## Demo mode

Demo mode runs the whole workflow on sample data in `data/`, with no API keys and
no calls to Anthropic or Confluence.

```bash
SOPATCH_DEMO=1 python3 app.py
```

Then open `http://localhost:5001`, or leave the variable unset and visit
`http://localhost:5001/?demo=1`.

You can analyze the sample release note, see each flagged section marked up
with the drafted edit, and reach the push step. The release note is fixed,
Refine is disabled because it needs a live model, and the Confluence push shows
a notice instead of sending anything. With credentials set and demo mode off, the app runs
against your real Jira and Confluence.

## Jira trigger

Point a Jira webhook at `POST /webhook/jira`. When a version is released, or an
issue is labelled `policy-change`, `process-change` or `sop-update`, SOPatch reads
the change note (including Jira Cloud's ADF format), runs the analysis and
notifies a reviewer. The notification goes to Slack when `SLACK_WEBHOOK_URL` is
set and to the log otherwise.

```bash
# Demo mode: fire the trigger with the bundled sample Jira payload.
SOPATCH_DEMO=1 python3 app.py &
curl -X POST http://localhost:5001/webhook/jira \
  -H 'Content-Type: application/json' \
  -d @data/sample_jira_webhook.json
```

Set `JIRA_WEBHOOK_SECRET` to require a matching `X-Webhook-Secret` header.

## Review queue

Each run is saved, and the notification links to `/review/<id>`. That page shows
the change that triggered the run, each flagged SOP with every drafted edit
marked up against the current wording (added words underlined, removed words
struck through) and the reason beside it, and Approve and Reject buttons. The
decision is recorded with the reviewer's name and a timestamp.

![The review queue, with each automated run and its status](docs/review-queue.png)

Approving pushes each flagged SOP to Confluence with version tracking. Pages are
pushed and logged one at a time, so if one fails, the record still shows which
SOPs were updated.

![A review waiting for approval, with each edit marked up and the reason beside it](docs/review-page.png)

Every step goes into an append-only audit table, and `/reviews` lists every run
and its status. It uses SQLite from the standard library, so there is nothing
extra to install.

In demo mode the dashboard's Simulate a Jira release button posts to the real
`/webhook/jira` endpoint, so it creates a saved review you can open and approve.
[docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md) walks through it for a screen
recording.

```bash
SOPATCH_DEMO=1 python3 app.py &
curl -sX POST http://localhost:5001/webhook/jira \
  -H 'Content-Type: application/json' -d @data/sample_jira_webhook.json
# The response includes a review_url. Open it, or browse the queue:
open http://localhost:5001/reviews
```

The screenshots in this README come from `python scripts/shoot_docs.py`, which
starts the demo against a throwaway database, seeds a queue, drives the UI with
Playwright and saves the PNGs. Rerun it after a UI change.

## Deploy

The public demo runs in demo mode, so it needs no keys and makes no external calls.
It is served by gunicorn. Locally:

```bash
docker build -t sopatch .
docker run -p 5001:5001 -e SOPATCH_DEMO=1 sopatch   # http://localhost:5001
```

On Render, choose New, then Blueprint, and point it at this repo. `render.yaml`
deploys the demo on the free plan with a `/healthz` liveness check.

## Environment variables

```
ANTHROPIC_API_KEY=
CONFLUENCE_BASE_URL=https://yourcompany.atlassian.net
CONFLUENCE_EMAIL=
CONFLUENCE_API_TOKEN=
CONFLUENCE_SPACE_KEY=
CONFLUENCE_SOP_PARENT_ID=
```

## Limitations

The analysis step has no eval, so changes to it are checked by hand. Notifications
go to Slack or the log; there is no email option. The webhook is protected by a shared secret
rather than Jira OAuth, and there is one Confluence credential and no login, so it
suits a single team. [ROADMAP.md](ROADMAP.md) lists what I'd do next and what I
decided against.

## Built by

Will Tam, [LinkedIn](https://linkedin.com/in/willtam65)
