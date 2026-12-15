# Codex-teammode Update Manifest

> Schema version: 1
> Package version source: `workflow-kernel/VERSION`
> Target marker: `docs/workflow/.codex-teammode-version`

This file defines how a newer `codex-teammode-workflow/` package updates an older target project installation.

The update rule is ownership-based:

- Workflow-owned files replace old workflow files in place.
- Mixed files are updated only inside managed blocks.
- Target project facts are never overwritten.

## Managed Block Markers

Use managed blocks in mixed files:

```md
<!-- codex-teammode:managed:start scope=<scope> version=<version> -->
... workflow-owned content ...
<!-- codex-teammode:managed:end -->
```

Everything outside the block belongs to the target project and must be preserved.

## Strategies

| Strategy | Meaning |
|---|---|
| `replace-workflow` | Replace the target file in place from the package. Use for workflow-owned files only. Do not create `.new` siblings for this strategy; old workflow files are meant to be replaced by the new workflow. If `<target>.new` exists from a previous update attempt, remove it after replacing the target file. |
| `remove-workflow` | Remove only an exact retired workflow-owned path listed below and its stale `.new` sibling. Do not delete a directory recursively or any target-owned files. |
| `managed-block` | Replace only the content between `codex-teammode:managed` markers. If markers are missing, do not overwrite; report the required managed block insertion for human review. |
| `create-if-missing` | Create from template only when the target path is missing. Existing target files are preserved. |
| `never-overwrite` | Never update automatically. These paths hold target project facts, plans, handoff, or evidence. |
| `marker-file` | Write update metadata for future clean/dirty checks. This file is generated from update results, not copied verbatim. |
| `package-only` | Keep inside the copied `codex-teammode-workflow/` package. Do not copy into target root workflow docs. |

## Target File Strategy

| Source path in package | Target path | Strategy |
|---|---|---|
| `workflow-kernel/VERSION` | `docs/workflow/.codex-teammode-version` | `marker-file` |
| `workflow-kernel/AGENTS.md` | `AGENTS.md` | `managed-block` |
| `workflow-kernel/CLAUDE.md` | `CLAUDE.md` | `managed-block` |
| `workflow-kernel/docs/README.md` | `docs/README.md` | `managed-block` |
| `workflow-kernel/docs/workflow/docs-maintenance.md` | `docs/workflow/docs-maintenance.md` | `replace-workflow` |
| `workflow-kernel/docs/workflow/default-workflow.md` | `docs/workflow/default-workflow.md` | `replace-workflow` |
| `workflow-kernel/scripts/codex-workflow/check_alignment.py` | `scripts/codex-workflow/check_alignment.py` | `replace-workflow` |
| `workflow-kernel/docs/workflow/independent-evaluator.md` | `docs/workflow/independent-evaluator.md` | `replace-workflow` |
| `workflow-kernel/docs/workflow/team-loop-core.md` | `docs/workflow/team-loop-core.md` | `replace-workflow` |
| `workflow-kernel/docs/workflow/team-loop.md` | `docs/workflow/team-loop.md` | `replace-workflow` |
| `workflow-kernel/docs/workflow/team-loop-roles/leader.md` | `docs/workflow/team-loop-roles/leader.md` | `replace-workflow` |
| `workflow-kernel/docs/workflow/team-loop-roles/planner.md` | `docs/workflow/team-loop-roles/planner.md` | `replace-workflow` |
| `workflow-kernel/docs/workflow/team-loop-roles/generator.md` | `docs/workflow/team-loop-roles/generator.md` | `replace-workflow` |
| `workflow-kernel/docs/workflow/team-loop-roles/scout.md` | `docs/workflow/team-loop-roles/scout.md` | `replace-workflow` |
| `workflow-kernel/docs/workflow/team-loop-roles/evaluator.md` | `docs/workflow/team-loop-roles/evaluator.md` | `replace-workflow` |
| `workflow-kernel/docs/workflow/update-policy.md` | `docs/workflow/update-policy.md` | `replace-workflow` |
| `docs-structure-template/docs/product/current-state.md` | `docs/product/current-state.md` | `create-if-missing` |
| `docs-structure-template/docs/product/active-directions.md` | `docs/product/active-directions.md` | `create-if-missing` |
| `docs-structure-template/docs/architecture/system-map.md` | `docs/architecture/system-map.md` | `create-if-missing` |
| `docs-structure-template/docs/architecture/ia-and-navigation.md` | `docs/architecture/ia-and-navigation.md` | `create-if-missing` |
| `docs-structure-template/docs/architecture/domain-boundaries.md` | `docs/architecture/domain-boundaries.md` | `create-if-missing` |
| `docs-structure-template/docs/architecture/glossary.md` | `docs/architecture/glossary.md` | `create-if-missing` |
| `docs-structure-template/docs/handoff/latest.md` | `docs/handoff/latest.md` | `create-if-missing` |
| `docs-structure-template/docs/handoff/archive/README.md` | `docs/handoff/archive/README.md` | `create-if-missing` |
| `docs-structure-template/docs/plans/tech-debt.md` | `docs/plans/tech-debt.md` | `create-if-missing` |
| `docs-structure-template/docs/plans/active/README.md` | `docs/plans/active/README.md` | `create-if-missing` |
| `docs-structure-template/docs/plans/completed/README.md` | `docs/plans/completed/README.md` | `create-if-missing` |
| `docs-structure-template/docs/evidence/README.md` | `docs/evidence/README.md` | `create-if-missing` |
| `skills/docs-review/**` | Package copy only; optional personal skill target is `<skill-root>/docs-review` | `package-only` |

