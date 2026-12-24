# Bootstrap Prompt For Target Agent

Copy this entire file and send it to an agent conversation in any target project.

```md
# Install Codex-teammode Workflow

You are working in the project where the user wants this workflow installed.

Resolve the workflow package before reading its files:

- Use an accessible local checkout of `https://github.com/gdl1605/codex-teammode-workflow.git` if available; it does not have to be inside the target project.
- If no checkout is accessible, clone that repository into a temporary directory.
- Let `<workflow-package>` mean the absolute path to that checkout. All package paths below are relative to it; target paths are relative to the current project.
- Install into the current project. Do not change the package checkout instead of the target project.

## Goal

Install and adapt Codex-teammode Workflow so this target project can use the same AI collaboration process:

- Default development, only for an explicit current user request to change a mechanism or plan that change: trace consequential choices to user decisions, contracts, or explicit delegation and use Grill-me for still-unconfirmed choices. Use independent parallel reviews for both planning and implementation
- Explicit Team Loop: a user-requested mechanism change plus a current Team Loop prompt trigger; Leader + planner / generator / scout / evaluator
  - planner / scout may be reused with freshness checks; generator / evaluator are fresh per round
  - Leader dispatches lightweight plan review before plan delivery and implementation review after authorized changes, preserving relevant user quotes and corrections. Plan-only delivery does not require Generator results or authorize implementation
- docs impact check
- synchronized mandatory workflow text in `AGENTS.md` and `CLAUDE.md`, including the complete default-development procedure; topic copies remain in `docs/workflow/`

## Hard Rules

- In ordinary development, identify the failure the user most wants to avoid in the first Grill-me round or cite their existing answer. Record it as a decision with at least one dedicated acceptance criterion. Both reviewers check that coverage first. After two rounds of fixes and targeted rechecks in either planning or implementation, pause edits and refer remaining issues to the user. Count the two phases separately.
- Preserve the ordinary Codex dispatch settings. Pass `fork_turns="none"` and `model="gpt-6.1-sol"` for `general` or `model="gpt-6.2-sol"` for `specialist`, including targeted rechecks. Let other hosts select their default models. Keep model comparisons diagnostic.
- Ordinary development uses two fresh read-only evaluators in parallel for each initial review, one checking the user request and one tracing actual decision conditions. Preserve `review start` before implementation edits, `review inventory` before dispatch, and `review coverage` on the original replies before closure. Keep targeted rechecks and Team Loop routing separate.

- Do not blindly overwrite existing target repo files.
- Do not copy product facts, architecture claims, plans, evidence, or domain assumptions from this workflow repo into the target repo.
- Current target repo code is the strongest evidence for current implementation behavior.
- Classify a docs/code conflict before resolving it: code determines descriptive implementation
  facts, while explicit human/canonical contracts determine business intent; deployment,
  acceptance, legal, and release claims require their own direct evidence.
- If the target repo has existing `AGENTS.md`, `CLAUDE.md`, `docs/`, or `workflow/`, inspect and merge.
- Keep edits limited to workflow/process files and docs scaffolding unless the user explicitly allows business code changes.
- Install the lightweight default workflow and its independent evaluator. Preserve explicit target restrictions on permissions, roles, and subagents; installing the package does not override them.
- Activate development Grill-me, plan review, or implementation review only for the current user's explicit mechanism-change request or engineering plan for that change. Normal operation, recovery, troubleshooting, business plan / RequestSpec generation, and reports stay on the existing runtime path. Do not turn execution blockers, file writes, or agent-authored repair plans into development authorization. Respect execution-only / no-review instructions, and preserve existing business planner, reviewer, and Oracle stages.
- Both workflows use `independent-evaluator.md` for review criteria: check omitted or weakened requirements, unauthorized choices, assumptions promoted to facts, plan/implementation differences, and claims beyond evidence. Confirmed omissions go to the responsible agent for correction; agents investigate factual gaps; genuine intent or contract disputes go to the user through native questions. Keep plan review scoped and do not require future implementation evidence.
- Keep `review_phase: plan / implementation` separate from `review_kind: initial / recheck` in both workflows and dispatch templates. Complete the promised implementation and wiring before initial implementation review. Recheck only original findings, repairs, and direct effects, require a causal link for new blocking findings, and keep unchanged reviewed work closed. Review independent additions only within their added scope; stop when original requirements are met, without clearing unrelated issues or optional suggestions.
- Install Grill-me as a native-question-card interaction: use `request_user_input_async` when exposed, following current schema/mode restrictions; ask independent choices together, consume actual user answers, update the same plan, then ask dependent choices. Recommendations, preselection, tool returns, and elapsed time do not confirm a decision. Explain a real tool limitation before text fallback; do not add a WebSocket service.
- Make Grill-me mandatory before engineering-plan review and delivery, including plan-only work. Trace existing decisions or delegation to their sources and obtain actual answers for new consequential choices. After an asynchronous question call, keep the current turn active and use the available interruptible wait tool while answers remain pending; on each wake-up check incoming user messages and continue waiting as needed. Continue dependent work after actual answers, or follow an explicit user cancellation, pause, or task change. Use commentary for pending status and final for actual delivery or an explicit user ending.
- Install the workflow-owned `workflow-kernel/scripts/codex-workflow/check_alignment.py` as `scripts/codex-workflow/check_alignment.py`. Before plan review in both modes, run `check_alignment.py answers` against the real current Codex or Claude Code session log; Team Loop runs it without `--plan`. Missing native question records require the agent's concrete explanation and decision sources; pending answer evidence keeps the current turn waiting. The independent evaluator checks the record result and explanation before reviewing plan content.
- In ordinary development, after Grill-me, the user judges concrete scenarios for each ambiguous term (at least one that counts and one that does not), recorded in `docs/architecture/glossary.md`. New plans use one `json alignment` block with version 2. Present one native card per criterion in the same round, including manual checks. Follow the condition and check with three lines listing scenarios covered, exclusions and sample source. Put a plain-language example underneath. After the user submits, apply the recommendations except where the user chose or wrote a different instruction. Record the source for each criterion. `answers --plan` and `plan` must be ready before plan review. `verify` must report `verified` (each automated check behaves as declared on the baseline commit and passes on the current worktree) before implementation review. Team Loop remains frozen.
- Enable Team Loop only on an explicit user prompt trigger. Requesting only an independent evaluator does not trigger Team Loop or prohibit the main agent from implementing.
- Installing, discussing, quoting, or editing Team Loop rules does not itself start a Team Loop.

