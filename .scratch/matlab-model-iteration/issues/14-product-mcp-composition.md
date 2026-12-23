# 产品内嵌 MCP 客户端的组合可行性

Label: wayfinder:research  
Type: research  
Status: open

## Question

让产品一方面向 Codex 暴露受治理的 MCP Server，另一方面作为 MCP Client 调用 MATLAB MCP Server，在协议和运行时上是否可行？需要支持哪些传输、协议修订、生命周期、能力协商、资源订阅、进度、取消、长任务、错误和审批语义？Codex 对由产品代理的工具调用、资源、提示和人工确认有什么一手文档约束？

产物要给出可行的组合拓扑、协议兼容矩阵、必须由产品自己承担的语义，以及不能用当前协议保证的部分，为是否坚持“产品作为中介”的决策提供证据。

## Comments

- 2026-12-22：由 Chart the map 创建。解题时先读取并遵循 `research` 技能；以 MCP 官方规范和 OpenAI Codex 官方文档为主。
