# Update Codex-teammode Workflow In Target Project

Use this prompt in a target project root after placing a newer `codex-teammode-workflow/` folder there.

```md
# Update Codex-teammode Workflow

You are working in a target project root. A newer folder named `codex-teammode-workflow/` has been placed in this repo.

## Goal

Upgrade the target repo's installed Codex-teammode Workflow to lightweight default development plus explicitly triggered Team Loop, without overwriting target project facts or rules outside managed blocks.

Use ownership-based updates:

- Workflow-owned kernel files: replace retained files in place and remove exact retired files listed in `UPDATE_MANIFEST.md`.
- Install `docs/workflow/default-workflow.md` and `docs/workflow/independent-evaluator.md` only as development routing for explicit user-requested mechanism changes or engineering plans for those changes: clarify consequential choices, lightly review the engineering plan, then independently review authorized implementation. Normal execution, recovery, troubleshooting, business plan / RequestSpec generation, and reports do not trigger development review; agent-authored plans or execution blockers do not grant change authorization. Preserve explicit execution-only / no-review limits and existing business planner / reviewer / Oracle stages. Do not restore retired planner schemas or `@planner` aliases. This update does not itself start a development loop or Team Loop.
- Mixed files: update only inside `codex-teammode:managed` blocks.
- Target project facts / handoff / plans / evidence: never overwrite.

## Hard Rules

- In ordinary development, identify the failure the user most wants to avoid in the first Grill-me round or cite their existing answer. Record it as a decision with at least one dedicated acceptance criterion. Both reviewers check that coverage first. After two rounds of fixes and targeted rechecks in either planning or implementation, pause edits and refer remaining issues to the user. Count the two phases separately.
- Preserve the ordinary Codex dispatch settings. Pass `fork_turns="none"` and `model="gpt-6.1-sol"` for `general` or `model="gpt-6.2-sol"` for `specialist`, including targeted rechecks. Let other hosts select their default models. Keep model comparisons diagnostic.
- Ordinary development uses two fresh read-only evaluators in parallel for each initial review, one checking the user request and one tracing actual decision conditions. Preserve `review start` before implementation edits, `review inventory` before dispatch, and `review coverage` on the original replies before closure. Keep targeted rechecks and Team Loop routing separate.

- Do not blindly overwrite existing target repo files.
- Do not edit business code.
- Do not copy product facts, architecture claims, handoff, plans, evidence, or domain assumptions from this workflow repo into the target repo.
- Current target repo code is the strongest evidence for current implementation behavior.
- Classify a docs/code conflict before resolving it: code determines descriptive implementation
  facts, while explicit human/canonical contracts determine business intent; deployment,
  acceptance, legal, and release claims require their own direct evidence.
- Preserve all target-project content outside managed blocks.
- Existing explicit target restrictions on permissions, roles, and subagents still apply; an evaluator request alone does not start Team Loop.
- Update default and Team Loop dispatch to distinguish `review_kind: initial / recheck` from `review_phase: plan / implementation`. Initial implementation review follows completed promises and wiring; recheck only original findings, repairs, and direct effects. New blocking findings need original grounds and a causal link to the repair. Do not reopen unchanged reviewed work; review independent additions only within their added scope, and stop at the original requirements without clearing unrelated issues or optional suggestions.
- Preserve the native question-card interaction for Grill-me: use `request_user_input_async` when exposed and permitted by its current schema/mode; wait for actual user answers before updating decisions and asking dependent choices. A recommendation, preselected option, tool return, closed request, or timeout is not an answer. Text choices are for an actual tool limitation, not the default when native cards are available.
- Preserve mandatory Grill-me before engineering-plan review and delivery, including plan-only work. After asynchronous questions, keep the current turn active with actual interruptible wait calls while answers remain pending; check incoming user messages on each wake-up. Actual answers or an explicit user cancellation, pause, or task change determine the next action. Pending status belongs in commentary and final belongs at delivery or an explicit user ending.
- Install `scripts/codex-workflow/check_alignment.py` from the manifest and remove the retired `scripts/codex-workflow/check_grillme.py`; list any target-owned references to `check_grillme` outside managed blocks as manual migration notes instead of rewriting them. Require `check_alignment.py answers` on the real Codex or Claude Code session log before plan review in both modes (Team Loop without `--plan`). Missing native question records require a concrete explanation and decision sources; pending answers keep the current turn waiting. The evaluator checks these prerequisites before reviewing plan content.
- Replace the entry managed blocks with the slim 0.8 entry (shared Grill-me rules, ordinary-development alignment gates, triggers, navigation); the full procedure moves to `docs/workflow/default-workflow.md`. Ordinary development now adds concept clarification, a `json alignment` plan block, and the `answers --plan` / `plan` / `verify` gates. Team Loop is frozen and keeps only the shared rules. Create `docs/architecture/glossary.md` only if missing.
- In ordinary development, keep the per-criterion card rules in the entry and step ⑤. Each card gives the condition and check, three lines listing scenarios covered, exclusions and sample source, and a plain-language example. Apply defaults after submission and honor individual overrides. New plans record each answer under alignment v2. Existing v1 plans retain their original citations.
- Do not create `.new` files for workflow-owned files. The goal is to replace old workflow files, not keep old and new copies side by side.
- If a mixed file cannot be updated safely because managed markers are missing, report the required managed block insertion instead of creating `.new`.
- Treat `package-only` skills as package content. Do not install or overwrite a personal/global skill directory during target-project update.

## Required Read Scope

First read from the package:

- `codex-teammode-workflow/workflow-kernel/VERSION`
- `codex-teammode-workflow/UPDATE_MANIFEST.md`
- `codex-teammode-workflow/workflow-kernel/docs/workflow/update-policy.md`
- `codex-teammode-workflow/MANIFEST.md`

Then inspect the target repo:

- `docs/workflow/.codex-teammode-version`, if present
- `AGENTS.md`, if present
- `CLAUDE.md`, if present
- `docs/README.md`, if present
- `docs/workflow/`, if present
- `docs/planner/`, if present
- Exact retired paths listed in `UPDATE_MANIFEST.md`, if present
- `docs/product/`, `docs/architecture/`, `docs/handoff/`, `docs/plans/`, `docs/evidence/` only to confirm they exist; do not rewrite their facts

## Update Procedure

1. Detect installed version.
   - If `docs/workflow/.codex-teammode-version` exists, read its version and `managed_files` hashes.
   - If missing, treat the repo as a legacy install and use the Legacy Adoption rules in `UPDATE_MANIFEST.md`.

2. Classify files by `UPDATE_MANIFEST.md`.
   - `replace-workflow`
   - `remove-workflow`
   - `managed-block`
   - `create-if-missing`
   - `never-overwrite`
   - `marker-file`
   - `package-only`

3. For `replace-workflow` files:
   - If target file is missing, create it from the package.
   - If target file exists, replace it in place from the package even when no marker exists or hashes differ.
   - If a previous marker exists and the old hash differs, note that local workflow edits were replaced.
   - Do not create `<path>.new` for this strategy.
   - Do not preserve old workflow files beside new ones.
   - If `<path>.new` exists from an earlier update attempt for the same workflow-owned file, remove that stale `.new` file after the real target file has been replaced.

4. For `remove-workflow` files:
   - Remove only the exact retired targets listed in `UPDATE_MANIFEST.md` and their stale `.new` siblings.
   - Preserve every other file and the containing directories.
   - Drop retired paths from the marker's `managed_files`.

5. For `managed-block` files:
   - Replace only content between:
     `<!-- codex-teammode:managed:start ... -->`
     and
     `<!-- codex-teammode:managed:end -->`
   - For `AGENTS.md` and `CLAUDE.md`, replace the old entry with the complete source managed block: the slim 0.8 entry with shared Grill-me, current-turn wait, and pre-review record-check rules, ordinary-development alignment gates, triggers, and navigation. Do not keep or rebuild the previously inlined default-development procedure; it lives only in `docs/workflow/`. Keep links relative to the target root.
   - Preserve all text outside the block.
   - If markers are missing, do not rewrite the file and do not create `.new`. Report the exact managed block that should be inserted or ask for human review.

6. For `create-if-missing` files:
   - Create only missing placeholders.
   - Preserve existing files unchanged.

7. For `never-overwrite` paths:
   - Do not change existing target facts, architecture docs, handoff, plans, or evidence.
   - If a new workflow version expects a convention change there, report it as a manual migration note.

8. For `package-only` files:
   - Keep the bundled source inside `codex-teammode-workflow/`.
   - Do not copy it into target root workflow docs or a personal/global skill directory.
   - If a newer optional skill is available, report the explicit installer command as a manual action.

9. Refresh marker file.
   - Write `docs/workflow/.codex-teammode-version`.
   - Include the package version, timestamp, update schema, and `managed_files` entries with fresh sha256 hashes for updated / managed files.

10. Run docs impact check.

## Required Output

Final response must include:

- detected previous version
- new package version
- files updated
- retired workflow files removed
- files created
- managed blocks updated
- workflow-owned files replaced in place
- stale workflow `.new` files removed
- mixed-file conflicts requiring human review
- never-overwrite paths skipped
- package-only paths retained and optional skill manual action, if any
- marker file status
- remaining manual migration notes
- docs impact check

Do not mark the workflow update as accepted. End at `human_acceptance_required`.
```
