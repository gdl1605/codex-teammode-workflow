# Changelog

All notable changes to this project are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project uses semantic versioning for public releases.

## [Unreleased]

## [0.8.0] - 2026-12-24

### Changed

- In ordinary development, the first Grill-me round identifies the failure the user most wants to avoid. The agent records it as a decision with at least one dedicated acceptance criterion. Both reviewers check that coverage first.
- Each acceptance card now lists the scenarios covered, exclusions and sample source before the plain-language example.
- Planning and implementation each allow two rounds of fixes and targeted rechecks before the main agent pauses edits and brings remaining issues to the user with an assessment of impact, likelihood and repair cost. Team Loop keeps its existing procedure.

## [0.7.1] - 2026-12-15

### Changed

- Codex now dispatches `general` on `gpt-6.1-sol` and `specialist` on `gpt-6.2-sol` in ordinary planning, implementation and targeted rechecks. Other hosts use their configured defaults.
- `review coverage` reports the expected model, explicit spawn argument and observed startup model for each Codex reviewer. Model diagnostics leave coverage and exit codes unchanged.

## [0.7.0] - 2026-12-15

### Added

- Ordinary planning and implementation each open with two independent, parallel reviews. The general reviewer follows the original request. The specialist traces decision conditions, their sources and single-variable comparisons back from the outcome.
- `check_alignment.py review start`, `review inventory` and `review coverage` capture existing edits, enumerate source locations and individual Python conditions, and compare both original responses with those locations. Limited evidence, exclusions and missed items are reported separately.
- Acceptance cards explain known restrictions. The main agent surfaces newly discovered restrictions, resolves evidence gaps and sends genuine business choices to the user. Team Loop retains its existing contract.

## [0.6.2] - 2026-12-15

### Changed

- Ordinary development presents one native card per acceptance criterion in a single round. Each card pairs the condition and check with a plain-language example. After submission, the agent applies recommendations, honors individual overrides and follows up only on unresolved choices.
- New alignment v2 plans cite each automatic or manual answer separately. Existing v1 plans keep their list confirmation and manual approvals.

## [0.6.1] - 2026-11-30

### Fixed

- Extract Codex native-card `answer` values and associate them with their `questionItemId` call in `answers --plan`, keeping the echoed question outside human source text.
- Exclude the real Codex `# AGENTS.md instructions for ` context envelope from plan sources. Preserve the existing ordinary `answers` behavior and Claude Code parsing.

## [0.6.0] - 2026-11-30

### Added

- Ordinary-development alignment pipeline after Grill-me: concept clarification where the user judges concrete scenarios for each ambiguous term (at least one that counts and one that does not), recorded in `docs/architecture/glossary.md`; sourced decisions; acceptance criteria of kind `change` (red on the baseline with a declared failure signature, green on the worktree) or `preserve` (green on both); `manual` criteria only with user confirmation; and a mandatory native-question round confirming the decision-to-acceptance list.
- `check_alignment.py` with `answers`, `plan`, and `verify` subcommands. `answers --plan` requires every quoted source in the plan's `json alignment` block to appear verbatim in human-written text (user messages and the answers the user selected or typed on native cards; question text, agent text, tool output, sub-agent and sidechain records, and compact summaries do not count; in plan mode, Codex messages starting with `<user_instructions>` / `<environment_context>` are also excluded, a prefix list not yet verified against real Codex logs). `plan` checks coverage and structure. `verify` runs each automated check on the baseline commit in a temporary worktree and on the current worktree, and reports whether the checks changed the worktree (tracked diff, full status, and untracked file contents). Plan sources must name exactly one non-empty `answer`, `contract`, or `delegation`.
- Claude Code session-log support for the Grill-me record check, alongside Codex.
- `docs/architecture/glossary.md` template (`create-if-missing`).

### Changed

