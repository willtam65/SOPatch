"""core/schema.py -- typed output for the analyzer and the content gate.

The analyzer forces a call to ANALYSIS_TOOL and validates its input with
AnalysisResult. The content gate passes GateResult to messages.parse().

The serialized block format is kept (sections_to_text) so the frontend and the
Confluence push step, which already speak it, don't need to change.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class FlaggedSection(BaseModel):
    section: str = Field(description="Section name or step number in the SOP.")
    current_wording: str = Field(description="The exact current text being changed, quoted verbatim from the SOP.")
    why_outdated: str = Field(description="One or two sentences on why this section is now outdated.")
    suggested_rewrite: str = Field(description="The new wording to replace the current text.")


class AnalysisResult(BaseModel):
    sections: list[FlaggedSection] = Field(default_factory=list)


class GateResult(BaseModel):
    """Which candidate SOPs the release note affects, by Page ID."""
    affected: list[str] = Field(description="Page IDs of SOPs the release note affects.")
    unaffected: list[str] = Field(description="Page IDs of SOPs it does not affect.")


# The tool the model is forced to call, so its output is structured, not free
# text. Mirrors FlaggedSection; kept explicit so the schema sent to the API is
# obvious at the call site.
ANALYSIS_TOOL = {
    "name": "report_flagged_sections",
    "description": "Report every SOP section made outdated by the release note.",
    "input_schema": {
        "type": "object",
        "properties": {
            "sections": {
                "type": "array",
                "description": "One entry per outdated section. Empty if nothing is affected.",
                "items": {
                    "type": "object",
                    "properties": {
                        "section": {"type": "string", "description": "Section name or step number."},
                        "current_wording": {"type": "string", "description": "Exact current text, quoted verbatim from the SOP."},
                        "why_outdated": {"type": "string", "description": "Why this section is now outdated."},
                        "suggested_rewrite": {"type": "string", "description": "The new wording to replace it."},
                    },
                    "required": ["section", "current_wording", "why_outdated", "suggested_rewrite"],
                },
            }
        },
        "required": ["sections"],
    },
}


def sections_to_text(sections):
    """Serialize flagged sections into the SECTION/.../--- block format that the
    frontend and the Confluence push step already understand."""
    if not sections:
        return ""
    inner = "\n---\n".join(
        f"SECTION: {s.section}\n"
        f"CURRENT WORDING: {s.current_wording}\n"
        f"WHY OUTDATED: {s.why_outdated}\n"
        f"SUGGESTED REWRITE: {s.suggested_rewrite}"
        for s in sections
    )
    return f"---\n{inner}\n---"