## Retired Workflow Files

On update, remove the exact package-owned files below and their stale `.new` siblings.
Drop their entries from `managed_files` and preserve all other files in those directories.

| Target path | Strategy |
|---|---|
| `scripts/codex-workflow/check_grillme.py` | `remove-workflow` |
| `workflow/audit-first.md` | `remove-workflow` |
| `docs/planner/planner-system.md` | `remove-workflow` |
| `docs/planner/planner-input-template.md` | `remove-workflow` |
| `docs/planner/planner-output-schema.md` | `remove-workflow` |
| `docs/workflow/collaboration.md` | `remove-workflow` |
| `docs/workflow/prompt-template.md` | `remove-workflow` |
| `docs/workflow/session-startup.md` | `remove-workflow` |

Replace the managed blocks in `AGENTS.md` and `CLAUDE.md` with the corresponding source blocks:
the slim 0.7 entry with shared Grill-me, current-turn wait, and pre-review record-check rules,
ordinary-development alignment gates and parallel review of assumptions, workflow triggers, navigation, and docs maintenance guidance.
Remove any previously inlined default-development procedure from the managed block; the full
procedure lives only in `docs/workflow/`;
`docs/README.md` remains the project docs index. Preserve all project-owned content
outside managed blocks, including role, permission, and subagent restrictions. Report any obsolete
workflow routing outside those blocks for manual migration.

## Optional Skill Distribution

`skills/docs-review/**` is versioned inside the workflow package, but a normal bootstrap or
target-project update must not install or overwrite a user's global skill automatically.

- Install it only through `install.sh --install-docs-review`.
- Choose a non-default parent with `--skill-root <path>` when needed.
- An identical installed skill is a no-op.
- A differing installed skill is preserved unless the user also passes `--force-skill`.
- `--force-skill` backs up and replaces only the exact `docs-review` target; it is independent
  from the workflow package's `--force` flag.
- Updating the copied workflow package does not refresh the personal skill. Re-run the
  explicit skill installation command to adopt a newer bundled copy.
- A v3 refresh includes the scanner-schema-5 and plan-schema-3 validators, shard/synthesis
  role files, `prepare_closure_audit.py`, and `merge_closure_audits.py`. Partial file copying
  is unsupported; older scanner or plan artifacts cannot continue apply under v3.

## Never-overwrite Target Areas

These target paths are project-owned after installation:

```text
docs/product/**
docs/architecture/**
docs/handoff/**
docs/plans/**
docs/evidence/**
```

Do not update them automatically. If a workflow release needs a new placeholder or convention in one of these areas, report it as a manual migration note.

## Marker File Format

After a successful update, write or refresh `docs/workflow/.codex-teammode-version` in the target project:

```yaml
version: <workflow-kernel/VERSION>
updated_at: <ISO-8601 timestamp>
update_schema: 1
package_source: codex-teammode-workflow
managed_files:
  <target path>:
    strategy: replace-workflow / managed-block / create-if-missing
    installed_sha256: <sha256 after update>
```

Future updates may compare the current target file hash with `installed_sha256` for reporting:

- If equal, the file was unchanged since the last workflow update.
- If different and the strategy is `replace-workflow`, replace it in place anyway and report that local workflow edits were replaced.
- If different and the strategy is `managed-block`, preserve all content outside the managed block.

## Legacy Adoption

For old installations without `docs/workflow/.codex-teammode-version`:

1. Treat workflow-owned files listed as `replace-workflow` as old workflow files and replace them in place from the package.
2. Do not create `.new` siblings for workflow-owned files.
3. Remove stale `<target>.new` siblings for workflow-owned files after the target file has been replaced.
4. `managed-block` files may only update content inside existing markers; if markers are missing, report the required managed block insertion instead of rewriting project-owned text.
5. `create-if-missing` files are created only when missing.
6. `never-overwrite` paths are skipped.
7. `package-only` paths stay inside the copied package and never modify a personal skill directory.
8. Remove exact retired paths listed under `remove-workflow`, preserving other files.
9. Always write a new marker file after the update; omit retired entries.
