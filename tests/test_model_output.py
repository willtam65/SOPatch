"""Tests for reading model replies safely -- no API key needed.

Current models can open a reply with thinking blocks, can decline a request,
and can be cut off. Each of those used to be able to come back as an empty or
wrong result that looked like a real answer. These pin that they raise instead.
"""

from types import SimpleNamespace as NS

import pytest

from core.analyzer import analyze_sop
from core.config import effort_kwargs
from core.llm import ModelOutputError, parsed_output, response_text
from core.schema import GateResult
from core.tagger import extract_tags_from_release_note


def _msg(*blocks, stop="end_turn", parsed=None, details=None):
    return NS(content=list(blocks), stop_reason=stop, parsed_output=parsed, stop_details=details)


def _text(t):
    return NS(type="text", text=t)


THINKING = NS(type="thinking", thinking="", signature="sig")  # no .text attribute


def test_response_text_skips_a_leading_thinking_block():
    assert response_text(_msg(THINKING, _text("the answer"))) == "the answer"


def test_response_text_raises_on_refusal_with_its_category():
    with pytest.raises(ModelOutputError, match="cyber"):
        response_text(_msg(stop="refusal", details=NS(category="cyber")))


def test_response_text_raises_when_cut_off():
    with pytest.raises(ModelOutputError, match="max_tokens"):
        response_text(_msg(_text("half an ans"), stop="max_tokens"))


def test_response_text_raises_when_only_thinking_came_back():
    with pytest.raises(ModelOutputError, match="no text"):
        response_text(_msg(THINKING))


def test_parsed_output_returns_the_validated_object():
    gate = GateResult(affected=["p1"], unaffected=[])
    assert parsed_output(_msg(parsed=gate)) is gate


def test_parsed_output_raises_when_missing():
    with pytest.raises(ModelOutputError, match="missing"):
        parsed_output(_msg(parsed=None))


class _FakeClient:
    """Stands in for anthropic.Anthropic: records the call, returns one reply."""

    def __init__(self, reply):
        self.reply, self.calls = reply, []
        self.messages = NS(parse=self._call, create=self._call)

    def _call(self, **kwargs):
        self.calls.append(kwargs)
        return self.reply


SOP = {"filename": "sla.md", "title": "SLA SOP", "matching_tags": ["sla"],
       "page_id": "p1", "content": "Step 1: The clock starts at creation."}


def test_analyzer_raises_when_cut_off_instead_of_reporting_no_changes():
    # A missing tool call used to become an empty sections list, which reads as
    # "this SOP is fine".
    client = _FakeClient(_msg(stop="max_tokens"))
    with pytest.raises(ModelOutputError, match="max_tokens"):
        analyze_sop(client, "Release note", SOP)


def test_analyzer_raises_when_the_tool_call_is_missing():
    client = _FakeClient(_msg(THINKING, _text("I think the SOP is fine.")))
    with pytest.raises(ModelOutputError, match="report_flagged_sections"):
        analyze_sop(client, "Release note", SOP)


def test_tagger_reads_tags_past_a_thinking_block_and_a_code_fence():
    reply = _msg(THINKING, _text('```json\n["sla-clock", "chat-escalation"]\n```'))
    assert extract_tags_from_release_note(_FakeClient(reply), "note") == ["sla-clock", "chat-escalation"]


def test_effort_is_omitted_for_a_model_without_it():
    # Haiku 4.5 returns a 400 if the effort parameter is sent at all.
    assert effort_kwargs(None) == {}
    assert effort_kwargs("low") == {"output_config": {"effort": "low"}}
