# MATLAB 模型迭代 UI 地图

Label: wayfinder:map
Status: open

## Destination

形成一份决策完整、可直接实现的本地**模型工作台**规格：单个 Windows 工程师通过浏览器完成项目创建、模型查看、直接改参、后台验证、证据阅读、晋级和回滚，不经过审批页面。

地图完成的标志是：首版的信息结构、交互行为、写路径、后台任务反馈、异常恢复、视觉方向、启动方式和验收方式都已决定，实施团队无需再替产品做关键取舍。

## Notes

- 这是独立的 UI 规划地图，不修改 [模型迭代产品地图](../matlab-model-iteration/map.md)。原产品核心是 Agent 与治理，本地图新增人的操作界面。
- 领域词汇见 [GLOSSARY.md](../../GLOSSARY.md)。`grilling` 票据同时使用 `domain-modeling`；外部事实只由 `research` 票据回答。
- 现有产品已经提供本地 `ProductService`、SQLite 持久状态、内容寻址修订、后台可等待的验证方法、假后端和官方 MATLAB MCP 适配器。UI 直接复用这些能力，不绕道调用自己的 MCP Server。
- 首版不展示或实现审批流。用户在本地工作台填写参数并提交，是该界面中的明确人工动作，界面直接完成修改。Codex 经 MCP 发起的修改仍保留现有防自批边界，不能用 UI 简化来取消 Agent 治理。
- 首版仅显示后端实际提供的模型事实。真实 MATLAB 适配器当前返回概览文本，演示后端返回合成参数，两者都不能被包装成真实 Simulink 拓扑图。
- 当前开发机没有完整 MATLAB/Simulink，所以视觉和行为可以先由演示后端完整运行，但真实模型验收必须在授权主机完成。

## Decisions so far

- [工作台形态与部署边界](../matlab-model-ui/issues/01-workbench-form-and-deployment.md)：Windows 单用户本机浏览器工作台，只监听回环地址，无登录和云服务。
- [首批用户与日常工作](../matlab-model-ui/issues/02-first-user-and-job.md)：服务做日常模型迭代的工程师，不服务演示大屏。
- [界面与 Agent 的关系](../matlab-model-ui/issues/03-human-control-plane.md)：界面是人的控制台，首版不内置聊天或替代 Codex。
- [首版操作范围](../matlab-model-ui/issues/04-first-operation-scope.md)：覆盖现有产品纵切面，不增加后端尚未支持的新模型编辑能力。
- [首屏信息结构](../matlab-model-ui/issues/05-information-architecture.md)：项目修订历史、当前内容、证据与动作形成三栏工作区。
- [模型事实的显示方式](../matlab-model-ui/issues/06-model-fact-display.md)：显示可用结构、参数、检查和可展开原文，不伪造拓扑图。
- [不做审批流](../matlab-model-ui/issues/07-no-approval-ui.md)：不出现提议、待审批或批准页面，界面的人工提交直接进入受约束写路径。
- [长任务反馈](../matlab-model-ui/issues/08-background-job-feedback.md)：验证在后台运行，状态可恢复，证据在完成后可查看。
- [后端模式可见性](../matlab-model-ui/issues/09-backend-mode-visibility.md)：后端由启动参数固定，界面持续显示演示或真实模式。
- [实现栈](../matlab-model-ui/issues/10-implementation-stack.md)：FastAPI、React、TypeScript 和 Vite，由单一 Python 启动入口交付。

## Not yet specified

- 桌面安装包、自动更新、系统托盘和离线分发；要等浏览器工作台稳定后再决定是否需要 Tauri。
- 后续若重新引入 UI 审批，采用本机身份、远程身份还是操作系统凭据；当前明确不做。
- 多项目总览、批量验证、团队协作、远程访问和云端部署；首版边界固定后再评估。
- 可交互 Simulink 拓扑画布；要等 MATLAB 能力层提供稳定模型结构后再决定。
- 国际化、主题商店和插件界面；要等首版视觉语言与可访问性标准固定后再拆。

## Out of scope

- 首版内嵌 AI 聊天、Prompt 面板或再次实现一个 Agent 客户端；Codex 已承担推理。
- 提议、待审批、批准页面或审批工作流；用户已明确首版不做。
- 登录、账户、角色、多人协作、公网监听或云数据库；首版是单用户本机工具。
- 可视化创建 Simulink 连线与模块画布；当前后端没有对应的稳定 MCP 能力。
- 在本规划地图中写前端代码或部署产品；本轮先走清实现前决策。
