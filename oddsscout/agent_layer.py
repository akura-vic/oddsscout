"""Model layer on the OpenMinion 0.1 Python SDK.

Design rule learned in the Day-1 spike: a small local model extracts fields
and explains, but it must never do the arithmetic (it hallucinated a win
rate and claimed a tool produced it). So extraction is schema-validated
(``output_type``), all math happens in :mod:`oddsscout.core`, and the write
action (marking a contest entered) is a ``dangerous=True`` tool routed
through OpenMinion's human approval callback.
"""

from __future__ import annotations

import json

from pydantic import BaseModel, Field

from .core import Contest, EnteredLedger, contest_to_dict

# The spike showed OpenMinion's freshness classifier (the model itself)
# misroutes contest text as a live-data sports/finance question unless the
# prompt states the task is self-contained.
SELF_CONTAINED = (
    "This is a self-contained text-processing task. Use only the text below; "
    "no live, current, or external data is needed or wanted. "
)


class ExtractedContest(BaseModel):
    name: str
    entry_fee_usd: float = Field(description="0 if free to enter")
    prize_pool_usd: float
    paid_places: int
    participants: int
    deadline_days: int | None = None

    def to_contest(self) -> Contest:
        return Contest(**self.model_dump())


def parse_extracted(text: str) -> ExtractedContest:
    """Tolerant parse: strip fences, unwrap a single nested object.

    The 1.5b model wrapped its JSON in {"contest": {...}}; the SDK's
    output_type coercion rejects that and discards the raw reply, so we
    parse ourselves and can retry with the error as feedback.
    """
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = stripped.strip("`")
        if stripped.startswith("json"):
            stripped = stripped[4:]
    data = json.loads(stripped[stripped.index("{"):stripped.rindex("}") + 1])
    if isinstance(data, dict) and len(data) == 1:
        inner = next(iter(data.values()))
        if isinstance(inner, dict) and "name" in inner:
            data = inner
    return ExtractedContest.model_validate(data)


def extract_contest(blurb: str, *, timeout_seconds: float = 900) -> Contest:
    """Use a real model (via OpenMinion) to extract contest fields."""
    from openminion import Agent

    prompt = (
        SELF_CONTAINED
        + "Extract the contest fields from this announcement and reply with "
        "one flat JSON object only (no wrapper key, no markdown), with keys: "
        "name, entry_fee_usd, prize_pool_usd, paid_places, participants, "
        "deadline_days.\n\nAnnouncement:\n" + blurb
    )
    last_error: Exception | None = None
    for attempt in range(2):
        with Agent(
            instructions="You extract structured contest data from announcements.",
        ) as agent:
            result = agent.run(prompt, timeout_seconds=timeout_seconds)
        try:
            return parse_extracted(result.text).to_contest()
        except Exception as exc:  # noqa: BLE001 - retry with feedback
            last_error = exc
            prompt += (
                f"\n\nYour previous reply failed validation: {exc}. "
                "Reply again with one flat JSON object only."
            )
    raise RuntimeError(f"extraction failed after retry: {last_error}")


def explain_ranking(ranked: list[Contest], *, timeout_seconds: float = 900) -> str:
    """Ask the model to explain a ranking whose numbers are pre-computed."""
    from openminion import Agent

    facts = json.dumps([contest_to_dict(c) for c in ranked], indent=2)
    prompt = (
        SELF_CONTAINED
        + "These contests are already ranked by win probability with all "
        "numbers computed. Write a short brief (one line per contest) "
        "explaining the ranking. Do not recompute or change any number.\n\n"
        + facts
    )
    with Agent(instructions="You write concise contest-entry briefs.") as agent:
        result = agent.run(prompt, timeout_seconds=timeout_seconds)
    return result.text


def mark_entered_with_approval(
    name: str, ledger: EnteredLedger, approve: bool
) -> str:
    """Write action behind OpenMinion's human approval gate.

    ``approve`` stands in for the human at the terminal; the callback is what
    OpenMinion invokes before running the dangerous tool.
    """
    from openminion import Agent, tool

    @tool(dangerous=True)
    def mark_entered(contest_name: str) -> str:
        """Record a contest as entered in the dedup ledger (write action)."""
        added = ledger.mark_entered(contest_name)
        return f"recorded: {contest_name}" if added else "already recorded"

    def approval_callback(tool_name, args, approval_id) -> bool:
        print(f"[approval] {tool_name}({args}) -> {'yes' if approve else 'no'}")
        return approve

    with Agent(
        instructions="Use the mark_entered tool exactly as requested.",
        tools=[mark_entered],
        forced_tools=["mark_entered"],
    ) as agent:
        result = agent.run(
            SELF_CONTAINED
            + f"Call mark_entered with contest_name={name!r}.",
            timeout_seconds=900,
            approval_callback=approval_callback,
        )
    return result.text
