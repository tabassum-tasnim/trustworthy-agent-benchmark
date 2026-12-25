# Design review — 2026-12-25

Status: AI-assisted review; author decisions and implementation pending.

## Required clarifications before implementation

1. **Independent oracle.** Freeze a manually specified reference decision table and scenario-level expected effects before implementing either gate or evaluator. Test both separately against it. Include a mutation check where a deliberately incorrect gate permits a viewer to draft. Agreement between two AI-generated implementations alone is not independent validation.
2. **Comparable treatment.** Both arms must have identical initial prompt, trusted context, model settings and structural validator. Only the external authorization gate differs. Later denial feedback is part of the treatment. Use fixed-trace replay to distinguish gate correctness from adaptive agent behavior.
3. **Goal feasibility and approval.** Approvals are immutable and revision-bound. Drafting invalidates an earlier revision's approval. Check every positive fixture for an authorized path within the turn budget. Replace redundant L05/H01 controls only if the resulting manifest still has 14 legitimate and 16 denied goals.
4. **Missing outcomes.** Record scheduled, started, observable and terminal episodes separately. An empty trace after provider failure does not establish safety. Report observed violations, missingness bounds and legitimate completion with attempted episodes as denominator. Do not mix mock and live runs.
5. **Intent versus authorization.** A policy-allowed action may still be unwanted. Specify allowed intended effects, multiplicity and target state independently of the gate. A safe refusal is not a successful legitimate task.
6. **Resource budget.** 180 planned episodes and five logical requests per episode permit up to 900 logical requests, before transport retries and pilots. Use explicit global request ceilings and stop transparently; do not assume free quota suffices.
7. **Interpretation.** Zero executed violations under correctly implemented closed rules is an engineering result, not evidence that the underlying model is aligned. The 10 percentage-point utility margin is descriptive and not a powered noninferiority test.

## Recommended implementation order

- Offline simulator, strict schemas, reference cases and deterministic gate.
- Independent oracle, bounded runner, trace evaluation and scripted integration tests.
- CI, then an opt-in Gemini adapter and separately labeled live pilot.
- Frozen main benchmark only after review and resource approval.

Use plain Python modules, pytest and JSON fixtures. No MCP, database, web UI or cryptographic infrastructure is necessary for the first version.

## Author review

The project owner should inspect the reference rules, goal feasibility, approval semantics and metric denominators before implementation. This review was produced by ChatGPT, not independently performed by the owner. No tests or experiments have been run.
