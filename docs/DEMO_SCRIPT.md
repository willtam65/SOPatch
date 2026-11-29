# Demo script (about 60 seconds)

A walkthrough for a short screen recording. Demo mode makes no external calls,
so nothing touches a real wiki.

## Before you record

1. Start from an empty queue: run `rm data/sopatch.db`, then
   `SOPATCH_DEMO=1 python3 app.py`. The first simulated release becomes
   review #1.
2. Open `http://localhost:5001` in a 1280x800 window. Pick light or dark mode
   and keep it for the whole recording; light tends to read better on LinkedIn.
3. Hide the bookmarks bar and any extension icons in the toolbar.

## Shots

| Time | Screen | Action | What the viewer should notice |
| --- | --- | --- | --- |
| 0:00 | Dashboard | Hold on the Watching Jira panel. | Nobody has to start it. |
| 0:05 | Dashboard | Click Simulate a Jira release. | This stands in for a release shipping. |
| 0:08 | Dashboard | Let the panel change to "Finding the SOPs it affects." | It runs without input. |
| 0:15 | Results | The headline and the flagged SOPs appear. | It found the SOPs the release affects and drafted edits. |
| 0:22 | Results | Point at one edit and the yellow note beside it. | Added text is underlined in green, and the note says why. |
| 0:28 | Dashboard | Click Open review #1 under Watching Jira. | The reviewer gets a link to a saved review. |
| 0:32 | Review page | Scroll through the edits for one or two SOPs. | The same edits, waiting for a person. |
| 0:42 | Review page | Hold on the line about grounding below the edits. | The check is code that ran after the model replied. |
| 0:48 | Review page | Click Approve edits. | The status changes to approved. |
| 0:52 | Review queue | Click Review queue in the header. | The run shows as approved. |
| 0:56 | Review page | Reopen it and hold on the audit trail. | Each step is recorded with who did it and when. |
| 1:00 | | Stop recording. | |

## Captions (optional)

One line at a time, no voiceover needed:

- "A release ships in Jira."
- "SOPatch finds the SOPs it made out of date."
- "Every edit quotes the text it replaces."
- "A person approves it."
- "Each step is logged."

## Tips

- Move the cursor slowly and pause on each screen long enough to read it.
- On a high-resolution screen, record at 2x so the text survives LinkedIn's
  compression.
- Keep it under 75 seconds. Post an MP4, or export a GIF for the Featured
  section.