- Slim the managed `AGENTS.md` / `CLAUDE.md` entries to hard rules, script gates, triggers, and navigation; the full procedure lives only in `docs/workflow/default-workflow.md`. The entry keeps the shared Grill-me, current-turn wait, and pre-review record-check rules for both modes.
- Every ordinary-development mechanism change, including small ones, now has a plan file with a `json alignment` block; read-only planning writes it outside the repository and passes it with `--plan`.
- The independent evaluator reads the script results first and judges only what scripts cannot: fidelity to the user's words, missed ambiguous terms, failure signatures, manual rationale, and behavior outside the confirmed criteria.
- Team Loop is frozen: its own files are unchanged, it keeps the shared rules (running `check_alignment.py answers` without `--plan`, same semantics as before), and it has not adopted the alignment gates.

### Removed

- `check_grillme.py`, replaced by `check_alignment.py answers`. Upgrades remove the exact old script; target-owned references outside managed blocks are reported for manual migration.

## [0.5.1] - 2026-11-27

### Changed

- Put the complete default-development procedure directly in the managed `AGENTS.md` / `CLAUDE.md` entries and the source repository's root `AGENTS.md`. Preserve that text during installation and upgrade alongside the corresponding topic copies and project-owned rules.
- Require Grill-me before engineering-plan review and delivery. After asynchronous native questions, keep the current turn active through actual interruptible waits until user answers or explicit task steering arrives; replace the former instruction to end the turn while answers remain pending.
- Check real native-question calls and cited user answers with the workflow-owned `check_grillme.py` before plan review. Missing question records require an explicit explanation and original decision sources, checked by the independent evaluator before plan content.
- Distinguish initial review from recheck in both default development and Team Loop, across shared evaluator rules, dispatch bundles, role capsules, and entry docs. Complete the promised implementation and wiring before initial review; recheck original findings, repairs, and direct effects rather than reopening unchanged work.
- Require original grounds and a repair-to-impact causal link for new blocking recheck findings. Review independent additions only within their added scope, keep unrelated issues and optional suggestions non-blocking, and end at the original requirements instead of clearing every suggestion or using a fixed review-round limit.
- Activate development workflows only for the current user's explicit mechanism-change request or its engineering plan. Normal execution, recovery, troubleshooting, business plans and reports do not self-trigger Grill-me or development review, even after a fault or an agent-authored repair proposal.
- Preserve explicit execution-only / no-review limits and existing business planner, reviewer, Oracle and feedback stages. Verify task authorization before development-review dispatch; a misrouted evaluator ends as not applicable without blocking the business task.
- Review the authority, reasoning, and scope of consequential rules and test expectations, including the reviewer's own findings. Existing code, tests, or self-labelled confirmed documents do not establish authorization, and same-algorithm replay does not independently prove business semantics.
- Carry rule and expectation sources through the existing Spec, Review Request, and Team Loop Evaluation Bundle. Verify findings before acting, investigate missing evidence, and reserve user arbitration for genuine business choices or contract conflicts; preserve existing validation roles and permissions.

### Removed

- Retire the standalone audit-first workflow from bootstrap and Team Loop dispatch. Upgrades remove the exact old workflow file and its stale `.new` copy.

## [0.5.0] - 2026-11-05

### Added

- Confirmed Spec handoff in the existing active plan when cross-session continuity is needed, while durable terminology and interface contracts stay in the project's canonical documents and executable definitions.
- Grill-with-docs: trace affected terms and contracts through actual producers, consumers, and existing validation before asking about unresolved choices; write decisions back to the same plan and update formal contracts during authorized implementation.
- Lightweight independent review before formal plan delivery, including plan-only work, in both default development and Team Loop. Check original requirements and corrections against the plan without requiring future implementation evidence.

### Changed

- Share evaluator criteria across planning and implementation: find omitted or weakened requirements, unauthorized consequential choices, assumptions promoted to facts, plan/implementation differences, unsupported completion claims, and assumptions shared by code and tests.
- Preserve relevant user quotes, corrections, decision sources, and stage-specific delivery claims in Review Requests and Evaluation Bundles. Implementers still recheck original requirements and the revised plan before editing.
- Route Team Loop planning gaps through Leader to Planner and implementation gaps to Generator. Agents investigate factual gaps; genuine intent or contract disputes use native question cards. Low-severity or residual-risk labels cannot waive explicit requirements.
- End plan-only work after reviewed plan delivery without dispatching Generator or demanding its results. Plan review neither grants implementation authorization nor replaces implementation review or existing user approval requirements.
- Reuse one formal validation entry per contract or verification scope, with shared executable definitions and actual consumers; distinguish planned checks, executed evidence, and uncovered behavior.
- Align the Chinese README, docs index template, kernel versions, and managed-block markers with the current workflow.

