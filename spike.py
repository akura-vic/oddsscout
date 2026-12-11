"""Day-1 spike: prove a real model runs through the OpenMinion 0.1 SDK.

The model (local Ollama, no credential) must read an unstructured contest
blurb, extract the fields, call the deterministic win-odds tool, and explain
the result. Echo/demo providers do not count.
"""

from __future__ import annotations

import json
import time

from openminion import Agent, __version__, tool


@tool
def win_odds(paid_places: int, participants: int) -> str:
    """Compute win probability = paid places / participants. Returns JSON."""

    if participants <= 0:
        return json.dumps({"error": "participants must be positive"})
    odds = paid_places / participants
    return json.dumps(
        {"paid_places": paid_places, "participants": participants,
         "win_probability": odds, "win_percent": round(odds * 100, 4)}
    )


CONTEST_BLURB = (
    "Winter Meme Sprint is live! Free to enter, no entry fee. "
    "Prize pool $300 split across 3 paid places. "
    "So far 1,200 entries have been submitted. "
    "Entries close in 9 days. One entry per person."
)

PROMPT = (
    "This is a self-contained text-processing task. Use only the announcement "
    "text below; no live, current, or external data is needed or wanted. "
    "Extract: name, entry fee, prize pool, "
    "paid places, participants. Then call the win_odds tool with "
    "the paid places and participants, and explain in 2-3 sentences whether "
    "it is worth entering.\n\nAnnouncement:\n" + CONTEST_BLURB
)


def main() -> int:
    print(f"[spike] openminion {__version__}")
    start = time.time()
    with Agent(
        instructions=(
            "You are OddsScout, a contest-odds analyst. Never do arithmetic "
            "yourself; always use the win_odds tool for probabilities."
        ),
        tools=[win_odds],
    ) as agent:
        result = agent.run(PROMPT, timeout_seconds=600)
    elapsed = time.time() - start
    print(f"[spike] elapsed {elapsed:.1f}s")
    print("[spike] reply:")
    print(result.text)
    # result object introspection for the spike record (no secrets involved)
    for attr in ("session_id", "model", "provider", "usage", "tool_calls"):
        val = getattr(result, attr, None)
        if val is not None:
            print(f"[spike] {attr}: {val}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
