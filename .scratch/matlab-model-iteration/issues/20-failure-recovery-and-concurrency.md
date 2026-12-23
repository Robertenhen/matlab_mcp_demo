# 失败恢复、幂等与并发

Label: wayfinder:grilling  
Type: grilling  
Status: open  
Blocked by: 17, 18

## Question

MCP 调用超时、进程崩溃、MATLAB 许可证中断、取消不生效、保存时断电或部分工具写入后，草稿、迭代和修订应处于什么状态？哪些操作可以安全重试，如何用幂等键或前后事实验证避免重复修改？多个 Agent 或工程师同时迭代同一模型时是排队、分支还是直接拒绝？

## Comments

- 2026-12-22：由 Chart the map 创建。等待修订事务和验收语义确定后，再设计可恢复状态机。
