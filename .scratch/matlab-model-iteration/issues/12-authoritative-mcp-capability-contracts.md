# MATLAB MCP 能力契约矩阵

Label: wayfinder:research  
Type: research  
Status: resolved

## Question

截至调研日，官方本地 MATLAB MCP Server、Simulink Agentic Toolkit 和 Production Server MCP Framework 分别暴露哪些工具、资源和相关契约？对每项能力，一手来源能确认哪些输入、输出、读写性质、文件或会话副作用、长任务、取消、进度、错误、幂等性、发现方式和版本差异？

产物应是一份可随版本比较的**能力目录事实基线**，并明确区分源码或 schema 已确认的事实、仅文档暗示的内容和必须实测的未知项。它要回答：产品能可靠动态发现什么、首条垂直闭环可以依赖哪些稳定操作、哪些高级能力只能作为受控实验开放，以及跨版本兼容判断还需要什么证据。

## Comments

- 2026-12-22：由 Chart the map 创建。解题时必须先读取并遵循 `research` 技能，只使用 MathWorks、MCP 或候选 SDK 的一手资料，不修改主分支业务代码。

## Answer

决策所需的能力目录事实已形成，完整矩阵、逐工具契约、源码证据、版本差异和待实测项见[《MATLAB MCP 能力契约矩阵》](../../../docs/research/mcp-capability-contract-matrix.md)。

- 本地官方 `v0.17.0` 默认暴露 5 个核心工具和 2 个静态 Resource；接入 Simulink Agentic Toolkit `2026.12.c` 后增加 9 个模型工具，共 14 个工具。Skills 不属于 MCP Tools/Resources，不会由协议列出。
- Simulink 工具可覆盖结构/算法读取、参数查询与解析、内存内编辑、诊断、结构检查、已保存文件扫描和测试；没有独立的保存、仿真、比较、晋级或回滚工具。`model_edit` 可能部分成功，`model_test` 会自动创建工件，不能把 annotations 当安全或重试保证。
- Production Server `v1.7.1` 是另一种契约：构建时固定工具、Resources 和可选 MCP App，为开发者选定的 MATLAB 函数生成 input/output schema 与 structuredContent；它不提供通用 eval。它支持 `2025-06-18` 与 `2026-07-28`，不发送服务端通知，不因 cancelled 通知停止执行，也不会由官方调用器重放可能已执行的 `tools/call`。
- 动态发现只能可靠给出协议表面。产品必须保存 Server/extension/schema 指纹，把原始能力与独立版本的 `CapabilityProfile` 分开；未知工具不得自动获得写权限。首版可优先归一化环境、模型读取、参数查询、编辑、检查、诊断和扫描；保存、仿真、差异、晋级、回滚与稳定证据需要自建 MATLAB wrapper 或受控代码执行。
- 任务仍需在目标 MATLAB/Codex 环境执行以下金样测试：真实协议协商、四组 `tools/list`、`model_edit` 部分成功、保存/重开、测试结果语义、取消是否真正中断、并发顺序、输出稳定性、工具箱依赖及进度/通知行为。
