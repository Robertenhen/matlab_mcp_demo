# 产品内嵌 MCP 客户端：协议与运行时组合可行性

> 调研日期：2026-12-22（Asia/Shanghai）  
> 对应票据：[产品内嵌 MCP 客户端的组合可行性](../../.scratch/matlab-model-iteration/issues/14-product-mcp-composition.md)  
> 范围：产品同时作为 MCP Server 面对 Codex、作为 MCP Client 调用 MATLAB MCP Server 的协议可行性、生命周期、能力支持、人工确认和产品责任。  
> 方法：只使用 MCP 规范、OpenAI Codex 官方文档与 OpenAI Codex 当前官方源码。源码引用固定在提交 `2f7707bbd42d675d33eca96ad376ad285a04674e`。本文没有运行 Codex 与 MATLAB 的端到端实验，因此“源码可见”不等于“公开稳定承诺”或“已完成互操作验证”。

## 1. 结论

**结论：产品同时做 MCP Server 与 MCP Client 在协议上可行，产品位于 Codex 和 MATLAB MCP 之间不会遇到角色模型上的根本障碍。**

MCP 将角色拆成 Host、Client 和 Server：Host 管理多个 Client、权限、同意与生命周期；每个 Client 只连接一个 Server；Server 提供工具、资源和提示词。[S1] 同一个产品进程可以：

1. 对 Codex 扮演受治理的 MCP Server；
2. 在内部为每个 MATLAB 后端创建独立的 MCP Client；
3. 把调用方的**意图**转换为一组明确、可审计的 MATLAB MCP 请求，再把执行事实返回给调用方。

这个组合应保持为**有状态的受治理中介**。产品不能只是透明转发 `tools/list` 和 `tools/call`：

- 2026-07-28 核心协议已经无状态，连接或进程身份不是对话、**迭代**或事务身份；
- MATLAB 工具调用可能长时运行、协作取消、产生巨大输出或具有不可逆副作用；
- Codex 的审批只是客户端的一层控制，不能替代产品对**草稿**、**模型修订**、**验证运行**和**晋级**的强制约束；
- Codex 对工具、资源、提示词、elicitation、进度和 Tasks 的公开承诺与源码支持并不完全一致，关键路径必须采用可降级的产品协议。

## 2. 可行的组合拓扑

```text
Codex Host
  └─ MCP Client A ──stdio（首版建议）──> 产品
                                         ├─ 调用方协议层：稳定产品工具、instructions、可选资源
                                         ├─ 能力目录：内部发现 MATLAB MCP 工具并归一化
                                         ├─ 迭代/修订/证据/审批/任务状态：持久化于产品
                                         ├─ 策略与审批：产品强制执行，不信任模型自述
                                         └─ MATLAB Backend Adapter
                                              ├─ MCP Client B ──stdio──> 官方本地 MATLAB MCP Server
                                              ├─ MCP Client C ──HTTP───> MPS MCP Framework（后续）
                                              └─ 其他适配器（后续）
```

这里的 A、B 是两个独立 MCP Client 实例，分别面向不同 Server，不是把一个 MCP 连接“转接”给另一个。MCP 不允许一个 Client 同时连接多个 Server，但允许 Host 管理多个 Client；因此产品需要自己承担多后端路由和隔离。[S1]

架构上的关键推论：

- **上游未知原则仍然成立。** MATLAB MCP Server 只能看到产品发给它的参数与上下文，不应看到 Codex 的完整对话或其他后端内容。[S1]
- **产品拥有显式状态。** 当前 2026-07-28 协议要求每个请求自带版本、能力和必要句柄；跨请求状态必须由显式标识关联，不能依赖同一个 stdio 进程或 HTTP 连接。[S2][S3]
- **稳定的调用方契约属于产品。** Codex 应看到 `inspect_model`、`create_revision`、`start_verification_run` 等语义稳定的产品工具；MATLAB 工具名、schema 和协议修订由产品内部适配。
- **高级调用仍经产品。** **受控高级调用**可以由一个通用产品工具承载，由产品校验目标后端、工具、参数策略和审计，而不是把任意 MATLAB 工具直接注册给 Codex。

