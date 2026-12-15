# v0.7.1

Codex 普通工作流按审查职责分配模型。核对需求的 `general` 使用 `gpt-6.1-sol`，反查隐含前提的 `specialist` 使用 `gpt-6.2-sol`。规划、实现与定向复审沿用这组分工。其他宿主采用各自的默认模型，推理强度沿用宿主设置。

`review coverage` 为每个 Codex 子线程分别列出角色约定、调用实参和启动型号。差异或记录缺项只提示，原有审查覆盖与退出码规则保持原样。Team Loop 沿用原有模型策略。

[派发和回执说明](./workflow-kernel/docs/workflow/default-workflow.md#并行派发和核对) · [本地升级](./UPDATE_PROMPT.md)
