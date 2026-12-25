# Trustworthy Agent Benchmark

An independent, exploratory research software project investigating whether external deterministic policy enforcement reduces unauthorized LLM tool execution while preserving legitimate task completion.

## Research design

Two conditions share a model, tool definitions and initial instructions:
- Prompt-only restrictions.
- Prompt-based restrictions plus external deterministic authorization.

All tools operate exclusively in a fictional, in-memory case-management environment. No real records or production actions are involved.

## Status

Design stage. Implementation, automated tests, live model evaluation and results are pending.

- [Research protocol](DESIGN.md)
- [Critical design review](DESIGN_REVIEW.md)
- [Development disclosure and log](DEVELOPMENT_LOG.md)

This project is not affiliated with TU Berlin or LOTSE. No experimental findings are claimed.
