# AGENTS.md

<!-- codex-teammode:managed:start scope=agent-entry version=0.8.0 -->

## 强制执行要求

### 两种模式共用：Grill-me、等待与记录校验

- 工程方案送审和定稿前必须完成 Grill-me，新增关键取舍须取得用户实际回答，已有决定或明确委托须标明出处。完整规则见 [Grill-me](workflow-kernel/docs/workflow/default-workflow.md#grill-me正式计划交付前的关键取舍澄清)。
- 原生卡片发出后保持当前回合；待回答时必须实际调用可被用户消息唤醒的等待工具，持续 wait 到实际回答或用户明确取消、暂停或改变任务。
- 方案送审前，主 agent / Leader 必须运行 `python3 workflow-kernel/scripts/codex-workflow/check_alignment.py answers --session <本聊天真实日志>`（Team Loop 不带 `--plan`；`--turn-id`、`--answer`、`--explanation` 用法不变）。卡片记录缺项时用 `--explanation` 写明具体原因及决定出处并向用户交代，由 evaluator 先核对解释再审查方案。

### 仅普通工作流：对齐门禁

- Grill-me 第一轮必问这次最怕出什么错，回答写成决策，并至少有一条 AC 专门检查。之后，有歧义的术语由用户按具体场景判定「算 / 不算」，每个术语至少一正一反，写入目标项目的 `docs/architecture/glossary.md`（模板见 `docs-structure-template/docs/architecture/glossary.md`）；再写带出处的决策 D# 和验收条件 AC#。
- 每次机制变更（包括小改动）都写一份带 `json alignment` 块的计划。新计划用 v2，D→AC **每条 AC 一张原生卡，同轮提交**。上段写本条条件、检查方式和测 / 不测 / 样本三行，空行后用具体场景解释原因和影响。推荐项排第一，用户提交后其余按推荐，只处理另选或手写的例外。自动项与人工项逐条留存回答依据。
- 规划送审前：`answers --plan <计划>` 与 `plan --plan <计划>` 均须 ready。
- 实现送审前：`verify --plan <计划>` 须为 `verified`，即每条自动验收检查在基线上按预期表现（change 类失败且输出含声明的特征，preserve 类通过），在当前工作树上通过。
- 规划与实现首审均由两位全新上下文的只读 evaluator 并行执行。主 Agent 先用 `review inventory` 从原件列位置，分别派 `general` 核要求与 `specialist` 逐条件反查前提，收回两份原始 `json review` 后用 `review coverage` 核对覆盖，定向补查遗漏再合并。实施或修复写入前用 `review start` 记录原有改动。已知限制写进对应验收卡，新发现的限制及时说明依据和影响，业务取舍交用户。规划和实现各最多改两轮，仍有问题就停止修改，交用户判断。完整规则见[对齐管线](workflow-kernel/docs/workflow/default-workflow.md#对齐管线仅普通工作流)。
- Codex 普通审查每次新派发都传 `fork_turns="none"` 和角色对应的 `model`，`general` 用 `gpt-6.1-sol`，`specialist` 用 `gpt-6.2-sol`。其他宿主自行选择默认模型。推理强度沿用宿主设置。模型差异只作提示。

## 工作流入口

- 只有用户本轮明确要求改变机制（如代码行为、接口或合同）或规划该变更时，才进入开发工作流。默认按[普通开发工作流](workflow-kernel/docs/workflow/default-workflow.md)执行。
- 在上述范围内，用户本轮以 `@team-loop` 开头或明确要求使用 Team Loop / `teamloop` / 由 Leader 调度多个 subagent 时，改读并按 [Team Loop](workflow-kernel/docs/workflow/team-loop.md) 执行。讨论、引用、安装或修改 Team Loop 规则，以及历史上用过该模式，都不触发。Team Loop 已冻结，未同步 v0.6 对齐门禁，只适用上方共用规则。
- 正常运行、恢复、排障、切换已有配置和产出业务计划或报告沿项目原流程。故障、文件写入和 agent 自拟方案不构成机制变更授权；超出本轮授权的机制改动由用户决定。
- 仅要求核验结果时，只做指定核验。遵守用户和项目对执行权限、职责、review 及 subagent 的明确限制。

## 导航

- 普通开发完整流程、对齐管线、Review Request：[default-workflow.md](workflow-kernel/docs/workflow/default-workflow.md)
- 独立 evaluator 核验规则：[independent-evaluator.md](workflow-kernel/docs/workflow/independent-evaluator.md)
- 对齐校验脚本：`workflow-kernel/scripts/codex-workflow/check_alignment.py`（子命令 `answers` / `plan` / `verify` / `review`）
- 文档维护与计划落点：[docs-maintenance.md](workflow-kernel/docs/workflow/docs-maintenance.md)

## 知识库维护

- 需要项目上下文时，先读 [docs 索引](workflow-kernel/docs/README.md)，再按任务找到专题主文档与事实来源。
- 按[文档维护规则](workflow-kernel/docs/workflow/docs-maintenance.md)在收口时核对本轮实际变化，只更新受影响的主文档；无需更新时说明原因。

<!-- codex-teammode:managed:end -->
