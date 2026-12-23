# 调用方、产品与 MATLAB MCP 的职责

Label: wayfinder:grilling  
Type: grilling  
Status: resolved

## Question

推理、状态、治理和模型执行分别由谁负责，产品是库还是受治理的中介？

## Answer

Codex 等调用方 Agent 拥有意图理解和策略选择权；产品拥有**能力目录**、审批、工作副本、迭代状态、修订、晋级、证据和恢复；MATLAB MCP 拥有 MATLAB/Simulink 的真实执行和语义。调用方调用产品暴露的受治理 MCP 工具，产品在内部调用 MATLAB MCP。

## Comments

- 2026-12-22：用户确认“全部按推荐”。
