# 本地启动与静态前端交付

Label: wayfinder:research  
Type: research  
Status: open

## Question

一个 Python 命令如何在 Windows 上可靠启动 FastAPI、提供 Vite 构建后的 React 静态资源、打开浏览器，并让用户知道服务已就绪？FastAPI 的静态文件与 SPA 回退有哪些官方支持事实，uv 项目脚本怎样传递产品状态目录和后端参数？端口占用、只监听回环地址和服务退出应采用什么可验证行为？

产物要给出首版推荐的开发与交付启动命令、构建产物布局、就绪与失败语义，以及无需引入 Electron 或 Tauri 的理由。

## Comments

- 2026-12-23：由 Chart the map 创建。解题时遵循 `research` 技能，以 FastAPI、Vite、uv 和浏览器官方资料为准。