## Required Read Scope

First read:

- `<workflow-package>/README.md`
- `<workflow-package>/MANIFEST.md`
- `<workflow-package>/workflow-kernel/AGENTS.md`
- `<workflow-package>/workflow-kernel/CLAUDE.md`
- `<workflow-package>/workflow-kernel/docs/README.md`
- `<workflow-package>/workflow-kernel/docs/workflow/default-workflow.md`
- `<workflow-package>/workflow-kernel/docs/workflow/independent-evaluator.md`
- `<workflow-package>/workflow-kernel/docs/workflow/team-loop-core.md`
- `<workflow-package>/workflow-kernel/docs/workflow/team-loop.md`
- `<workflow-package>/workflow-kernel/docs/workflow/team-loop-roles/leader.md`
- `<workflow-package>/workflow-kernel/docs/workflow/team-loop-roles/planner.md`
- `<workflow-package>/workflow-kernel/docs/workflow/team-loop-roles/generator.md`
- `<workflow-package>/workflow-kernel/docs/workflow/team-loop-roles/scout.md`
- `<workflow-package>/workflow-kernel/docs/workflow/team-loop-roles/evaluator.md`
- `<workflow-package>/workflow-kernel/docs/workflow/docs-maintenance.md`

Then inspect the target repo:

- current `AGENTS.md`, if present
- current `CLAUDE.md`, if present
- current `docs/README.md`, if present
- current `docs/`, if present
- package/build config, only to identify validation commands
- source tree, only enough to infer docs taxonomy placeholders and tech stack

## Install Tasks

1. Create or merge `AGENTS.md`.
   - Use the managed `agent-entry` block from `workflow-kernel/AGENTS.md`. Replace any existing managed entry block in place, or add one if it is missing.
   - Preserve target-specific rules outside the block. Copy the complete managed block: shared Grill-me, current-turn wait, and pre-review record check, the ordinary-development alignment gates, triggers, navigation, and docs maintenance. The full procedure lives only in `docs/workflow/`; do not inline it. Keep links relative to the target root and report any unmarked legacy workflow prose for manual migration.
   - Normalize handoff paths consistently. Prefer `docs/handoff/latest.md` unless the target repo already has another clear convention.

2. Create or merge `CLAUDE.md`.
   - Apply the same managed-block strategy with `workflow-kernel/CLAUDE.md`. Keep the shared entry in sync with `AGENTS.md` and preserve any Claude Code-specific rules outside the block.

3. Create or merge workflow docs:
   - Copy `workflow-kernel/scripts/codex-workflow/check_alignment.py` to the workflow-owned target `scripts/codex-workflow/check_alignment.py`.
   - `docs/workflow/default-workflow.md`
   - `docs/workflow/independent-evaluator.md`
   - `docs/workflow/team-loop-core.md`
   - `docs/workflow/team-loop.md`
   - `docs/workflow/team-loop-roles/leader.md`
   - `docs/workflow/team-loop-roles/planner.md`
   - `docs/workflow/team-loop-roles/generator.md`
   - `docs/workflow/team-loop-roles/scout.md`
   - `docs/workflow/team-loop-roles/evaluator.md`
   - `docs/workflow/docs-maintenance.md`

4. Create missing docs scaffold from `docs-structure-template/`, but keep placeholders generic:
   - `docs/product/current-state.md`
   - `docs/product/active-directions.md`
   - `docs/architecture/system-map.md`
   - `docs/architecture/ia-and-navigation.md`
   - `docs/architecture/domain-boundaries.md`
   - `docs/architecture/glossary.md`
   - `docs/handoff/latest.md`
   - `docs/handoff/archive/README.md`
   - `docs/plans/tech-debt.md`
   - `docs/plans/active/README.md`
   - `docs/plans/completed/README.md`
   - `docs/evidence/README.md`

5. Rewrite `docs/README.md` for the target repo.
   - Keep the same role as an entry map.
   - Replace generic routes, modules, domains, and validation examples with target repo facts.
   - If target facts are unknown, write `TBD after target code audit` rather than guessing.

6. Adapt validation commands.
   - Replace generic command placeholders with target project commands.
   - If unknown, write placeholders and mark `HUMAN_CHECK_REQUIRED`.

7. Run a docs impact check for this install.

## Required Output

Inspect existing files, then perform the authorized install. Installation does not start a development loop or Team Loop; do not restore retired planner schemas or require new project-specific business decisions merely to install the rules.

Final response must include:

- freshly_read / satisfied_from_verified_cache
- files created or changed
- existing files merged versus newly created
- path conventions chosen
- validation commands discovered or left as placeholders
- `AGENTS.md` and `CLAUDE.md` sync status
- workflow docs installed
- docs scaffold installed
- remaining project-specific TODOs
- docs impact check

Do not mark the workflow as accepted. End at `human_acceptance_required`.
```
