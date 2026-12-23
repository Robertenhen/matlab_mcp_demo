# 首版部署与许可路线

Label: wayfinder:grilling  
Type: grilling  
Status: resolved

## Question

首版使用哪种 MATLAB MCP 后端，如何避免把产品锁死在单用户本地实现上？

## Answer

首版在单个工程师的可信工作区使用官方本地 MATLAB MCP Server 做 PoC。产品定义与 MATLAB 后端解耦，后续可切换官方 Production Server MCP Framework 或自研适配器；任何团队共享方案必须重新满足对应许可、认证和治理要求。

## Comments

- 2026-12-22：用户确认“全部按推荐”。
