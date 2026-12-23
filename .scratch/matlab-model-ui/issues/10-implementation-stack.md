# 实现栈

Label: wayfinder:grilling  
Type: grilling  
Status: resolved

## Question

使用哪套前后端技术实现本地工作台，才能复用现有异步领域服务并支撑动态交互？

## Answer

使用 FastAPI、React、TypeScript 和 Vite。FastAPI 直接复用异步 `ProductService` 和 Pydantic 模型。React 支撑修订时间线、后台任务和交互操作。开发时使用 Vite，交付时由一个 Python 命令同时提供静态前端和 API。

## Comments

- 2026-12-23：用户确认“全部同意”。
