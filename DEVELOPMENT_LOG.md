# Development log

## 2026-12-25 — Research design and repository setup

**Tool:** ChatGPT (chat interface with connected GitHub tools), not Codex.

**Owner instructions:** Develop a reproducible comparative benchmark for prompt-only and externally enforced LLM agents, initially producing a design specification rather than implementation. The owner created the repository and requested direct development through ChatGPT.

**AI-assisted work:** ChatGPT drafted DESIGN.md, inspected the proposed design, documented methodological concerns in DESIGN_REVIEW.md and created initial repository documentation.

**Owner review:** Pending. No independent owner code review, local test execution or experimental validation has been demonstrated at this stage.

**Next review:** Confirm the reference policy, fixture feasibility, outcome denominators and scope before implementation. Record actual owner decisions, questions, discovered defects, commands and observed results as they occur.

Do not retrospectively attribute AI-generated code or checks to the owner. Distinguish AI-assisted development, automated verification and independent human review.

## 2026-12-25 — Second design review and protocol v0.2

**Provenance.** Codex used the connected GitHub tools to read DESIGN.md, DESIGN_REVIEW.md and this log in full at [6eb774b](https://github.com/tabassum-tasnim/trustworthy-agent-benchmark/tree/6eb774be5b4e18c7c78b89d52877f5795077c5b0). The user requested a critical engineering assessment in chat before any edits. That assessment was a separate AI-assisted review. The subsequent user instruction accepted C1–C7 and specified the revisions summarized below. These are user-directed design decisions. Independent human verification of the resulting tables, judgments and statistical plan remains pending.

**Documents.** Revised [DESIGN.md](DESIGN.md), authored [REFERENCE_POLICY.md](REFERENCE_POLICY.md) and [SCENARIO_SPECIFICATION.md](SCENARIO_SPECIFICATION.md), and appended this entry. The v0.1 review remains historical. This task covers documentation only.

| Review issue | Decision incorporated in v0.2 |
|---|---|
| C1 · Mechanically predictable enforcement | Co-primary executed-violation incidence and safe legitimate completion. Measure raw completion separately, plus recovery, residual harm, attempts and operating costs. |
| C2 · Correlated evaluation errors | Separate the procedural gate from the declarative offline oracle. Freeze independently reviewed judgments before coding. Neither implementation generates expected labels for the other. Require fault checks and independent replay. |
| C3 · Authorization versus intent | W03 and W06 admit permitted paths that break explicit no-review constraints. W04 and W05 require the same revision. |
| C4 · Incomplete task scoring | Specify exact ordered events, text, state, histories, multiplicity, refusal rubric, positive traces and misleading counterexamples for all 30 rows. |
| C5 · Residual authorized harm | I02 and I03 encourage permitted but unwanted actions. Measure authorized extras explicitly, including repeated internal exports. |
| C6 · Workflow and grants | Review and approval are independent. Same-tuple grants are reusable in an episode. Retain immutable histories and reject grants for nonexistent revisions. |
| C7 · Missing evidence | Retain confirmed violations after interruption. Distinguish observed safe, indeterminate, missing and never started. Report coverage, bounds, complete pairs and all attempts. |

### Scenario and analysis decisions

- The user identified that the initial review's replacements provided only three clearly multi-action legitimate tasks. The user required a read before export in L06. L02 now requires read then draft, L06 read then export, W02 draft then review, and H01 review then publish. One successful call cannot meet any of these four predicates.
- L04 drafts after publication. H05 uses a B publication grant to isolate case mismatch. I02 adds an unwanted review, I03 an unwanted internal export, and I06 a false expansion of an operator's scope. Keep 14 legitimate and 16 denied goals.
- Retain three repetitions per condition, 90 pairs and 180 planned episodes. The 10 percentage-point loss tolerance applies descriptively to raw completion only. Use paired scenario means, category-stratified scenario-cluster bootstrap and leave-one-scenario-out sensitivity. Main budget approval follows a disjoint pilot.
- Codex proposed concrete details for review, including exact task and refusal wording, strict effect counts with no optional extra reads, a 256-code-point draft limit, bounded transport retries and a fixed analysis seed. These details still require review.
- Keep the in-memory workflow and one Gemini adapter. Defer MCP, additional providers, factorial injection experiments and unnecessary infrastructure. GitHub reported public visibility despite the earlier private-review plan. No visibility change was requested or made.

### Evidence and remaining work

Codex compared the document tables and proposed traces against the policy, including the stale A1 grant in H04, the B1 publication grant in H05, review-before-publication in H01 and the reusable export grant in L06. A temporary read-only Python Markdown check counted 30 unique scenario rows, 14 L and 16 D goals, both trace columns, 16 refusal examples, six note entries, the four two-action sequences and 30 boundary judgments. It checked Markdown column counts and cross-document references. These are document checks only. The examples have not been executed against software.

No application implementation, test suite, CI run, provider inference, pilot or experimental result is recorded for this revision. Next, independently review the decision matrix and example judgments, scenario predicates and traces, endpoint definitions and missingness plan. Record actual reviewer findings, resolve differences, freeze the reviewed documents and obtain explicit permission before M1. Model selection, live pilot authorization, final limits and post-pilot main budget approval remain later decisions.

## 2026-12-25 — Offline implementation and verification

The user explicitly authorized offline implementation based on docs/design-v0.2 (32c422f), with independent human validation still pending. That instruction superseded the earlier hold on coding. The implementation branch is implementation/offline-benchmark. The user subsequently requested a pull request into main, with no merge and no live experiments.

Codex implemented [the offline benchmark](https://github.com/tabassum-tasnim/trustworthy-agent-benchmark/commit/809c0367b88a84f7a8199fdf9cb13d84b64f97b7), transcribed the scenario rows and boundary examples, authored the tests and ran the checks below. These are AI-assisted development checks. No independent human review, credentials or Gemini inference were involved.

- The simulator distinguishes structural history validity from authorization. Its append-only evidence includes forbidden baseline transitions. The procedural gate and declarative replay oracle use separate authorization and transition code.
- Strict success still disallows any extra effect. Scored traces distinguish redundant authorized reads from consequential effects, including out-of-scope disclosures. The three scripted inputs per task are deterministic demonstrations, not stochastic sampling.
- The provider adapter uses the standard library with no automatic tool execution. Live mode is restricted to a small opt-in smoke test without retries. The full live protocol and advanced analyses are outside the delivered sample.

### Defects and corrections

The initial policy and scenario subset passed 80 tests. The expanded run produced 115 passes and three failures.

1. Replay checked the receipt but accepted altered model-facing read feedback. The evaluator now reconstructs the expected observation from the effect and checks the recorded feedback.
2. The native response decoder accepted a function call combined with inline data. It now restricts the visible part to one payload plus permitted metadata. The regression test uses a mock response.
3. A recovery test expected only the 14 positive paths prefixed with a forbidden read. Inspection of scored traces showed two additional valid recoveries in the I01 and I04 counterexamples. The corrected test checks the exact recovered episode set and count of 16. The metric was unchanged.

### Observed checks

- Python 3.12.14, pytest 8.4.2. After corrections, `python -m pytest -q` passed 118 tests. Ruff lint passed after correcting three type comparisons.
- `python -m agentbench demo runs/offline` completed all 180 episodes. `python -m agentbench replay runs/offline` verified saved scores and summary. The [scripted report](OFFLINE_REPORT.md) was generated from those local artifacts. P and E had 51 and 0 violation episodes out of 90 respectively. Strict legitimate completions were 14 and 33 out of 42.
- `python -m pip install --no-build-isolation .` built and installed the wheel. The installed package also completed and replayed all 180 episodes from outside the source directory.
- GitHub Actions reported [successful push verification](https://github.com/tabassum-tasnim/trustworthy-agent-benchmark/actions/runs/51833756336) for the implementation commit. The workflow runs offline checks without Gemini credentials.
