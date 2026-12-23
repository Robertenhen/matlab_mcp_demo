# 产品内嵌 MCP 客户端的组合可行性

Label: wayfinder:research  
Type: research  
Status: resolved

## Question

让产品一方面向 Codex 暴露受治理的 MCP Server，另一方面作为 MCP Client 调用 MATLAB MCP Server，在协议和运行时上是否可行？需要支持哪些传输、协议修订、生命周期、能力协商、资源订阅、进度、取消、长任务、错误和审批语义？Codex 对由产品代理的工具调用、资源、提示和人工确认有什么一手文档约束？

产物要给出可行的组合拓扑、协议兼容矩阵、必须由产品自己承担的语义，以及不能用当前协议保证的部分，为是否坚持“产品作为中介”的决策提供证据。

## Comments

- 2026-12-22：由 Chart the map 创建。解题时先读取并遵循 `research` 技能；以 MCP 官方规范和 OpenAI Codex 官方文档为主。

## Answer

组合在协议上可行，建议保留**产品同时为受治理 MCP Server 和 MATLAB MCP Client**的拓扑：

1. Codex 通过 stdio 启动本地产品；产品内部为 MATLAB 官方本地 Server 建立独立 stdio MCP Client。两条连接各有自己的握手/逐请求元数据、能力与凭据，不能当作一个会话或转发令牌。
2. 2026-07-28 已采用无状态、逐请求版本/能力与 `server/discover`，同时存在 `initialize` 世代。产品必须按跳记录协议 era/version，并对 modern、legacy、dual-era 做兼容矩阵；MATLAB 端点实际支持项待“MATLAB MCP 能力契约矩阵”核实。
3. Codex 公开承诺 stdio、Streamable HTTP、工具、instructions、认证与审批配置；当前源码还实现了 Resources、Elicitation 和可选 Tasks。公开文档未完整承诺 Resources/Prompts/Tasks 的跨版本稳定性，因此关键路径使用稳定产品 Tools、强 schema 和产品持久 Operation ID，不依赖 Prompt、Resource subscription 或 Tasks。
4. Codex 的 `auto/prompt/writes/approve` 是客户端策略，annotations 在未受信 Server 场景必须视为不可信。产品必须独立强制审批与副作用分类；Codex 审批只能作为第二层，Elicitation 不可用时要有产品自身的待审批与恢复路径。
5. MCP progress 可选、cancel 协作、工具调用不具事务/exactly-once。产品拥有 Operation 状态机、重试/恢复、并发、证据绑定与部分副作用判定；取消请求不等于 MATLAB 已停止或草稿已回滚。
6. Resources 用于只读上下文，Prompts/Sampling/Roots 不进入关键路径。MATLAB 原始工具先进入内部能力目录，Codex 只见稳定产品语义和受控高级调用。

完整证据、兼容矩阵、Codex 公开文档与源码的差异及产品责任见 [product-mcp-composition.md](../../../docs/research/product-mcp-composition.md)。研究分支：`research/mcp-composition`。
