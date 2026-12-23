# 工作台形态与部署边界

Label: wayfinder:grilling  
Type: grilling  
Status: resolved

## Question

用户需要什么形态的界面，运行在哪里，首版服务多少用户？

## Answer

首版是 Windows 单用户本机浏览器工作台。一个 Python 启动入口同时提供 API、静态前端和状态访问，只监听 `127.0.0.1`，自动打开浏览器。首版不做原生桌面安装包、登录、云服务、远程访问或多人协作。

## Comments

- 2026-12-23：用户确认“全部同意”。
