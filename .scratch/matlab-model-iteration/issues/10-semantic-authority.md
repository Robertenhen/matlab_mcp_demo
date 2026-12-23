# 模型语义的权威来源

Label: wayfinder:grilling  
Type: grilling  
Status: resolved

## Question

产品是否应自行解析 `.slx` 内部结构，还是以 MATLAB/Simulink 返回的模型事实为准？

## Answer

MATLAB/Simulink 通过 MCP 读取、检查和保存后的结果是模型语义的权威来源。直接静态解析 `.slx` 只可用于快速索引、搜索或非权威差异预览，不能决定模型行为、有效性或修改成功与否。

## Comments

- 2026-12-22：用户确认“全部按推荐”。
