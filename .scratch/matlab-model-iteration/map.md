# MATLAB 模型迭代产品地图

Label: wayfinder:map
Status: open

## Destination

形成一份决策完整、可直接交给实现团队的产品与架构规格：让使用 Codex 等 MCP 客户端的工程师，通过一个受治理的**模型迭代**引擎，完成 Simulink 模型的创建、解析、改参、运行、验证、比较、晋级和回滚闭环。

地图完成的标志是：首条垂直闭环所需的产品边界、领域模型、协议边界、安全策略、执行与恢复规则、存储策略、首版范围和验收方式都已决定，实施团队无需再替产品做关键取舍。

## Notes

- 这是规划地图，不是实施待办。每张票据解决一个决策；回答写入该票据，地图只保留摘要和链接。
- 领域词汇见 [GLOSSARY.md](../../GLOSSARY.md)。每张 `grilling` 票据同时参考 `domain-modeling`；外部事实只由 `research` 票据或一手资料回答。
- 一手证据基线是 [MATLAB MCP 调研报告](../../docs/research/matlab-mcp-research.md)。截至调研日，官方本地 MATLAB MCP Server 是 `v0.17.0`；MPS MCP Framework 是 `v1.7.1`；Simulink Agentic Toolkit 提供模型读、写、查参、检查、诊断和测试等工具。
- 已确认的产品基调：Simulink 优先；Codex 工程师优先；模型迭代闭环优先；本地官方 MCP 单用户优先但后端可替换；动态能力发现与受策略约束的高级调用并存。
- 产品不拥有模型语义；MATLAB/Simulink 通过 MCP 返回和保存的结果才是权威事实。直接解析 `.slx` 只能用于非权威的索引或快速预览。
- 产品位于调用方 Agent 与 MATLAB MCP 之间：Agent 拥有推理权，产品拥有迭代状态与治理权，MATLAB MCP 拥有执行权。

## Decisions so far

- [首版模型领域](../../.scratch/matlab-model-iteration/issues/01-first-model-domain.md)：首版以 Simulink 模型为核心，MATLAB 脚本、工作区变量和测试为辅助工件。
- [首批用户与产品形态](../../.scratch/matlab-model-iteration/issues/02-first-users-and-form.md)：面向使用 Codex 的工程师，先交付模型迭代引擎、SDK/CLI 与 MCP 工具层，不自建聊天客户端。
- [核心产品价值](../../.scratch/matlab-model-iteration/issues/03-core-product-value.md)：交付有证据、可比较、可回滚的模型迭代闭环，而不是 MCP 转发面板。
- [首版部署与许可路线](../../.scratch/matlab-model-iteration/issues/04-deployment-and-licensing.md)：本地官方 MCP 单用户 PoC 先行，通过可替换后端保留 Production Server 路径。
- [全部 MCP 功能的开放方式](../../.scratch/matlab-model-iteration/issues/05-capability-exposure.md)：动态发现并归一化能力，常用操作结构化，其余能力经受控高级调用开放。
- [模型修订的边界](../../.scratch/matlab-model-iteration/issues/06-model-revision-boundary.md)：修订是自包含模型工件集合和可复现环境清单，`.slx` 只是其中之一。
- [迭代与修订的领域关系](../../.scratch/matlab-model-iteration/issues/07-iteration-and-revision-lifecycle.md)：区分意图、变更计划、迭代、草稿、修订、晋级和基线；失败修订保留但不能晋级。
- [交互运行与验证运行](../../.scratch/matlab-model-iteration/issues/08-run-modes.md)：交互运行服务草稿探索；验证运行从封闭修订和干净会话产生证据。
- [调用方、产品与 MATLAB MCP 的职责](../../.scratch/matlab-model-iteration/issues/09-responsibility-boundary.md)：Agent 推理，产品治理状态，MATLAB MCP 执行。
- [模型语义的权威来源](../../.scratch/matlab-model-iteration/issues/10-semantic-authority.md)：MATLAB/Simulink 是语义权威，静态解析只做加速。
- [首个垂直闭环的完成标准](../../.scratch/matlab-model-iteration/issues/11-first-vertical-slice.md)：以一个最小 Simulink 模型贯通导入、解析、修改、验证、运行、比较和回滚。

## Not yet specified

- 多模型项目和跨模型依赖如何组成一个可迭代整体；当前领域只明确了单个模型修订。
- Stateflow、Simscape、数据字典、模型引用和工具箱专属规则需要哪些专门策略；要等通用修订与能力模型确定后再拆。
- 团队协作、远程执行、Production Server 具体适配和集中策略分发；要等单用户状态机与存储决定后再拆。
- 自有图形界面、IDE 集成、托管服务和插件生态；不在首版形态内，但未来是否需要以及何时进入尚不清晰。
- 分布式任务队列、超长仿真、跨机器调度和成本配额；要等运行证据与失败恢复模型确定后再拆。
- 跨 MATLAB 版本迁移和模型升级策略；要等首版版本兼容边界确定后再拆。

## Out of scope

- 在本轮地图中编写产品业务代码、搭建基础设施或实施首版；本轮只把实施前决策走清。
- 自建通用聊天客户端；调用方 Agent 使用 Codex 等既有 MCP 客户端。
- 让多个用户共享单个官方本地 MATLAB MCP Server；该模式既不符合官方使用边界，也需要不同的治理架构。
- 自行解释 Simulink 文件格式并替代 MATLAB/Simulink 语义；静态解析只允许非权威加速。
- 解决 MATLAB、工具箱、Compiler SDK 或 Production Server 的商业授权采购本身；产品只明确依赖和合规边界。
