# 界面直接修改的写路径边界

Label: wayfinder:grilling  
Type: grilling  
Status: open

## Question

界面不做审批展示时，“用户提交即修改”如何映射到现有领域服务？UI 专属方法是否在一个受控操作中依次建立变更、记录本地人工动作并应用，还是引入不复用现有 `ParameterChange` 的新命令？怎样保证界面写路径不能绕过参数、路径和一次性副本约束，同时不削弱 Codex 经 MCP 修改时的防自批规则？

## Comments

- 2026-12-23：由 Chart the map 创建。答题时同时遵循 `grilling` 与 `domain-modeling`。该票据只决定直接修改的领域边界，不重新引入 UI 审批流。
