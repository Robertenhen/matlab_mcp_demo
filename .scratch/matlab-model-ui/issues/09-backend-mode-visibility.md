# 后端模式可见性

Label: wayfinder:grilling  
Type: grilling  
Status: resolved

## Question

开发机只有演示后端时，界面如何避免把合成结果伪装成真实 Simulink 运行？

## Answer

后端模式由启动参数固定，界面顶部持续显示“演示后端”或“真实 MATLAB 后端”。用户不能在操作中途切换模式。演示数据必须清楚标记，真实模式显示 MATLAB 会话与工具箱信息。

## Comments

- 2026-12-23：用户确认“全部同意”。
