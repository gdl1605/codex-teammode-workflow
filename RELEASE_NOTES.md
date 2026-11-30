# v0.6.1

修复真实 Codex 日志中 `answers --plan` 的两处出处误识别。

- **提取实际回答**：从原生卡片的 `<send_user_message_question_reply>` 回传中提取每项 `answer`，通过 `questionItemId` 关联原提问调用，区分题目文字和用户回答。
- **识别 AGENTS 注入**：将真实日志中的 `# AGENTS.md instructions for ` 归为环境上下文，计划引用该内容时返回 `quote_not_found`。
- **沿用既有行为**：普通 `answers` 的回合校验及 Claude Code 解析保持原有行为。

本机验证：43 项相关测试通过；两项修复在 v0.6.0 基线复现、在当前代码通过，20 项既有回答测试双绿。6 组真实 Codex 日志全部符合预期，两个临时项目副本中的已安装脚本各通过 6 组检查，独立实现核验通过。

已安装项目可按 [UPDATE_PROMPT.md](https://github.com/gdl1605/codex-teammode-workflow/blob/v0.6.1/UPDATE_PROMPT.md) 升级。

**完整变更**：[v0.6.0...v0.6.1](https://github.com/gdl1605/codex-teammode-workflow/compare/v0.6.0...v0.6.1)
