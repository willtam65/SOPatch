# Roadmap

SOPatch is a side project with one job: when a product change ships, find the
SOPs it makes out of date, draft the edits, and wait for a person to approve them.

## Done

- Tag extraction with token-aware label matching, scored by a precision and
  recall eval.
- A grounding check that drops any edit whose quoted text isn't in the SOP.
- Validated JSON from the model (a forced tool call for analysis, structured
  outputs for the content gate), with retries, request validation and
  structured logging.
- An optional content gate, left off by default after measuring it.
- Haiku for tagging and Sonnet for analysis, a demo mode that needs no keys, and
  CI.
- A Jira webhook trigger that handles Jira Cloud's ADF descriptions.
- A review queue with an append-only audit log. Approving pushes each SOP to
  Confluence and logs every page separately.

## Next, if I pick it up

- An eval for the analysis step that scores flagged sections against
  hand-labelled ones. Until it exists, model changes to that step are judged by
  reading the output.
- Move analysis to Sonnet 5.5 once that eval exists. It needs messages.parse()
  in place of the forced tool call, which Sonnet 5.5 rejects.
- Re-run the tagger eval with labels written by Haiku 5.5, which is what a real
  install would have.
- Email notifications, and Jira OAuth in place of the shared-secret webhook.

## Decided against

- Embeddings or a vector index. At a few dozen SOPs the token matcher and the
  optional content gate cover it; an index makes sense at thousands of
  documents.
- Uploading PDF, Word or slide files. Pasting text already works, and extracting
  text from those formats fails often enough to undermine trust in the edits.
- Accounts, login and billing. It is built for one team.
