# 本地 API 与后台任务传输事实

Label: wayfinder:research  
Type: research  
Status: resolved

## Question

使用 FastAPI 与 React 时，哪种一手文档支持的方式适合本地长任务状态、刷新恢复和只读数据刷新？比较普通轮询、Server-Sent Events 和 WebSocket 在连接恢复、代理复杂度、浏览器支持、服务重启和测试方面的约束。FastAPI 的后台任务在请求结束后如何运行，哪些任务结果仍必须由产品持久状态保存？

产物要给出基于官方文档的推荐传输方式、失败与重连语义，以及 UI 不能从连接状态推断的业务事实。

## Comments

- 2026-12-23：由 Chart the map 创建。解题时遵循 `research` 技能，只引用 FastAPI、React 或相关项目官方文档。

## Answer

首版采用**持久任务记录加 HTTP 轮询**。完整证据、对比和验收清单见[《本地模型工作台的 API 与后台任务传输》](../../../docs/research/ui-job-transport.md)。

- FastAPI `BackgroundTasks` 在响应发送后、当前应用进程内运行，不是持久任务系统。进程崩溃或重启后，文档不承诺任务继续或恢复。
- 当前 `ProductService.verify` 只在完成后保存验证证据，运行中没有持久任务记录。UI 在调用后台函数前需要保存 `queued`、`running`、`succeeded`、`failed` 或 `interrupted` 状态，启动时核对遗留的运行中记录。
- 轮询直接读取产品持久状态，刷新、断线重连和服务重启后最可靠，也最容易通过普通 HTTP 测试。
- SSE 是适合单向状态提示的后续优化。`EventSource` 默认自动重连，但连接恢复不等于旧进程仍在运行，事件遗漏仍需服务端续传。每次重连后先 GET 完整任务快照。
- WebSocket 提供双向长连接，当前写入由普通 HTTP 命令完成，状态只需单向读取。它需要应用自行处理断线重连、连接状态和内存广播，首版没有采用理由。
- UI 不得由连接状态推断任务失败、取消或完成。GET 超时、SSE 无事件、WebSocket 关闭只说明连接观察失败；业务结论只来自持久任务与修订记录。