## 3. 协议时代与兼容矩阵

### 3.1 当前核心协议

截至调研日，官方路线图规范修订是 `2026-07-28`。[S2][S4]

- 协议被称为 **Modern**：无状态，每个请求在 `_meta` 中携带协议版本、Client 信息和 Client 能力。[S2][S5]
- Server 必须实现 `server/discover`，返回支持的版本、能力、工具/资源/提示词能力及扩展；Client 可以先发现，也可以直接请求并根据 `UnsupportedProtocolVersionError.data.supported` 重试。[S4][S5]
- 没有初始化握手来建立“会话默认值”。`2025-11-25` 及更早的 `initialize` 模式被称为 **Legacy**。[S5]
- 同时支持两代的 Server/Client 称为 **Dual-era**；Server 根据 Client 的打开方式分别提供 modern 无状态语义或 legacy 会话语义。[S5]
- 2026-07-28 中 Sampling 和 Roots 已弃用，不应成为新产品的关键能力。[S1][S26]

### 3.2 组合兼容策略

| 调用方 Codex 所在协议时代 | 产品提供方 | 产品调用 MATLAB 的协议时代 | 组合结论 |
|---|---|---|---|
| Modern | Modern 或 Dual-era | Modern 或 Dual-era | 协议上可行；产品逐跳发现、声明能力并处理无状态句柄 |
| Legacy 或 Dual-era（按 legacy 连接） | Dual-era（提供 legacy 行为） | 任一 MATLAB 后端 | 可行但产品需维护两套生命周期与测试路径 |
| Legacy-only | Modern-only | 任意 | 不可工作；Legacy Client 没有向 modern Server 降级的能力 |
| 任意 | 任意 | Legacy-only，而产品上游 Client 是 Modern-only | 不可工作；现代 Client面对 legacy Server 会确定性失败，Dual-era Client 才能回退 |

因此产品若宣称支持某个 Codex 版本或 MATLAB Server 版本，必须记录并测试**每一跳**的协议修订，而不是只写一个笼统的“支持 MCP”。具体官方 MATLAB 本地 Server、Simulink Toolkit 与 MPS 端点实际声明哪些修订，应由[“MATLAB MCP 能力契约矩阵”](../../.scratch/matlab-model-iteration/issues/12-authoritative-mcp-capability-contracts.md)从版本和实测中补齐；本报告不把 SDK 依赖版本当成线上协议版本。

## 4. 传输、进程与生命周期

| 维度 | stdio | Streamable HTTP |
|---|---|---|
| MCP 规范 | Client 启动本地 Server；消息按换行分隔，stdout 只能写合法 MCP 消息，日志走 stderr。[S6] | 单一端点；Client 以 HTTP POST 发 JSON-RPC，Server 返回 JSON 或 SSE 流；现代请求同时携带头与 `_meta` 版本且必须一致。[S7] |
| Codex 公开支持 | 支持本地命令、环境变量、工作目录与可选懒启动。[S8][S9] | 支持 URL、Bearer token、OAuth/CIMD/DCR、静态或环境头，以及 ChatGPT 会话认证（受信一方 Server）。[S8] |
| 连接与状态 | 管道断开可表示进程消失或请求取消；但 2026-07-28 明确规定进程不是对话或会话。[S2][S6] | Client 断开一个 SSE 响应流可表示该请求取消；协议无隐式会话状态。[S3][S7] |
| 审计与远程化 | 信任边界最容易限制在本机；不适合天然跨机器。 | 需要 TLS、OAuth 2.1、资源受众绑定和 HTTP 中间件治理。[S10][S11] |

一个自然的首版拓扑是：Codex 通过 stdio 启动本地产品，产品再通过 stdio 管理官方本地 MATLAB MCP Server。它依赖最少、没有额外网络监听面，且与“单用户本地 PoC”的产品目的地一致。此建议仍须由后续“首版打包、运行时与项目边界”票据结合语言、安装与守护进程需求决定。

