# 多入口并发与过期视图

Label: wayfinder:grilling  
Type: grilling  
Status: open  
Blocked by: 12

## Question

界面、Codex 的 MCP Server 和终端审批可能同时使用同一个产品状态目录。界面如何发现基线、修订、证据或操作状态已被另一入口改变？遇到过期页面、正在执行的同一操作、后端不可用或状态目录锁等待时，是自动刷新、禁用动作、排队还是报错？

## Comments

- 2026-12-23：由 Chart the map 创建。等待界面写路径确定后，再统一并发与冲突行为。
