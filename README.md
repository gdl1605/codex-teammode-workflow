# Codex-teammode Workflow

> 中文优先 / English below.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](./LICENSE)
[![Status](https://img.shields.io/badge/status-v0.8.0-blue.svg)](./CHANGELOG.md)

## 安装

1. Clone 本仓库到本地：

   ```bash
   git clone https://github.com/gdl1605/codex-teammode-workflow.git
   ```

2. 打开 clone 得到的目录，复制 [`BOOTSTRAP_PROMPT.md`](./BOOTSTRAP_PROMPT.md) 的全部内容。
3. 在任意一个你想安装工作流的项目中打开 agent 对话（如 Codex 或 Claude Code），粘贴并发送即可。Agent 会读取工作流，并将它安装到当前项目。

## 这是什么

Codex-teammode Workflow 为 **Codex** 和 **Claude Code** 提供可安装到项目里的协作规则、启动提示和文档结构。两种执行模式共用一个项目 Wiki。

**普通执行**是默认入口。日常运行、恢复、排障和业务报告沿项目原流程；用户明确要求改机制或规划该变更时，进入[普通开发](#普通开发工作流)。[Team Loop](#team-loop-工作流) 在用户显式启用后由 Leader 调度团队。

安装时，agent 自动生成或合并 `docs/` **项目 Wiki**，索引为 `docs/README.md`。开发收口时，agent 按[文档维护规则](./workflow-kernel/docs/workflow/docs-maintenance.md)更新受影响的主文档；长期积累的冗余和过期内容用 [`$docs-review`](#docs-review-skill) 定期清理。

![项目 Wiki：安装生成 → 增量更新 → 定期用 $docs-review 清理](./assets/project-wiki.svg)

## 普通开发工作流

**先对齐，再实现。** 你的构想、agent 的计划、实际的实现，落到同一种单位上：你按场景说清的术语、带出处的决策、你确认过的验收条件。每一步都留下脚本能核对的记录，而不是只靠 prompt 自觉。入口 `AGENTS.md` / `CLAUDE.md` 只保留硬规则、脚本门禁和导航，完整流程在 [`default-workflow.md`](./workflow-kernel/docs/workflow/default-workflow.md)。

![普通开发：草案 → Grill-me → 概念澄清 → 决策与验收确认 → 审查 → 实施 → 红绿校验 → 审查](./assets/default-development.svg)

1. **形成草案。** 对照原要求、有效合同和当前实现，区分事实、已确认的决定和建议。
2. **强制完成 Grill-me。** 首轮明确你最担心的错误，写成一条决策，并用至少一条验收条件专门检查。你已说清的内容直接引用。主 agent 查证事实，沿用有出处的决定和委托。新增关键取舍用原生卡片说明选项、影响和推荐。独立问题同轮提交。发卡后在当前回合持续等待，收到实际回答后再问依赖它的问题。
3. **概念澄清。** 有歧义、并且不同理解会改变验收结果的术语，由你按具体场景判定「算 / 不算」，每个术语至少一正一反，写入 `docs/architecture/glossary.md`。只给抽象定义不算说清。
4. **写决策和验收条件。** 每条决策附出处：你的原话、卡片回答、合同或明确委托。每条验收条件写明覆盖哪些决策、可观察的行为和类型：
   - `change`：旧代码上检查必须失败，而且失败内容就是预期的那个分歧；新代码上必须通过。
   - `preserve`：新旧代码上都必须通过，用来守住「不算」的场景。
   - 写不成命令的（文档措辞、UI 观感、外部系统）标 `manual`，须你确认。
5. **一条验收条件一张卡。** 每张卡先写决策、预期结果和检查方式，分三行列出覆盖场景、排除场景和样本来源，再用具体场景解释已知限制的依据和影响。你可以逐张翻看，一次提交。默认采用各卡第一项，你只需写出例外。意见明确的直接改，只有还需要你决定的条目才会再问。见[卡片示例](./workflow-kernel/docs/workflow/default-workflow.md#⑤-ac-确认)。
6. **核对记录与计划。** `check_alignment.py answers --plan` 核对原话、实际回答、委托和合同出处。`plan` 核对决策覆盖、术语的正反场景及每条验收的确认记录。两项 ready 后，`review inventory` 从方案原文列出位置。两位全新上下文的只读 evaluator 并行工作，一位核对需求与验收，另一位逐条件反查隐含前提。主 Agent 用 `review coverage` 核对两份原始回报并补查遗漏。仅规划任务在计划交付后结束。
7. **按授权实现。** 先用 `review start` 记录已有改动，写验收检查，再实现。
8. **红绿校验，再独立核验实现。** `check_alignment.py verify` 在临时 worktree 里检出基线跑一遍，在当前工作树再跑一遍：change 类须旧红新绿，preserve 类须两边都绿，manual 项单列为「未机器验证」。通过后，按实际变更再次并行审查。清单保留各类文件的改动片段，Python 还会拆出复合判断中的独立条件。

**规划和实现各最多改两轮。** 一次修正加一次定向复审算一轮。两轮后仍有问题，主 Agent 暂停修改，按影响、触发可能性和修复成本给出建议，交你决定。

Codex 在规划、实现和定向复审中让 `general` 使用 `gpt-6.1-sol`，`specialist` 使用 `gpt-6.2-sol`。其他宿主沿用默认模型。回执按子线程列出约定、派发和启动型号，差异仅作提示。

[查看并行审查与补查流程](./workflow-kernel/docs/workflow/default-workflow.md#双人独立审查与补查仅普通工作流)。已知限制随对应验收卡展示，审查新发现的限制当场说明。脚本检查位置覆盖，主 Agent 另核业务依据。

例如「防止重复导入」。只说这一句，agent 可能把「用同一文件新建任务」也拦掉。概念澄清时你判定「同一任务重试 3 次」算重复、「同一文件新建任务」不算，于是计划里有两条验收：

| 验收条件 | 类型 | 旧代码 | 新代码 |
|---|---|---|---|
| 同一任务重试 3 次只写入一份 | change | 失败，输出含「写入了 3 份」 | 通过 |
| 同一文件新建任务仍能写入 | preserve | 通过 | 通过 |

计划默认落在 `docs/plans/active/<slug>.md`，机读部分是一个 `json alignment` 代码块，格式见 [`default-workflow.md`](./workflow-kernel/docs/workflow/default-workflow.md#计划文件与-alignment-块)。普通开发与 Team Loop 都区分 `review_phase: plan / implementation`（规划 / 实现）和 `review_kind: initial / recheck`（首次 / 复审）；复审只覆盖原问题、修复及直接影响，达到原要求即收口。核验角色见 [`independent-evaluator.md`](./workflow-kernel/docs/workflow/independent-evaluator.md)。

## Team Loop 工作流

> **Team Loop 目前冻结。** 它沿用两种模式共用的 Grill-me、等待和送审前记录校验，未同步 v0.6 的概念澄清、验收条件和脚本门禁。

**Leader 拆分任务，调度 agent 团队自动推进规划、实现、验收和返工。** 基本错误由团队在交付前处理；计划里由团队负责的验收条款全部通过后，Leader 把结果和证据交给人做最终验收。

![Team Loop：规划 → 实现 → 内部验收（缺口返工） → 人工验收](./assets/team-loop.svg)

用户本轮明确要求机制变更或其工程方案，并指定 `@team-loop`、`Team Loop` / `teamloop` 或 Leader 调度时启用。同一会话中，Leader 统一调度、交接和验证；Generator 负责实现，各 subagent 只向 Leader 回报。

### 一轮怎样调度

```text
Leader 派 Planner → 澄清关键取舍 → fresh Evaluator 轻量审计划 → Leader 安排修正
→ 仅规划则交付；已授权实施则按模式放行 → Generator 回查原要求并实现
→ Leader 验证并派 fresh Evaluator → 回报 Leader → 返工或人工验收
```

1. **先派 Planner。** 只读核对需求和当前代码，给 Leader 返回目标、允许与禁止的修改范围、实现建议和核验重点。
2. **先核验计划，再按模式放行。** Leader 把相关原话、纠正、决定来源和计划交 fresh Evaluator 轻量核对；明确遗漏回 Planner 修订，事实补证，真实歧义由 Leader 发原生卡片。仅规划交付后结束；已授权实施时，`plan-gated` 等用户批准计划，`auto-execute` 不新增批准。Generator 仍回查原话、修订计划和当前代码。
3. **需要时插入 Scout。** Generator 缺证据时向 Leader 提出 `Scout Request`。Leader 决定是否派只读 Scout；Scout 把证据交回 Leader，由 Leader 整理成 `Evidence Pack` 再交 Generator。Scout 不是每轮固定步骤。
4. **验证后再派 Evaluator。** Leader 运行必要验证，提供原话、纠正、修订计划、实际 diff、读取范围、验证结果及完成声明。Evaluator 按共用核验原则追真实行为，检查要求弱化、遗漏、计划与实际偏离、假设混写及声称已做却无证据，只向 Leader 回报。
5. **Leader 处理返工或交回用户。** 确定缺口交对应角色修正，不能仅因 P2 / P3 标签或列为 residual risk 就忽略明确违反要求的项。授权实施后核验收口停在 `human_acceptance_required`，真实阻塞报 `blocked`；仅规划注明未实施，不能因没有 Generator 结果判阻塞。最终验收由用户决定。

Leader 派发时提供裁剪过的 `Context Bootstrap`，用 `Read Scope Ack` 确认角色实际读了哪些材料。Planner 和 Scout 核对材料仍有效后可以复用；Generator 和 Evaluator 每轮使用新会话。

完整调度、触发示例与返工条件见 [`team-loop.md`](./workflow-kernel/docs/workflow/team-loop.md)；最小上下文和角色约定见 [`team-loop-core.md`](./workflow-kernel/docs/workflow/team-loop-core.md) 与[角色文件](./workflow-kernel/docs/workflow/team-loop-roles/)。

## 适用对象

- 使用 Codex 或 Claude Code 的个人开发者
- 希望统一 AI 协作规则的小团队
- 经常被上下文丢失、想象式修复、未审计执行困扰的 AI coding agent 重度用户

## 安装后会生成什么

目标 agent 会读取工作流内核，审计目标仓库，并创建或合并：

```text
AGENTS.md                          # Codex / AGENTS.md-aware tools 入口
CLAUDE.md                          # Claude Code 入口，与 AGENTS.md 同步
scripts/codex-workflow/
  check_alignment.py               # 记录、计划、红绿验证与审查覆盖
docs/
  README.md                        # docs 入口地图
  workflow/                        # 普通开发、独立 evaluator、Team Loop、docs maintenance
  product/                         # 项目事实占位，需按目标仓库填写
  architecture/                    # 架构占位，需按目标仓库填写；glossary.md 存概念澄清后的术语
  handoff/                         # 跨会话 handoff
  plans/                           # active / completed plans
  evidence/                        # audit evidence
```

## 升级旧项目

当目标项目已经安装过旧版工作流时，不要重新粘贴 bootstrap prompt 做全量覆盖。把新版 `codex-teammode-workflow/` 文件夹放进目标项目后，粘贴 [`UPDATE_PROMPT.md`](./UPDATE_PROMPT.md)。

升级流程按 [`UPDATE_MANIFEST.md`](./UPDATE_MANIFEST.md) 的 ownership 策略执行：

- **workflow kernel**：按清单原地替换普通开发与 Team Loop 内核，移除精确列出的退役文件及其旧 `.new` 副本。
- **mixed files**：`AGENTS.md`、`CLAUDE.md`、`docs/README.md` 只替换 `codex-teammode:managed` block，保留 block 外的目标项目规则。
- **0.5.x → 0.6**：入口 managed block 换成精简版，旧 `scripts/codex-workflow/check_grillme.py` 被移除并由 `check_alignment.py` 取代；`docs/architecture/glossary.md` 仅在缺失时创建。block 外仍引用 `check_grillme` 的地方只列出，不自动改写。
- **target facts**：`docs/product/*`、`docs/architecture/*`、`docs/handoff/*`、`docs/plans/*`、`docs/evidence/*` 永不自动覆盖。

升级完成后，目标项目应写入 `docs/workflow/.codex-teammode-version`，用于记录版本和已安装文件 hash。后续升级会用这个 marker 做基线和报告，但 workflow kernel 仍按新版原地替换。

## 重要边界

安装包提供**工作流规则和文档骨架**，项目事实以目标项目为来源。当前代码是实现事实的首要证据；业务意图、部署、人工验收和法务状态各有相应依据。

## Docs Review Skill

[`$docs-review`](./skills/docs-review/SKILL.md) 是项目 Wiki 的定期清理 skill，可通过安装器的 `--install-docs-review` 选项安装。日常 `docs impact` 写回本轮变化；`$docs-review` 由人显式启动，集中处理多轮积累的重复、过期说法和混入当前说明的历史记录。

**Agent 整理文档。** 自动扫描并对照代码、合同和已有证据，提出合并重复说明、替换过期结论、归档已验收计划的方案。每项长期事实归到一份主文档，其他位置留简短链接；有用的历史和证据按时间或版本保留。

**人确认边界和关键事实。** 人确定清理范围和可改的文档，裁决需要人工确认的业务意图和历史验收。Agent 把结论锚定到相应证据或人工确认的具体范围，证据待补的事项保留为待核实。

建议在每月复盘或里程碑收口时运行：

1. **Plan Mode**：`$docs-review` 只读检查整个 Wiki；`$docs-review scope=docs/product` 只检查指定目录及其直接依赖。Agent 给出清理方案、证据和待确认事项。
2. **Default Mode**：人批准方案后，在同一任务运行 `$docs-review apply`。Agent 核对文档基线，只修改批准的 Markdown 文档，再由独立核验者复核清理结果。

完整协议见 [`SKILL.md`](./skills/docs-review/SKILL.md)，各类事实的依据见[事实模型](./skills/docs-review/references/fact-model.md)。

## 当前状态

当前版本为 v0.8.0，变更见 [CHANGELOG.md](./CHANGELOG.md)。核心内核中文优先，README 提供中英双语入口，支持 Codex 和 Claude Code。其他工具可参考 AGENTS.md/CLAUDE.md 约定自行适配。

## 贡献

欢迎贡献：

- 更清晰的 workflow kernel 表达
- Codex / Claude Code 使用反馈
- 英文翻译
- 更好的安装脚本和一致性检查
- 泛化、脱敏、可复用的示例模板

见 [`CONTRIBUTING.md`](./CONTRIBUTING.md)。

路线图见 [`ROADMAP.md`](./ROADMAP.md)，支持渠道见 [`SUPPORT.md`](./SUPPORT.md)。

## License

[MIT](./LICENSE).

---

## English

### Installation

1. Clone this repository locally:

   ```bash
   git clone https://github.com/gdl1605/codex-teammode-workflow.git
   ```

2. Open the cloned directory and copy the entire contents of [`BOOTSTRAP_PROMPT.md`](./BOOTSTRAP_PROMPT.md).
3. Open an agent conversation in any project where you want the workflow installed, paste the contents, and send. The agent will read the workflow and install it into that project.

### About

Codex-teammode Workflow provides installable collaboration rules, a bootstrap prompt, and a docs scaffold for **Codex** and **Claude Code**. The two execution modes share a project wiki.

**Default execution** follows the project's existing process for routine work. Explicit requests to change a mechanism or plan that change enter [default development](#default-development-at-a-glance). [Team Loop](#team-loop-at-a-glance) is an explicit choice to have a Leader coordinate the agent team.

The agent creates or merges the `docs/` **project wiki** during installation, with `docs/README.md` as its index. It [updates the affected docs](./workflow-kernel/docs/workflow/docs-maintenance.md) after development work. [`$docs-review`](#docs-review-at-a-glance) periodically clears accumulated duplicates and stale material.

### Default Development At A Glance

**Align first, then implement.** Your intent, the agent's plan, and the implementation are expressed in the same units: terms you settled with concrete scenarios, sourced decisions, and acceptance criteria you confirmed. Each step leaves records a script can check instead of relying on prompt discipline alone. `AGENTS.md` / `CLAUDE.md` keep only hard rules, script gates, and navigation; the full procedure lives in [`default-workflow.md`](./workflow-kernel/docs/workflow/default-workflow.md).

1. **Draft the plan.** Read the original request, governing contracts, and current implementation. Separate facts, confirmed decisions, and proposals.
2. **Clarify with Grill-me.** Identify the failure you most want to avoid in the first round, using your own words when already specified. Record it as a decision with at least one dedicated acceptance criterion. Investigate facts and reuse existing decisions or explicit delegation. Present open choices in native question cards with options, consequences, and a recommendation. Ask independent questions together, keep the turn active and wait for actual answers, then ask dependent questions.
3. **Clarify concepts.** For each ambiguous term whose meaning changes acceptance, you judge concrete scenarios as counting or not, with at least one of each. Terms go to `docs/architecture/glossary.md`.
4. **Write decisions and acceptance criteria.** Every decision cites its source: your words, a card answer, a contract, or explicit delegation. Every acceptance criterion names the decisions it covers, an observable behavior, and a kind:
   - `change`: the check must fail on the baseline with the predicted failure content, and pass on the new code.
   - `preserve`: the check must pass on both, guarding the scenarios that do not count.
   - Criteria that cannot be a command are `manual` and need your confirmation.
5. **Review one criterion per card.** Each card shows the decision, expected outcome and check. Three lines list the scenarios covered, exclusions and sample source, followed by a plain-language example. Submit the group once. The first option is the recommendation, so you only need to specify exceptions. The agent applies clear instructions directly and follows up on open choices.
6. **Check the records and review the plan.** `check_alignment.py answers --plan` checks contract references and matches quotes to your messages or submitted answers. `plan` checks decision coverage, both verdicts for each term and the approval source for each criterion. Two independent read-only evaluators work in parallel. Codex assigns `gpt-6.1-sol` to the general reviewer and `gpt-6.2-sol` to the specialist who challenges decision conditions. The same assignments apply during implementation and targeted rechecks. Other hosts use their defaults. Plan-only work ends on delivery.
7. **Implement within authorization.** Record existing edits with `review start`, write the acceptance checks, then implement.
8. **Verify and review the implementation.** `verify` runs the automated checks against the baseline and current tree and lists manual checks separately. `review inventory` enumerates the changes and individual Python predicates for the two reviewers. At each review, `review coverage` reconciles both original reports with the inventory. The main agent resolves gaps and judges the evidence.

**Planning and implementation each allow up to two rounds of fixes and targeted rechecks.** If issues remain, the main agent pauses edits and describes their impact, likelihood and repair cost so you can decide how to proceed.

For example, "prevent duplicate imports" could also block a new job that reuses the same file. You judge that retrying the same job three times counts and a new job with the same file does not. The plan then holds a `change` criterion (three retries write one copy; on the old code the check fails with "wrote 3 copies") and a `preserve` criterion (a new job still writes; passes on both).

Both workflows distinguish `review_phase: plan / implementation` from `review_kind: initial / recheck`. Rechecks cover only the original findings, fixes, and their direct effects, and review ends when the original requirements are met. See [`default-workflow.md`](./workflow-kernel/docs/workflow/default-workflow.md) and [`independent-evaluator.md`](./workflow-kernel/docs/workflow/independent-evaluator.md).

### Team Loop At A Glance

> **Team Loop is frozen for now.** It keeps the shared Grill-me, wait, and pre-review record-check rules and has not adopted the v0.6 concept clarification, acceptance criteria, or script gates.

**The Leader splits the task across an agent team and automatically coordinates planning, implementation, and internal acceptance checks.** When a check finds a gap, the Leader sends it back for rework and a focused recheck. Once every acceptance criterion assigned to the team in the plan passes, the Leader hands the result and evidence to the user for final acceptance. The team handles basic errors before handoff.

Start Team Loop when the current user explicitly requests a mechanism change or its engineering plan and selects `@team-loop`, `Team Loop`, `teamloop`, or Leader-driven delegation. The Leader coordinates handoffs and validation within the chat. The Generator implements, and each subagent reports to the Leader.

1. **Dispatch Planner first.** The read-only Planner returns the goal, allowed and forbidden scope, a proposed approach, and review focus.
2. **Review the plan before dispatch.** Leader gives a fresh Evaluator the relevant user quotes, corrections, decision sources, and plan. Definite omissions return to Planner; agents investigate factual gaps; Leader asks the user about genuine choices. Plan-only work ends on delivery. For authorized implementation, `plan-gated` waits for plan approval and `auto-execute` adds no approval step. Generator still reads the original request, revised plan, and current code.
3. **Add Scout on demand.** Generator sends a Scout Request to Leader. If approved, a read-only Scout returns evidence to Leader, who curates an Evidence Pack and hands it back to Generator.
4. **Validate and review implementation.** Leader sends original quotes and corrections, the revised plan, actual diff, read scope, results, and completion claims to another fresh Evaluator. It checks requirements against real behavior and reports only to Leader, using the shared review criteria.
5. **Route rework or hand off.** Definite gaps return to the responsible role for a cause-level repair. Leader sends a scoped `recheck` with the original findings, repair delta, and direct effects; severity alone cannot reopen unchanged work, and low severity cannot waive an in-scope requirement. End review when the original requirements are met. Authorized implementation stops at `human_acceptance_required` or a real `blocked` state. Plan-only delivery states that no implementation occurred and does not require Generator results. The user makes the acceptance decision.

Leader sends a scoped Context Bootstrap and checks each role's Read Scope Ack. Planner and Scout can be reused after checking freshness. Generator and Evaluator use fresh sessions each round.

See [`team-loop.md`](./workflow-kernel/docs/workflow/team-loop.md) for the dispatch protocol, trigger template, and rework criteria, and [`team-loop-core.md`](./workflow-kernel/docs/workflow/team-loop-core.md) for the minimal context.

### Updating An Existing Project

Copy in the newer package and paste [`UPDATE_PROMPT.md`](./UPDATE_PROMPT.md). Updates replace the workflow kernel in place, remove the exact retired files listed in the [update manifest](./UPDATE_MANIFEST.md), and preserve the target project's facts. Upgrading from 0.5.x slims the entry managed blocks, replaces `check_grillme.py` with `check_alignment.py`, and creates `docs/architecture/glossary.md` only when missing.

### Docs Review At A Glance

[`$docs-review`](./skills/docs-review/SKILL.md) is an optional skill for periodic project wiki cleanup, installed with the `--install-docs-review` option. Routine `docs impact` records changes from each task. A person starts `$docs-review` to address duplicates, stale claims, and historical material mixed into current docs.

**The agent organizes the wiki.** It scans the docs, checks code, contracts, and evidence, then proposes merging duplicates, updating stale claims, and archiving accepted plans. Each lasting fact has one owning doc, with brief links elsewhere and useful history kept with its date or version.

**A person confirms the scope and key facts.** They confirm which docs can change and settle questions of business intent or historical acceptance. The agent ties each conclusion to its evidence or the scope of the human decision, and marks open facts for verification.

A monthly review or the end of a milestone is a good time to start:

1. **Plan Mode**: `$docs-review` reviews the whole wiki read-only, and `$docs-review scope=docs/product` covers one directory and its direct dependencies. The agent presents a cleanup plan, evidence, and questions.
2. **Default Mode**: After approval, `$docs-review apply` runs in the same task, checks the baseline, and edits only approved Markdown files. An independent reviewer verifies the result.

The [skill protocol](./skills/docs-review/SKILL.md) and [fact model](./skills/docs-review/references/fact-model.md) give the full rules.