若产品需要独立守护进程、多个本地 Client 或断线重连，可以在调用方一侧改用本机 Streamable HTTP。升级远程 MPS 时，改变的是产品上游的 MATLAB Adapter，而不是 Codex 看到的产品工具语义。

## 5. 逐项能力与 Codex 证据等级

### 5.1 工具与 Server instructions

MCP Tools 是 model-controlled 能力；模型可结合上下文自动发现并调用。协议要求声明 `tools` 能力、响应 `tools/list`、支持分页与缓存，并可声明 `listChanged` 后用订阅流发送变更通知。[S12]

Codex 明确支持：读取初始化返回的 `instructions` 作为 Server 级指导；MCP 工具可配置允许/拒绝列表、每工具审批模式、输出 token 限制与超时。[S8][S9] 官方建议 `instructions` 的**前 512 个字符可独立理解**，用于跨工具工作流、约束与限流。[S8]

产品推论：

- 产品应只把稳定、有语义的产品工具直接暴露给 Codex；不要每次 MATLAB 工具变化都让 Codex 的提示词缓存与模型工具目录抖动。
- `instructions` 是帮助模型正确使用的指导，不是访问控制。产品必须在执行端再次校验前置条件、权限和状态。
- MATLAB 工具清单在产品内部发现和缓存。是否转发 `list_changed` 应由产品自己的版本化能力目录决定，而不是无条件透传。

### 5.2 结果、schema 与错误

工具可声明 `outputSchema` 并返回 `structuredContent`，Client 应验证结构化结果；没有 schema 的 Server 也可靠文本、图片、音频、资源链接或嵌入资源返回内容。[S12]

错误有两类：

- 未知工具、畸形请求、Server 内部错误等协议错误使用 JSON-RPC `error`；
- 参数不合格、外部 API 失败、业务逻辑失败等可帮助模型自纠的执行错误使用 Tool Result 的 `isError: true`。[S12]

产品推论：

- 产品工具必须有稳定 `outputSchema`，至少表达 `iterationId`、`revisionId`、`operationId`、状态、证据引用和可恢复错误。
- MATLAB 返回的普通工具错误、MATLAB 异常、MCP 协议错误、传输断开和产品策略拒绝必须分类保存，不能全部压成一段字符串。
- 原始 MATLAB MCP 请求、响应和 `isError` 语义应作为审计事实保存；面向模型的产品响应可以是归一化后的摘要与稳定错误码。

### 5.3 资源、资源模板与订阅

MCP Resources 是 application-driven 能力，用 URI 表示可供模型使用的上下文；Server 可提供 `resources/list`、`resources/templates/list`、`resources/read`，并可选择声明 `listChanged` 与 `subscribe`。[S13]

Codex **公开 MCP 文档**没有像工具一样列出 Resources 的完整支持合同。[S8] 但当前官方源码把资源暴露为模型可调用的 `list_mcp_resources`、`list_mcp_resource_templates` 和 `read_mcp_resource` 工具，说明该提交存在资源实现。[S14] 这属于实现证据，不等同于对所有 Codex 版本和界面的稳定保证。

产品推论：

- 资源适合传递只读规范、模型摘要、**验证证据**目录或大块参考数据，不适合用资源 URI 充当写操作命令。
- 可以让 Codex 读取资源，但关键控制流仍应通过有明确 schema 的产品工具完成。
- Resource subscription 是否被 Codex 持续支持没有被官方文档承诺；首版不要用实时订阅驱动审批或事务。需要变化通知时，使用产品工具返回的显式事件/游标或轮询。

### 5.4 提示词

MCP Prompts 是 user-controlled 的模板，由用户显式选择，经 `prompts/list` 与 `prompts/get` 获取。[S15] Codex 公开 MCP 文档没有列出 Prompt 支持；在当前固定提交的定向源码检索中，也没有发现与资源工具同等级的产品级 `prompts/list`、`prompts/get` 处理入口。该“不存在”只代表本次检索证据，不代表所有 Codex 客户端永远不支持。

