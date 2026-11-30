# v0.6.0

本次把普通开发里「构想 → 计划 → 实现」的对齐，从依赖 prompt 自觉改为由脚本校验。

- **概念澄清**：Grill-me 之后，有歧义的术语由用户按具体场景判定「算 / 不算」，每个术语至少一正一反，写入 `docs/architecture/glossary.md`。
- **决策与验收条件**：每条决策附用户原话、卡片回答、合同或委托出处；验收条件分 `change`（基线上失败且失败内容是预期的分歧，新代码上通过）和 `preserve`（两边都通过）。写不成命令的标 `manual`，须用户确认。送审前必经一轮卡片，确认决策到验收条件的清单。
- **对齐脚本 `check_alignment.py`**：取代 `check_grillme.py`。
  - `answers --plan`：每条出处必须是原话、卡片回答、合同或委托之一，引用须逐字出自用户本人发的消息或在卡片上选定、填写的回答；卡片问题、agent 文字、工具输出、子 agent 记录、压缩摘要都不算。同时支持 Codex 和 Claude Code 日志；Codex 注入消息的排除前缀尚未用真实 Codex 日志核实。
  - `plan`：核对决策覆盖、术语场景、清单确认。
  - `verify`：在基线 worktree 和当前工作树上实际运行每条检查，并报告检查是否改动了工作树（含已修改文件和未跟踪文件内容）。
- **精简入口**：`AGENTS.md` / `CLAUDE.md` 从 223 行减到 40 行，只保留硬规则、脚本门禁、触发条件和导航；完整流程只在 `docs/workflow/default-workflow.md`。
- **Team Loop 冻结**：专属文件不变，沿用共用的 Grill-me、等待和记录校验规则（`answers` 不带 `--plan`，语义与原脚本相同），未接入对齐门禁。

验证：
- 新脚本 38 项测试和原有安装测试 1 项通过，docs-review 133 项测试不受影响。
- 在本次开发的真实 Claude Code 会话日志上：`answers --plan`、`plan`、`verify` 均通过。5 条 change 类验收在基线 v0.5.1 上按预期失败、在新代码上通过（其中 AC1 在基线上的失败只是脚本尚不存在，不代表逐条决策的行为分歧）；2 条 preserve 类两边都通过。编造的引用、取自卡片问题文本的引用和空出处，都无法通过 `answers --plan`。
- 未覆盖：真实 Codex 日志（本机无样本）；在真实目标项目里实际跑 bootstrap / update。

已安装项目可按 [UPDATE_PROMPT.md](./UPDATE_PROMPT.md) 升级：入口 managed block 换成精简版，旧 `check_grillme.py` 被移除，`docs/architecture/glossary.md` 仅在缺失时创建。

**完整变更**：[v0.5.1...v0.6.0](https://github.com/gdl1605/codex-teammode-workflow/compare/v0.5.1...v0.6.0)
