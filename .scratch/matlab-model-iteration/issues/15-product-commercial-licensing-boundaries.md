# 产品商业化与分发许可边界

Label: wayfinder:research  
Type: research  
Status: resolved

## Question

如果围绕官方 MATLAB MCP Server、Simulink Agentic Toolkit、MATLAB Sandbox、Production Server MCP Framework 或 MATLAB Engine 分发自研产品，哪些组件可以随产品分发、打包、修改或托管，哪些必须由客户单独安装并取得 MathWorks 授权？遥测、日志、商标、第三方依赖和多用户部署分别触发什么义务？

产物要形成面向产品、销售和工程的条件清单，明确哪些结论可由许可证原文直接确认、哪些必须法务或 MathWorks 书面确认；它不是法律意见，也不能把“GitHub 可读”当成可再分发许可。

## Comments

- 2026-12-22：由 Chart the map 创建。解题时先读取并遵循 `research` 技能；引用完整许可证、条款和官方发布物，区分代码许可与 MATLAB 产品授权。

## Answer

首版应采用 **BYOL（客户自带已授权 MATLAB 栈）**：客户自行安装并授权 MATLAB、Simulink、工具箱与官方 Agentic Toolkit/MCP Server；产品只分发自己编写的编排、能力目录、审批、修订、证据和恢复层。这是当前证据下最少需要 MathWorks 特批的分发方式，但发布前仍须让法务按具体流程确认。

关键边界：

- 官方本地 MATLAB MCP Server、Installer 和 MATLAB/Simulink Agentic Toolkit 的代码许可虽有再分发/修改文字，但都带 MathWorks field-of-use；README 明确本地 Server 只能配合 MATLAB（Simulink toolkit 还要求 Simulink）且不得多用户共享。付费打包前必须取得书面确认并保留全部声明和第三方许可。
- MPS MCP Framework 是标准 BSD-3，可依条件复用/分发；但运行所需 MATLAB R2025b+、Compiler、Compiler SDK、Production Server 和 Runtime 另行授权，MPS 由 Network License Manager 管理。框架 BSD 不等于服务器或 MATLAB 免费。
- Compiler/Compiler SDK 官方允许把其创建的应用/组件按条款免版税分发并由匹配 Runtime 执行，但仍受 MathWorks Software License Agreement 与 Program Offering Guide 约束；这不允许免费分发 MATLAB 或 MPS 服务器本身。
- MATLAB Sandbox 的许可只覆盖仓库代码，明确排除 MathWorks Programs 与镜像；它需要网络许可证管理器且不得跨多个用户共享。不要默认打包 MATLAB 镜像。
- `matlabengine` 是官方文档指向的包，但其许可证同样带 field-of-use，且用途是调用已授权 MATLAB，不是免费运行时。默认让客户从官方渠道安装。
- MATLAB MCP Server 与 Installer 的遥测默认可能开启，产品必须披露、尊重关闭参数并保持自有上传 opt-in。模型内容、代码、路径和运行结果可能含客户知识产权，默认本地保存。
- MathWorks、MATLAB、Simulink、MPS 等为 MathWorks 商标；兼容性描述、Logo、产品名和“官方/认证”措辞需法务/品牌审查，代码许可不授予背书。
- 分发二进制时需保留实际锁文件和发布版本对应的第三方 notices；官方 Server、Installer、Sandbox 和 MPS Framework 都包含不同形式的第三方许可材料，不能只附顶层 LICENSE。

建议产品路线：单用户首版 BYOL；团队版由客户自持 MPS 或另行取得 MathWorks 对供应商托管/多租户商业模式的书面授权。正式发布前按报告中的十个问题向法务/MathWorks 确认安装包、进程运营者、许可证持有人、收费模式与多用户边界。

完整证据与产品/销售/工程清单：[产品商业化与分发许可边界报告](../../../docs/research/product-commercial-licensing-boundaries.md)。