产品推论：不要把关键工作流、审批或版本操作建立在对 Codex 自动消费 MCP Prompts 的假设上。产品可保留可机器读取的工作流说明作为资源或 instructions；可执行步骤继续暴露为工具。

### 5.5 Elicitation 与用户输入

现代 MCP 允许 Server 在请求处理中以 `InputRequiredResult` 请求 Client 输入，Elicitation 支持 form 与 URL 两种模式；Client 必须在每次请求声明支持的模式，Server 不得请求未声明模式。[S16][S17] Form 模式不得收集密码、API key、token 等敏感凭据；敏感交互应走 URL 或 Client 外的授权流程。[S16]

Codex 当前源码存在 `elicitation/create`、表单及用户验证扩展的处理路径，并能取消进行中的验证请求。[S18] 但官方 MCP 公开页的“Supported MCP features”没有把 Elicitation 列为跨 Codex 客户端的完整承诺。[S8]

产品推论：

- Elicitation 可以作为本地 Codex 的交互审批通道，但产品必须先检查每次请求声明的 Client 能力；
- Client 不支持、用户拒绝或 Client 中途取消时，产品应有可恢复状态，例如返回 `approval_required` 的持久操作，并允许通过产品 CLI/受控入口完成审批；
- 绝不能把“模型在工具参数里说用户已批准”当作人工批准。批准必须来自可信 Client UI、产品界面或带完整性保护的审批记录。

### 5.6 Sampling 与 Roots

当前 2026-07-28 把 Sampling 与 Roots 标记为弃用，虽在兼容路径中存在，但不应成为新产品关键依赖。[S1][S26] MATLAB 模型迭代不需要产品反向调用模型采样；工作目录和权限应由产品显式配置并在工具参数中标识，而不是依赖 Roots 推断。

### 5.7 Progress、取消与长任务

核心协议的进度是 Server 可选发送的 `notifications/progress`；取消是 Client 的建议性通知，Server 应尽快停止，但在竞态、不可中断调用或不支持取消时可以忽略。即使收到进度，Client 仍应设置最大超时。[S19][S20]

Codex 默认 Server 启动超时 10 秒、单工具超时 60 秒，均可按 Server 覆盖。[S9] 因而一次 MATLAB 编译、仿真或验证运行不能依赖一个默认同步工具调用长期挂起。

协议有三种相关机制：

1. **核心 progress/cancellation**：可选、进度通知不提供持久状态，取消是协作式。[S19][S20]
2. **普通显式句柄**：Server 完全可以由普通产品工具返回 `operationId`，再用另一个产品工具查询、等待或取消。协议对这种句柄没有特殊语义，状态、权限和过期完全由产品负责。[S12]
3. **MCP Tasks 扩展**：使用可选标识 `io.modelcontextprotocol/tasks`，提供持久 `taskId`、`tasks/get` 轮询、`tasks/update` 输入、终态结果与协作式 `tasks/cancel`；必须双方声明支持。[S21]

Codex 当前源码在 Server 声明 Tasks 扩展时会声明 Client 支持、处理 `CreateTaskResult`、轮询任务并在调用生命周期结束时发送任务取消。[S22] 但 Tasks 是扩展，且 Codex 官方 MCP 公开页没有把它列为保证支持的 Stable 能力。

产品结论：

- **关键路径采用产品自有、持久化的 Operation 状态机**，并向 Codex 提供显式查询/取消工具。这可在不同 Client 上工作，也支持产品重启恢复。
- 当 Codex 和产品两端都声明 Tasks 时，可以增加 Tasks 映射作为更好的客户端集成，但产品内部操作身份不得等于 Client 的生命周期。
- 取消只表示“请求停止”。产品必须查明 MATLAB 是否真正停止、进程/会话是否回收、草稿是否被部分修改；无法确认时标为 `cancellation_pending` 或 `unknown_effect`，不能直接标成功或已回滚。