## [0.4.0] - 2026-11-05

### Added

- Lightweight default development in `default-workflow.md`: the main agent plans and implements, clarifies consequential unresolved choices through a built-in Grill-me step, and dispatches a fresh read-only evaluator afterward.
- `independent-evaluator.md` with a scoped Review Request, original-requirement and consumer tracing, facts-versus-assumptions review, direct repair feedback, factual follow-up, and user arbitration for genuine disputes.

### Changed

- Drive planning-time Grill-me with native structured question cards (`request_user_input_async` when exposed), actual user answers, same-plan writeback, and dependent question rounds. Recommendations, preselection, tool returns, request cleanup, and elapsed time do not count as confirmation; explain actual tool restrictions before using text choices.
- Clarify consequential choices before formal plan delivery, including plan-only tasks: identify the original user decision, contract, or explicit delegation; ask about remaining proposals before treating them as settled. Agent-selected defaults and "first version" scope choices cannot silently bypass Grill-me. Preserve draft-first requests and existing implementation freedom without adding blanket plan approval.
- Keep facts, user decisions/contracts, agent assumptions, and unknowns distinct, especially when writing plans, execution conditions, documentation, and completion claims.
- Install/update the new default alongside explicitly triggered Team Loop; requesting an independent evaluator alone does not start Team Loop. Keep retired planner schemas retired and preserve explicit target restrictions.
- Synchronize agent entries, docs indexes, and bootstrap/update manifests. Describe ordinary development and Team Loop dispatch in both README entries.

## [0.3.1] - 2026-10-19

### Changed

- Put installation instructions before the project introduction in both README languages.
- Remove the unofficial-project disclaimer section and its English equivalent from the README.
- Update the README status, kernel version, and managed-block versions to 0.3.1.

## [0.3.0] - 2026-10-19

### Changed

- Keep only prompt-triggered Team Loop for coding collaboration. Untriggered tasks receive no round types, output schemas, startup checks, or subagent scheduling.
- Remove normal-workflow planner schemas, collaboration/startup/prompt templates, and the legacy `@planner` alias; synchronize agent entries, role contracts, manifests, and indexes.
- Simplify installation to clone → copy the entire bootstrap prompt → send it in any target project agent conversation. Bootstrap can use an external checkout or a temporary clone.
- Add `remove-workflow` upgrade instructions for exact retired files while preserving target project facts and content outside managed blocks.
- Set the kernel version, managed-block versions, and README status to 0.3.0.

## [0.2.0] - 2026-08-07

### Changed

- Renamed "Team Mode" to "Team Loop" across all files.
- Normal workflow is now the explicit default; no longer defaults to subagent scheduling or independent planner/generator/evaluator roles.
- `@planner` is now a legacy-compat alias for `plan-only` or `read-only audit`, not an independent planner mode.
- `plan-gated` / `auto-execute` descriptions no longer bind to risk levels; they are Team Loop internal pacing choices.
- Leader is explicitly forbidden from implementing changes directly.
- `files_read` replaced by `freshly_read` / `satisfied_from_verified_cache` in Read Scope Ack.
- Execution prompt structure changed from 7 sections to 8 (removed "建议的并行只读审计", added "建议实现路径").
- Session startup protocol changed from mandatory to on-demand for low-risk tasks.
- Removed project-specific examples (Supabase, `author_user_id`, posting contracts) and replaced with generic language.
- Docs maintenance now distinguishes the per-turn docs impact micro loop from the manually triggered `$docs-review` macro loop and emits `reconciliation_recommended` without automatic invocation.
- `$docs-review` now protects canonical semantic coverage during cleanup, reconciles completed-plan bodies instead of adding header-only status overrides, validates navigation-like inline paths, and requires explicit release scope/blocking for active plans when a release scope is frozen.
- `$docs-review` now assigns every deterministic finding an exact disposition, pins finding keys to a scanner manifest, detects locally unscoped archive language, repeated Markdown tables, bare `.md` references, and missing navigation directories, and machine-validates independent-auditor clause/file coverage before accepting a pass.
- Human arbitration in `$docs-review` now expands maintenance-omission, manual-removal, superseded/reverted, partial-completion, and lost-evidence hypotheses before presenting choices.
- `$docs-review` v3 upgrades to scanner schema 5 and plan schema 3, adds a closed audit-scope manifest plus executable edit contracts, validates active-plan indexes, repository path/glob prefixes, machine-specific absolute paths, canonical transfers, path rewrites, and lifecycle moves; older scanner or plan schemas must restart in Plan Mode.
- Independent closure now uses size-bounded, scope-pruned shard auditors followed by a fresh synthesis auditor, preserves raw report JSON, separately validates Markdown coverage and authorized support-file reads, distinguishes docs/implementation/evidence/process defects, and supports hash-safe reuse of unchanged passing shards only.
- Default `AGENTS.md` and `CLAUDE.md` templates no longer embed the optional `docs-review` skill guide; the bundled skill remains package-only and explicitly installable.

