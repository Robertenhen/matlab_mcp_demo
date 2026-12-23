# MATLAB MCP 能力契约矩阵

Label: wayfinder:research  
Type: research  
Status: open

## Question

截至调研日，官方本地 MATLAB MCP Server、Simulink Agentic Toolkit 和 Production Server MCP Framework 分别暴露哪些工具、资源和相关契约？对每项能力，一手来源能确认哪些输入、输出、读写性质、文件或会话副作用、长任务、取消、进度、错误、幂等性、发现方式和版本差异？

产物应是一份可随版本比较的**能力目录事实基线**，并明确区分源码或 schema 已确认的事实、仅文档暗示的内容和必须实测的未知项。它要回答：产品能可靠动态发现什么、首条垂直闭环可以依赖哪些稳定操作、哪些高级能力只能作为受控实验开放，以及跨版本兼容判断还需要什么证据。

## Comments

- 2026-12-22：由 Chart the map 创建。解题时必须先读取并遵循 `research` 技能，只使用 MathWorks、MCP 或候选 SDK 的一手资料，不修改主分支业务代码。