## 6. 发现、能力协商与版本漂移

现代协议要求 Server 实现 `server/discover`，其 `supportedVersions`、Server capabilities 与指示性信息用于能力发现；版本不支持时返回标准错误并列出可支持版本。[S4][S5] Tools 的 `listChanged` 与 subscriptions 允许动态工具清单，但 Server 必须保证同一授权与状态下工具列表一致，不应把其他请求的副作用偷偷变成列表变化。[S12][S23]

产品应把三层清单分开：

1. **Codex 可见的产品清单**：稳定、版本化、数量受控；
2. **MATLAB MCP 发现的原始清单**：可能随 MATLAB、工具箱、Server 版本、认证与连接环境变化；
3. **归一化能力目录**：记录语义操作、原始工具映射、兼容约束、风险类别和证据来源。

发现完成不代表可以自动调用。能力目录只能证明“这个 Server 声称有这个工具及 schema”，不能证明 MATLAB 当前状态适合调用、参数满足领域约束或副作用可回滚。

## 7. 审批、安全与信任边界

### 7.1 协议和 Codex 各自提供什么

MCP 把 Tools 定义为 model-controlled，同时建议应用始终保持人能拒绝调用的能力；协议本身不规定具体 UI 或强制审批工作流。[S12] MCP 还规定：除非来自受信 Server，否则 Client 必须把工具 annotations 当作不可信信息。[S12]

`readOnlyHint`、`destructiveHint`、`idempotentHint`、`openWorldHint` 都是提示，默认值分别趋向保守：非只读、可能破坏性、可能非幂等、可能接触开放世界。[S24]

Codex 官方安全文档说明，应用与 MCP 工具若声明副作用可触发审批；没有 read-only 声明时，破坏性注解通常要求审批。[S25] Codex 也允许 Server 级或逐工具设置 `auto | prompt | writes | approve`。[S8][S9] 当前源码中的判定是：

- `auto`：`readOnlyHint=true` 不要求审批；否则至少存在可能破坏或开放世界时要求审批；
- `prompt`：始终要求；
- `writes`：只要不是明确 `readOnlyHint=true` 就要求；
- `approve`：不因该策略要求审批。[S27]

这些是 Codex 客户端策略，受用户配置、审批模式、版本和可信 Server 假设影响。产品不能把自己的安全证明建立在这些客户端提示之上。

### 7.2 产品必须强制执行的策略

产品应以自己的权威分类决定操作类别，而不是从 MATLAB 或模型生成的 annotations 直接推导权限。至少区分：

- 只读发现与模型读取；
- 草稿内存/临时工作副本修改；
- 持久**模型修订**创建与**晋级**；
- 交互运行与验证运行；
- 外部文件写入、网络访问、Shell、任意代码执行；
- 受控高级调用与未知工具。

面向前端，产品应把实际会写入、晋级、运行或调用未知工具的每个产品工具保守标注；Codex 侧建议使用 `prompt` 或至少 `writes`，不应对这些工具设置 `approve`。同时，产品后端仍须独立验证审批令牌、操作范围、目标修订和有效期。模型能够填写工具参数，但不能签发人工批准。

## 8. 两跳认证与凭据隔离

STDIO 传输 SHOULD NOT 使用 HTTP OAuth 规范，而应从环境取得凭据。[S2] Streamable HTTP 的授权规范要求 OAuth 2.1、受保护资源元数据、资源指示符、访问令牌受众验证、HTTPS 与 PKCE 等安全要求；代理若代表自己访问上游，不得把下游令牌原样透传给上游。[S10][S11]

因此组合产品需要两次独立身份判断：

1. Codex 如何认证**产品**：本地 stdio 靠 OS 进程与用户环境；HTTP 可用 Bearer/OAuth，Codex 已公开支持。[S8]
2. 产品如何认证 **MATLAB MCP**：本地官方 Server 由产品作为子进程管理并传递最小环境；未来 MPS HTTP 端点时，产品作为独立 OAuth Client，取得面向该 MPS 资源的令牌。

