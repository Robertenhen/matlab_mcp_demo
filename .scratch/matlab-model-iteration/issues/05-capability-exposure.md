# 全部 MCP 功能的开放方式

Label: wayfinder:grilling  
Type: grilling  
Status: resolved

## Question

MCP 工具会随 MATLAB 和 Agentic Toolkit 演进而变化，产品如何既跟进“所有已暴露能力”，又不把任意工具无约束交给模型？

## Answer

启动时动态发现工具、schema 和服务器信息，并归一化为**能力目录**。首版只为高频闭环能力提供稳定、结构化的产品操作；其他已发现工具通过**受控高级调用**开放，并始终经过策略、审批、审计和兼容性检查，不把工具名或协议版本硬编码为唯一事实。

## Comments

- 2026-12-22：用户确认“全部按推荐”。
