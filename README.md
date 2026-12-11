# OddsScout

A small OpenMinion 0.1 agent that scouts free contests and ranks them by
win odds (paid places ÷ participants), so you enter the ones you can
actually win instead of the ones with the biggest headline pool.

Built for Cortensor Hackathon #5. It mirrors a real workflow: scan free
contests daily, filter out paid/closed/already-entered ones, rank by odds.

## Design rule: the model never does arithmetic

Day-1 spike finding (see `SPIKE.md`): a small local model extracts fields
well but hallucinates probabilities and attributes them to tools. So:

- **Model (OpenMinion `Agent`)**: extracts contest fields from unstructured
  announcements (schema-validated, tolerant JSON parsing, one retry) and
  writes the ranking brief from pre-computed numbers.
- **Tools / deterministic code** (`oddsscout/core.py`): win odds, expected
  value, free-only + expiry filtering, ranking, dedup ledger. Exact and
  unit-tested.
- **Human approval gate**: marking a contest as entered is a
  `dangerous=True` tool routed through OpenMinion's approval callback.
- **Memory**: `entered.json` ledger persists across runs for dedup;
  OpenMinion sessions/telemetry land in `.openminion/`.

## Setup

```bash
python3.11 -m venv .venv && .venv/bin/pip install openminion pydantic
# a real model: local Ollama (no credential) …
ollama pull qwen2.5:1.5b && ollama serve
.venv/bin/openminion setup --provider ollama --model qwen2.5:1.5b --no-chat
# … or any hosted provider: openminion setup --list-providers
```

## Run

```bash
# deterministic only (no model)
.venv/bin/python -m oddsscout.cli --input examples/contests.json

# full agent: extract an announcement + ranked brief from the model
.venv/bin/python -m oddsscout.cli --input examples/contests.json \
    --blurb examples/blurb.txt --with-model

# approval-gated write: record an entry
.venv/bin/python -m oddsscout.cli --mark-entered "Tiny Sticker Jam" --with-model

# tests
.venv/bin/python -m unittest discover -s tests -v
```

Note: if your environment sets `NO_PROXY` with bracketed IPv6 entries
(e.g. `[::1]`), the local provider client fails with
`InvalidURL: Invalid port: ':1]'`; run with `NO_PROXY=localhost,127.0.0.1`.

## Status

Day 1: model path verified (local Ollama qwen2.5:1.5b through the SDK),
skeleton + end-to-end demo working. Next: richer sample data, approval-gate
demo recording, Building Blocks / What We Learned notes, demo video, PR.