不得把 Codex 发给产品的 OAuth token 转交给 MPS，也不得把 MATLAB token 暴露给模型。产品日志、工具参数与资源输出不得包含凭据。

## 9. 产品必须自己承担、协议不能代替的部分

| 产品责任 | 为什么协议不能代替 |
|---|---|
| **迭代**、**草稿**、**修订**、**基线**、**晋级**状态机 | MCP 是上下文与工具调用协议，没有模型修订概念，也没有事务语义 |
| 持久 Operation ID、重试、恢复与跨重启轮询 | Modern MCP 无状态；Tasks 是可选扩展且取消协作；普通工具调用不保证 exactly-once |
| 幂等、并发锁与部分副作用判定 | `idempotentHint` 只是提示，不能防止两个调用同时写模型 |
| 审批策略、职责分离和可信批准记录 | 协议只建议人工参与；Client 策略可配置且模型能生成参数 |
| MATLAB 能力归一化与版本矩阵 | MCP 只给名称与 schema，不给领域兼容、质量或风险结论 |
| 证据完整性、哈希、签章和保留策略 | MCP 内容块仅承载结果，不证明模型修订、输入与环境绑定 |
| 原始调用到产品语义的可追溯映射 | Product 是受治理中介，必须能解释一次修订究竟由哪些上游调用产生 |
| OS/文件/网络隔离 | MCP 不能约束任意 MATLAB 代码继承到的用户权限 |

## 10. 当前协议不能保证的事项

1. **不保证用户一定会看到或批准调用。** MCP 规范只给 SHOULD 级交互建议；实际审批依赖 Host。产品必须拥有最终执行门。
2. **不保证 annotations 可信。** 除非 Server 受信，Client 必须把 hints 当作不可信信息。[S12]
3. **不保证取消会停止副作用。** 取消是协作式；Server 可以忽略，连接关闭也不证明 MATLAB 已停止。[S20]
4. **不保证长任务在断线或重启后可恢复。** 要么采用可选 Tasks 扩展，要么由产品提供持久操作协议；Codex 源码对 Tasks 的支持不是公开 Stable 合同。
5. **不保证所有 Client 都支持 Resources、Prompts、Elicitation 或扩展。** 它们都是能力协商或 Client 特定实现，不能把某一 Codex 版本的源码行为当成跨客户端标准。
6. **不保证工具调用具有事务性、隔离性或幂等性。** 多个工具调用的原子性、回滚和并发控制属于产品领域。
7. **不保证代理可以转发令牌。** HTTP 授权要求面向自身受众的令牌，跨服务凭据必须由产品独立取得或安全隔离。[S11]
8. **不保证工具清单和语义长期稳定。** 动态 MCP Server 可以改变工具集；产品必须有版本化能力目录与降级策略。

## 11. 决策建议

**接受“产品同时是 MCP Server 与 MCP Client”的组合拓扑，并把“产品作为受治理中介”保留为首版架构边界。**

首版建议：

1. Codex 通过 stdio 启动产品；产品内部通过 stdio 管理官方本地 MATLAB MCP Server。
2. Codex 只面对少量、稳定、强 schema 的产品工具；MATLAB 原始工具只在产品内部发现和映射。
3. 所有长操作先由产品创建持久 Operation，再返回显式 ID；向 Codex 提供查询、等待和请求取消工具。
4. 审批与副作用分类由产品强制执行，Codex 审批作为第二层；模型文本和工具 annotations 都不是批准。
5. Resources 只承载只读上下文；Prompts、Sampling、Roots 不作为关键路径；Tasks 仅作为可选 Client 适配。
6. 协议升级采用 Dual-era 适配器思路：调用方与 MATLAB 后端分别协商版本，产品持久状态不使用协议连接充当身份。

