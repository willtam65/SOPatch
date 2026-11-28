"""core/llm.py -- shared Anthropic client and retry policy.

A single place to create the client and call the model, so a transient failure
(rate limit, 5xx, dropped connection, timeout) is retried with exponential
backoff instead of killing the request. Non-retryable errors (bad request, auth)
are raised immediately -- retrying those just wastes time and tokens.
"""

from __future__ import annotations

import os

import anthropic
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_random_exponential,
)

from core.logging import get_logger

log = get_logger("sopatch.llm")

# Transient, worth-retrying failures. A 400/401 is a bug or a config problem,
# so those are deliberately excluded and surface immediately.
RETRYABLE_ERRORS = (
    anthropic.RateLimitError,
    anthropic.APIConnectionError,
    anthropic.APITimeoutError,
    anthropic.InternalServerError,
)


def get_client():
    """Create an Anthropic client from the ANTHROPIC_API_KEY env var."""
    return anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


def _log_retry(state):
    log.warning(
        "llm.retry",
        attempt=state.attempt_number,
        error=str(state.outcome.exception()),
    )


_RETRY_POLICY = dict(
    retry=retry_if_exception_type(RETRYABLE_ERRORS),
    wait=wait_random_exponential(min=1, max=20),
    stop=stop_after_attempt(4),
    before_sleep=_log_retry,
    reraise=True,
)


@retry(**_RETRY_POLICY)
def complete(client, **kwargs):
    """Call client.messages.create(**kwargs), retrying on transient errors."""
    return client.messages.create(**kwargs)


@retry(**_RETRY_POLICY)
def parse(client, **kwargs):
    """Call client.messages.parse(**kwargs) for structured output, with the same
    retry policy. Pass a Pydantic model as `output_format`."""
    return client.messages.parse(**kwargs)


class ModelOutputError(Exception):
    """The model returned nothing usable: it declined, it was cut off, or the
    reply was empty. Never retried: a refusal is a decision, and a cutoff means
    max_tokens is wrong for the task. Raised instead of returning an empty
    result, because an empty result here would read as "nothing to change"."""


def check_stop(message):
    if message.stop_reason == "refusal":
        details = getattr(message, "stop_details", None)
        category = getattr(details, "category", None) or "unspecified"
        raise ModelOutputError(f"model declined the request (category: {category})")
    if message.stop_reason == "max_tokens":
        raise ModelOutputError("reply was cut off at max_tokens")


def response_text(message):
    """The reply's text, read by block type. Current models can open a reply
    with thinking blocks, so the first block is not necessarily the answer."""
    check_stop(message)
    text = "".join(b.text for b in message.content if b.type == "text").strip()
    if not text:
        raise ModelOutputError("reply contained no text")
    return text


def parsed_output(response):
    """The validated Pydantic object from a parse() call, or ModelOutputError."""
    check_stop(response)
    if response.parsed_output is None:
        raise ModelOutputError("structured output was missing from the reply")
    return response.parsed_output
