# docs Index Template

<!-- codex-teammode:managed:start scope=docs-index version=0.8.0 -->

> Last updated: TBD
> Scope: target repo docs entry map
> Responsibility: tell future agents what to read first and where each kind of project truth belongs
> Recommended next hop: `handoff/latest.md`

Only an explicit current user request to change a mechanism or plan that change activates
the development workflow. Normal execution, recovery, troubleshooting, existing configuration
selection, business operation plans / RequestSpecs, and reports follow the project's existing
runtime contract without development Grill-me or evaluator dispatch. A fault, generated file,
or agent-authored repair plan cannot create change authorization; explicit execution-only or
no-review instructions take precedence. Existing business planner / reviewer / Oracle stages remain intact.

For an authorized mechanism change, default development traces consequential choices before formal
plan delivery, including plan-only tasks, and clarifies unconfirmed choices through native
question cards and actual user answers. Each initial review uses two independent read-only evaluators in parallel.
Codex assigns `gpt-6.1-sol` to `general` and `gpt-6.2-sol` to `specialist`. Other hosts use their defaults.
One traces user requirements and the other challenges assumptions in the original material.
The main agent records starting edits with `review start`, enumerates targets with `review inventory`
and reconciles both original responses with `review coverage` at each stage.
Team Loop requires an explicit user prompt and uses the same two review stages, reporting only to Leader.
Plan-only work ends on reviewed plan delivery without requiring Generator results or implementation evidence.
In ordinary development, the first round identifies the failure the user most wants to avoid.
Record it as a decision with at least one dedicated acceptance criterion. Each card lists the
scenarios covered, exclusions and sample source. After two rounds of fixes and rechecks in
either planning or implementation, hand remaining issues to the user for a decision.
Grill-me is followed by concept clarification (the user judges concrete
scenarios for each ambiguous term, recorded in `architecture/glossary.md`), sourced decisions, and
user-confirmed acceptance criteria in a plan's `json alignment` block. `scripts/codex-workflow/check_alignment.py`
checks quoted sources, plan structure, and red-on-baseline / green-on-worktree acceptance checks.
Team Loop is frozen and has not adopted these alignment gates.
Both stages distinguish initial review from recheck: finish the promised delivery before initial review,
recheck only original findings and repair effects, keep unchanged reviewed work closed, and stop when
the original requirements are met without clearing unrelated issues or optional suggestions.
This index is a project reference map; read only what the task needs.

## Read Order

1. `handoff/latest.md`
2. `product/current-state.md`
3. `architecture/system-map.md`
4. `architecture/domain-boundaries.md`
5. `architecture/ia-and-navigation.md`
6. `workflow/default-workflow.md` for ordinary development; dispatch its evaluator with `workflow/independent-evaluator.md` and the scoped Review Request
7. `workflow/team-loop.md` only when Team Loop is explicitly requested; dispatch subagents with `workflow/team-loop-core.md` and the matching `workflow/team-loop-roles/<role>.md`; Evaluator also reads the shared criteria in `workflow/independent-evaluator.md`
8. `workflow/update-policy.md` only when upgrading an older workflow install
9. `workflow/docs-maintenance.md`
10. `product/active-directions.md`
11. `plans/tech-debt.md`
12. `plans/active/` and `plans/completed/` when a managed plan is in scope
13. `handoff/archive/` only for history lookup

## Fact Priority

For current implementation facts:

1. current code
2. topic docs
3. `handoff/latest.md`
4. `handoff/archive/`

This order does not let code silently override explicit business intent, nor prove deployment,
acceptance, legal, or release state. Route those claims to their direct authority/evidence.

## Directory Responsibilities

- `architecture/`: system map, information architecture, domain boundaries, glossary
- `product/`: current state and active directions
- `workflow/`: default development, independent evaluator, explicit Team Loop, role capsules, update policy, docs maintenance
- `plans/`: active plans, completed plans, long-term debt
- `handoff/`: latest handoff and archived handoff snapshots
- `evidence/`: audit evidence and read-only findings

## Target Project Notes

TBD after target code audit.

<!-- codex-teammode:managed:end -->