这个结论解除“产品作为中介是否可行”的阻塞；存储、证据、具体能力归一化、安全矩阵与进程实现仍分别由已存在的下游票据决定。

## 12. 主要一手来源

- [S1] Model Context Protocol，[Architecture（2026-07-28）](https://modelcontextprotocol.io/specification/2026-07-28/architecture)。
- [S2] Model Context Protocol，[Overview：Messages、Statelessness、Auth（2026-07-28）](https://modelcontextprotocol.io/specification/2026-07-28/basic) 与[规范源码](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/basic/index.mdx)。
- [S3] Model Context Protocol，[Transports 概览](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports)。
- [S4] Model Context Protocol，[Discovery](https://modelcontextprotocol.io/specification/2026-07-28/server/discover)。
- [S5] Model Context Protocol，[Versioning and Compatibility](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning)。
- [S6] Model Context Protocol，[STDIO Transport](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio)。
- [S7] Model Context Protocol，[Streamable HTTP Transport](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http)。
- [S8] OpenAI，[Codex — Model Context Protocol](https://developers.openai.com/codex/mcp)。
- [S9] OpenAI，[Codex Configuration Reference — MCP servers](https://developers.openai.com/codex/config-reference)。
- [S10] Model Context Protocol，[Authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)。
- [S11] Model Context Protocol，[Authorization Security Considerations](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations)。
- [S12] Model Context Protocol，[Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)。
- [S13] Model Context Protocol，[Resources](https://modelcontextprotocol.io/specification/2026-07-28/server/resources)。
- [S14] OpenAI Codex 源码，[MCP resource tool specification](https://github.com/openai/codex/blob/2f7707bbd42d675d33eca96ad376ad285a04674e/codex-rs/core/src/tools/handlers/mcp_resource_spec.rs)、[resource client](https://github.com/openai/codex/blob/2f7707bbd42d675d33eca96ad376ad285a04674e/codex-rs/codex-mcp/src/resource_client.rs) 与[list resources handler](https://github.com/openai/codex/blob/2f7707bbd42d675d33eca96ad376ad285a04674e/codex-rs/core/src/tools/handlers/mcp_resource/list_mcp_resources.rs)。
- [S15] Model Context Protocol，[Prompts](https://modelcontextprotocol.io/specification/2026-07-28/server/prompts)。
- [S16] Model Context Protocol，[Elicitation](https://modelcontextprotocol.io/specification/2026-07-28/client/elicitation)。
- [S17] Model Context Protocol，[Multi Round-Trip Requests](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/mrtr)。
- [S18] OpenAI Codex 源码，[Elicitation client service](https://github.com/openai/codex/blob/2f7707bbd42d675d33eca96ad376ad285a04674e/codex-rs/rmcp-client/src/elicitation_client_service.rs)。
- [S19] Model Context Protocol，[Progress](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/progress)。
- [S20] Model Context Protocol，[Cancellation](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/cancellation)。
- [S21] Model Context Protocol，[Tasks Extension](https://modelcontextprotocol.io/extensions/tasks/overview)。
- [S22] OpenAI Codex 源码，[Tasks client driver](https://github.com/openai/codex/blob/2f7707bbd42d675d33eca96ad376ad285a04674e/codex-rs/rmcp-client/src/tool_task.rs)。
- [S23] Model Context Protocol，[Subscriptions](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/subscriptions)。
- [S24] Model Context Protocol，[2026-07-28 schema：ToolAnnotations](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/schema/2026-07-28/schema.ts)。
- [S25] OpenAI，[Codex — Agent approvals & security](https://developers.openai.com/codex/agent-approvals-security)。
- [S26] Model Context Protocol，[Deprecated Features（2026-07-28）](https://modelcontextprotocol.io/specification/2026-07-28/deprecated)。
- [S27] OpenAI Codex 源码，[MCP approval mode evaluation](https://github.com/openai/codex/blob/2f7707bbd42d675d33eca96ad376ad285a04674e/codex-rs/core/src/mcp_tool_call.rs)。
