# 本地 API 与后台任务传输事实

Label: wayfinder:research  
Type: research  
Status: open

## Question

使用 FastAPI 与 React 时，哪种一手文档支持的方式适合本地长任务状态、刷新恢复和只读数据刷新？比较普通轮询、Server-Sent Events 和 WebSocket 在连接恢复、代理复杂度、浏览器支持、服务重启和测试方面的约束。FastAPI 的后台任务在请求结束后如何运行，哪些任务结果仍必须由产品持久状态保存？

产物要给出基于官方文档的推荐传输方式、失败与重连语义，以及 UI 不能从连接状态推断的业务事实。

## Comments

- 2026-12-23：由 Chart the map 创建。解题时遵循 `research` 技能，只引用 FastAPI、React 或相关项目官方文档。
