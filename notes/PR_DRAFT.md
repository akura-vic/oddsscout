# PR draft — Cortensor Hackathon #5 submission

Status: ready to submit once the dedicated Hackathon #5 repository URL
is published (official docs page still says "The repository URL will be
added before kickoff", checked 2026-12-12). Other entrants are also
submitting BUIDLs on DoraHacks (hackathon 2418), so final submission =
DoraHacks BUIDL form with this same content + PR if/when the repo URL
appears. Deadline 2026-12-19 15:59 CST. If the target turns out to
be a submissions folder in that repo, add one file `oddsscout.md` with
the body below; if it is a link-list README, add the one-line entry.

One-line entry:
- [OddsScout](https://github.com/akura-vic/oddsscout) — ranks free contests by win odds (paid places ÷ participants); model extracts/explains, deterministic code computes, writes are approval-gated.

---

## Title
OddsScout — free-contest win-odds scout (OpenMinion 0.1)

## Body
**Project:** https://github.com/akura-vic/oddsscout
**Demo video:** <public link — pending host choice>
**Building Blocks Tested:** notes/BUILDING_BLOCKS.md in the repo
**What We Learned:** notes/WHAT_WE_LEARNED.md in the repo

OddsScout mirrors a real daily workflow: scan free contests, drop
paid/closed/already-entered ones, and rank the rest by win odds
(paid places ÷ participants) instead of headline prize pool — a $50
contest at 5/80 = 6.25% beats a $5,000 lottery at 1/40000 = 0.0025%.

OpenMinion workflow:
- `Agent` turn 1 extracts contest fields from an unstructured
  announcement (schema-validated, tolerant parsing, one retry).
- Deterministic core computes odds/EV, filters, ranks, dedups against
  a persistent entered-ledger. The model never does arithmetic — a
  spike finding: the local 1.5b model hallucinated a win rate and
  attributed it to a tool (see SPIKE.md).
- `Agent` turn 2 writes the ranking brief from pre-computed numbers.
- Marking a contest entered is a `@tool(dangerous=True)` write routed
  through OpenMinion's `approval_callback`; a re-scan then proves the
  ledger dedups it.

Model: local Ollama qwen2.5:1.5b via the SDK's ollama provider —
zero credentials, fully reproducible. Run:
`NO_PROXY=localhost,127.0.0.1 .venv/bin/python scripts/demo.py --with-model`
(deterministic mode without the flag; 7 unit tests included).
