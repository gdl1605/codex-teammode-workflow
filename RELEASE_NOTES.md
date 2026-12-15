# v0.7.0

普通开发的规划与实现首审均由两位独立审查员并行完成。一位对照原要求检查交付，另一位从结果倒查哪些条件会让任务跳过、等待或提前结束。

例如用户确认按任务标识去重，程序却额外要求日期相同。专项审查员需要交代日期限制的依据，说明同一任务只改变日期会发生什么。已知限制随验收卡说明，新发现的限制在审查时向用户报告。

`review start` 留存起始改动，`review inventory` 从方案和实际变更列位置，`review coverage` 核对两份原始回报与遗漏。复审聚焦修复及直接影响。主 Agent 负责判断证据能否支撑业务结论。Team Loop 保留原流程。

[普通审查流程](./workflow-kernel/docs/workflow/default-workflow.md#双人独立审查与补查仅普通工作流) · [回报格式](./workflow-kernel/docs/workflow/independent-evaluator.md#普通工作流的逐项回报) · [本地升级](./UPDATE_PROMPT.md)