### Added

- Workflow update protocol: `UPDATE_PROMPT.md`, `UPDATE_MANIFEST.md`, `workflow-kernel/VERSION`, and `docs/workflow/update-policy.md`.
- Ownership-based upgrade strategies: `replace-workflow`, `managed-block`, `create-if-missing`, and `never-overwrite`.
- Optional, explicit-only `$docs-review` skill for Plan Mode fact reconciliation and approved docs-only apply.
- Standard-library `scan_docs.py`, `validate_docs_review.py`, `prepare_closure_audit.py`, `validate_closure_audit.py`, and `merge_closure_audits.py` tools with structured JSON, scope/symlink safety, hard plan gates, deterministic sharding, strict raw-report validation, and fresh synthesis dispatch.
- Installer flags `--install-docs-review`, `--skill-root`, and `--force-skill`, including exact-target backup and identical-copy no-op behavior.
- `role_session_reuse`: planner / scout may be reused with freshness checks; generator / evaluator are fresh each round.
- `Planner Delta Output` and `Scout Delta Evidence` short-form templates for reused roles.
- `delta_output_required` flag in Team Loop context bootstrap.
- `implementation_owner: generator` in Team Loop output.
- `generator_result` / `generator_read_scope_ack` as required output fields; missing them triggers `blocked / protocol_violation`.
- Evaluator model strategy: `gpt-5.4 medium` by default; other roles `gpt-5.5 high`.

## [0.1.0] - 2026-05-10

### Added

- Initial public preview of Codex-teammode Workflow.
- `workflow-kernel/` with `AGENTS.md`, `CLAUDE.md`, `docs/workflow/*`, `docs/planner/*`, and `workflow/audit-first.md`.
- `docs-structure-template/` with a generic target-repo docs scaffold.
- `BOOTSTRAP_PROMPT.md` for one-shot installation into a target repo.
- `MANIFEST.md` and `CURRENT_DOCS_STRUCTURE.md` reference docs.
- Bilingual README entry: `README.md` plus Chinese-focused `README.zh-CN.md`.
- Top-level OSS metadata: `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, GitHub issue templates, PR template, and MIT license.
- `install.sh` with `--dry-run`, `--force`, and `--no-clipboard`.

### Changed

- Set the public project name to Codex-teammode Workflow.
- Renamed the install payload folder to `codex-teammode-workflow/`.
- Explicitly supports Codex and Claude Code as first-class targets.
- Installer now copies release metadata such as `LICENSE` and `CHANGELOG.md` into the payload to avoid broken local links.
- Kernel language is kept Chinese-first while top-level docs provide bilingual onboarding.

### Sanitized

- Removed concrete sample project files from `examples/`.
- Removed source-domain examples and replaced them with generic high-risk workflow language.
- Removed local editor/agent settings and pre-launch issue parking notes from the public package.
- Added an unofficial-project disclaimer for OpenAI affiliation.
