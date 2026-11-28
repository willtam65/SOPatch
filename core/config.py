"""core/config.py -- which model runs each step, and at what effort.

Tag extraction and the content gate are classification, so they run on the
small model. Finding stale sections and writing rewrites runs on the larger one.
Re-run `python -m evals.run_eval --live` several times after changing either;
single runs vary by a case or two.
"""

# Tag extraction, content gate, label generation.
MODEL_FAST = "claude-haiku-5-5"
EFFORT_FAST = "low"

# Section analysis and rewrites. Sonnet 5.5 rejects the forced tool call that
# analyze_sop() uses, so moving to it means switching that call to
# messages.parse() and comparing the sections it flags before and after.
MODEL_SMART = "claude-sonnet-5"
EFFORT_SMART = "high"


def effort_kwargs(level):
    """Request kwargs for an effort level, or none for a model without effort."""
    return {"output_config": {"effort": level}} if level else {}
