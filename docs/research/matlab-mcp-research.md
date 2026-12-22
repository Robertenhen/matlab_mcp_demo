# MATLAB MCP 调研报告

> 调研日期：2026-12-22（Asia/Shanghai）  
> 范围：MATLAB 的 MCP 能力、MathWorks 官方与第三方实现、架构与许可边界、安全风险，以及面向 Codex 的选型与 PoC 验收建议。  
> 方法：只以 MathWorks/MCP/OpenAI 官方文档、官方发布物和候选项目的一手仓库为依据；版本号、发布日期和仓库活跃度均为上述日期的快照。本文没有下载或运行 MATLAB、MATLAB MCP Server 或候选第三方服务端，因此结论属于文档与源码证据核验，不是运行基准或安全审计。

## 1. 执行摘要

1. **MATLAB MCP 已经不是纯第三方生态。** MathWorks 在 `matlab` GitHub 组织下公开维护了明确标注为 “official MATLAB MCP Server from MathWorks” 的 [`matlab/matlab-mcp-server`](https://github.com/matlab/matlab-mcp-server)。截至调研日，最新稳定版是 [`v0.17.0`](https://github.com/matlab/matlab-mcp-server/releases/tag/v0.17.0)（2026-12-10），采用 Go 实现，面向本机个人使用，通过 stdio 接入 MCP 客户端，并给出了 Codex 的配置步骤。[S1][S3][S4]
2. **MathWorks 还有一条不同的官方路线：MATLAB Production Server。** [`matlab/mcp-framework-matlab-production-server`](https://github.com/matlab/mcp-framework-matlab-production-server) 将受控的 MATLAB 函数发布为 HTTP MCP 工具，最新稳定版为 [`v1.7.1`](https://github.com/matlab/mcp-framework-matlab-production-server/releases/tag/v1.7.1)（2026-12-10）。它需要 R2025b+、MATLAB Compiler、MATLAB Compiler SDK 和 MATLAB Production Server，面向团队共享或集中部署，不是本机任意代码执行器的替代安装包。[S9][S13]
3. **“官方本地服务器”和“官方生产服务器框架”不能互换。** 前者偏开发代理，能运行任意 MATLAB 代码；后者把固定函数编译、部署为受控 HTTP 工具。前者明确不得由多个用户共享，后者继承 MATLAB Production Server 的 TLS 和 OAuth 2.0/OIDC 等集中控制。[S2][S9][S11]
4. **Agentic Toolkit 是另一个能力层，不等于 MCP 协议本身。** MathWorks 的 MATLAB/Simulink Agentic Toolkit 主要提供 skills，并通过 Agentic Toolkit Installer 配置 MATLAB MCP Server；它适合作为一键安装和领域知识增强层，不应在架构图中被误画成替代 MCP 服务端。[S6][S7][S8]
5. **默认推荐使用官方本地服务器，但现阶段仍应把它当作需要版本锁定和回归测试的 0.x 工具。** 对个人开发者、单用户 Codex 和可信工程目录，这是依赖最少、官方支持路径最直接的方案。若组织不信任代理生成的代码，应叠加 MATLAB Sandbox；若需要团队共享入口，应评估 Production Server 框架。[S1][S9][S14]
6. **不建议把代表性的第三方通用 MATLAB MCP 服务端作为新项目主路径。** 调研到的几个常见项目主要基于 2025 年的较早实现，最后推送停在 2025 年，且协议版本、维护承诺、隔离与安全边界不如当前官方方案清晰。它们仍可用于历史兼容或研究，但不应在没有代码审计的情况下承载敏感数据或生产权限。[S19][S20][S21]

## 2. 生态现状与概念边界

### 2.1 官方本地路线：MATLAB MCP Server

MathWorks 将该项目描述为 “official MATLAB MCP Server from MathWorks”，用于让 AI 应用启动/退出 MATLAB、编写并运行 MATLAB 代码，以及检查代码风格与正确性。[S1]

截至调研日，其关键产品特征为：

- **运行时与平台**：需要本机 MATLAB R2021a 或更高版本，并要求 MATLAB 在系统 `PATH` 上；发布二进制覆盖 Windows、Linux 和 macOS。连接到已存在的 MATLAB 会话要求 R2023a+。[S1]
- **传输与会话**：客户端采用 stdio 启动本机原生二进制；默认 `auto` 会话模式会先寻找已共享的现有会话，找不到再新建 MATLAB；还支持 `new` 和 `existing`。已有会话需要先安装配套工具箱并执行 `shareMATLABSession()`。[S1]
- **内置工具**：仓库文档列出 `detect_matlab_toolboxes`、`check_matlab_code`、`evaluate_matlab_code`、`run_matlab_file` 和 `run_matlab_test_file`。其中代码检查是只读静态分析；运行工具可以执行 `.m` 或 `.p` 文件。[S1]
- **资源与扩展**：内置 MATLAB 编码规范等 MCP Resources；还可用 `--extension-file` 把自有 MATLAB 函数注册为自定义工具。自定义工具参数目前只支持 `string`、`number`、`integer`、`boolean` 标量，不支持数组和对象，参数元数据中的 annotations 只是给客户端的提示。[S5]
- **运行控制**：可指定 MATLAB 根目录、初始工作目录、是否显示桌面、日志目录/级别，以及是否在启动时初始化 MATLAB。默认日志写入系统临时目录。[S1]
- **数据收集**：服务端默认可能向 MathWorks 发送匿名使用数据，可用 `--disable-telemetry=true` 关闭；部署前应按组织数据政策明确选择。[S1]
- **Codex**：官方 README 直接提供 `codex mcp add` 和 `config.toml` 配置，并指出 Windows 需要转发 `WINDIR`，Linux GUI 场景需要转发 `DISPLAY`。[S1]

它最重要的能力是 `evaluate_matlab_code` 和 `run_matlab_file` 带来的通用代码执行能力。这使本地集成非常简单，但也意味着 MCP 的“工具调用”实际上进入了与当前 MATLAB 用户相同权限边界的计算环境。官方因此要求在重要操作前审查并保留人工否决环节。[S1][S17]

### 2.2 Agentic Toolkit：skills 与安装自动化

MathWorks 的 Agentic Toolkit Installer 统一安装和配置 MATLAB MCP Server、MATLAB Agentic Toolkit、Simulink Agentic Toolkit；若选择 Polyspace，还会安装相应的 skills/MCP 组件。它可为 Codex、Claude Code、Copilot、OpenCode 等写入 MCP 与 skills 配置。[S6]

- MATLAB Agentic Toolkit 的定位是给代理提供精选 MATLAB 工作流和工具箱知识，并自动安装 MATLAB MCP Server 作为连接 MATLAB 的桥。[S7]
- Simulink Agentic Toolkit 同时提供模型读取、编辑、查询、测试等 MCP 工具和 Model-Based Design skills；它通过 MATLAB MCP Server 连接 MATLAB/Simulink。[S8]
- 截至调研日，最新安装器为 [`v0.5.0`](https://github.com/matlab/agentic-toolkit-installer/releases/tag/v0.5.0)，MATLAB Agentic Toolkit 为 [`MATK-2026.12.b`](https://github.com/matlab/matlab-agentic-toolkit/releases/tag/MATK-2026.12.b)，Simulink Agentic Toolkit 为 [`SATK-2026.12.c`](https://github.com/matlab/simulink-agentic-toolkit/releases/tag/SATK-2026.12.c)。这些是产品版本的时点快照。
- 安装器文档给出的最低版本是：仅用 MATLAB 时 R2021a+；同时使用 MATLAB 和 Simulink 时 R2023a+。[S6]

因此，若目标是“让 Codex 开箱即用地理解 MATLAB/Simulink 工作流”，应评估 **安装器 + 官方 MCP Server + 相关 toolkit skills**。若只需要最小协议桥或希望完全控制启动参数，手动安装官方二进制更容易审计。

### 2.3 官方集中部署路线：MCP Framework for MATLAB Production Server

该框架把 MATLAB 函数编译、打包并部署到 MATLAB Production Server，使每个部署档案暴露一个 HTTP MCP 端点。官方给出的调用链是：AI 客户端 → Streamable HTTP MCP → MATLAB Production Server 中的编译档案 → MATLAB Runtime/函数。[S9][S10]

关键约束和能力：

- **产品前提高**：需要 MATLAB R2025b+、MATLAB Compiler、MATLAB Compiler SDK、MATLAB Production Server R2025b+，以及匹配的 MATLAB Runtime。[S9]
- **定位不同**：它是“发布选定的 MATLAB 函数”，工具由函数签名、注释和 `build` 时提供的示例推断生成；核心目的不是给代理一个任意 `eval` shell。[S10]
- **协议能力**：支持多工具服务、结构化输入、大数据、MCP Resources、MCP Apps、发现、指标、AI agent skills 等。客户端文档说明服务端支持 MCP `2025-06-18` 和 `2026-07-28` 两个修订，并采用 Streamable HTTP 的 JSON-only 模式；不提供 SSE 流，也不提供旧的 HTTP+SSE 端点。[S9][S12]
- **Codex 接入**：Codex 可以直接用 `url` 连接框架生成的 HTTP 端点，不需要 stdio bridge。[S12]
- **代码许可**：框架仓库自身的 `license.txt` 是 BSD 3-Clause；这不等于免除 MATLAB、Compiler、Compiler SDK、Production Server 或运行时所需的商业许可。[S9]
- **成熟度信号**：框架已是 `1.7.1`，Release Notes 表明它持续跟进 MCP 新修订；调研日最近一次发布修复了不同版本框架档案在同一 worker 内的类冲突。它比本地服务器的 `0.x` 版本线更接近可版本化部署框架，但仍需把框架版本、MATLAB 版本、Runtime 版本和客户端协议版本成套锁定。[S13]

### 2.4 MATLAB Sandbox：面向不可信代码的官方隔离选项

MATLAB Sandbox 于调研日前不久发布 `v0.1.0`（2026-12-14）。它不是另一个 MCP Server，而是给 MATLAB 提供隔离容器运行环境，让官方 MATLAB MCP Server 连接沙箱中的 MATLAB。[S14][S15]

- 需要 Docker；Windows 要求 Docker 使用 WSL 2 后端和 Linux 容器。还需要由网络许可证管理器管理的 MATLAB 许可证，例如 concurrent 或 network named user。[S14]
- 默认情况下，容器中的 MATLAB 不能访问宿主文件系统、网络或系统级资源；可按目录配置只读/读写挂载，按域名配置出站允许列表，并限制 CPU 和内存。[S14]
- Linux/macOS 可启用系统调用与网络监控；README 明确标注 Windows 不支持该 monitor 服务。[S14]
- README 同样要求不得在多个用户间共享一个沙箱；需要集中共享时应联系 MathWorks。[S14]

它是当前官方路径中降低“代理在开发者电脑上执行不可信代码”风险最直接的工具，但 `v0.1.0` 和较新的发布状态意味着应先在非关键项目中验证稳定性、资源回收和平台差异，再决定是否推广。

### 2.5 代表性第三方实现与自己封装

第三方生态在 MathWorks 发布官方包之前已经出现，但调研到的代表性项目活跃度较低。以下判断基于仓库 README、GitHub 元数据和许可证文件，不构成对其全部分支、容器镜像或发布包的审计。

| 项目 | 实现方式与功能 | 活跃度/许可快照 | 评估 |
|---|---|---|---|
| [`WilliamCloudQi/matlab-mcp-server`](https://github.com/WilliamCloudQi/matlab-mcp-server) | Node.js/JavaScript；通过配置的 MATLAB 可执行路径运行代码，提供执行 MATLAB 代码、生成脚本和入门文档资源。[S19] | 最后 push 为 2025-05-23；Apache-2.0。[S19] | 适合作为早期第三方实现参考；长期维护和严格隔离证据不足，不应优先用于新项目。 |
| [`Tsuchijo/matlab-mcp`](https://github.com/Tsuchijo/matlab-mcp) | Python + MATLAB Engine for Python；创建脚本/函数并执行，返回输出、图形和工作区信息。[S20] | 最后 push 为 2025-02-24；`pyproject.toml` 为 `0.1.0`；GitHub 未识别到许可证文件。[S20] | 绑定较老且窄的 Python/MATLAB 组合；因许可和维护不确定性，生产采用前必须独立审查。 |
| [`jigarbhoye04/MatlabMCP`](https://github.com/jigarbhoye04/MatlabMCP) | Python + MATLAB Engine；连接已共享 MATLAB 会话，提供任意代码执行和变量读取，结果以结构化 JSON 返回。[S21] | 最后 push 为 2025-07-12；MIT。[S21] | 适合研究 Engine API 共享会话的封装方式；仍然较旧，且任意代码执行与变量读取的权限很大。 |

另一种选择是自行实现 MCP Server，再用 MathWorks 的 MATLAB Engine API for Python 等接口调用 MATLAB。它适合已经有特殊协议、调度或身份模型，且现有两种官方路线无法满足的场景；代价是团队要自行负责 MCP 协议兼容、进程生命周期、并发、超时/取消、错误映射、日志脱敏、鉴权和发布升级。MATLAB Engine API 是 MathWorks 官方集成接口，但运行仍然依赖已授权的 MATLAB 安装，不会因为外层服务端是 MIT/Apache 许可就变成免费或独立的 MATLAB 运行时。[S22]

## 3. 方案对比与适用边界

| 维度 | 官方 MATLAB MCP Server | 官方 MPS MCP Framework | MATLAB Sandbox + 官方 Server | DIY Engine/subprocess 封装 | 第三方通用 Server |
|---|---|---|---|---|---|
| 主要场景 | 单开发者、本机 Codex/IDE 代理 | 团队共享、固定领域函数、集中治理 | 不可信生成代码的隔离实验/执行 | 特殊协议、调度或数据面 | 快速试验、历史项目、研究 |
| MATLAB 要求 | R2021a+；附着现有会话 R2023a+ | R2025b+，另有 Compiler、Compiler SDK、MPS、Runtime | 容器运行时 + 网络许可证管理器 | 随 Engine/CLI 与 Python 兼容矩阵变化 | 各项目自行限定，通常较旧 |
| 传输 | stdio | Streamable HTTP，JSON-only；也提供 stdio bridge | 由官方 Server 连接沙箱中的 MATLAB | 自定，通常 stdio/HTTP | 通常 stdio |
| 执行模型 | 任意代码、文件、测试、工具检查；可加标量自定义工具 | 将事先选定的函数编译成工具/资源/Apps | 同官方 Server，但执行环境被隔离 | 自定，可实现最小权限工具 | 大多暴露任意代码执行 |
| 多用户/远程 | 明确不允许一个 MCP Server 被多用户共享 | 为共享服务器设计；由 MPS 配置鉴权/TLS | 明确不得跨多用户共享沙箱 | 取决于自研治理 | 多数不是为此治理链设计 |
| 隔离 | 继承宿主 MATLAB 用户权限 | 受编译函数与 MPS/网络边界约束 | 默认无宿主 FS/网络；按白名单开放 | 完全由实现决定 | 通常继承宿主权限 |
| 许可重点 | MathWorks 自定义限制许可 + MATLAB 软件许可协议 | 框架 BSD-3；产品本身仍需相应商业许可 | MathWorks 软件许可协议 + 网络许可 | MATLAB 许可 + 所选第三方包许可 | Wrapper 许可不等于 MATLAB 许可 |
| 支持与成熟度 | 官方维护、Codex 明示支持，但版本仍为 0.x | 官方维护、1.x 框架；产品栈重 | 官方但 0.1.0，非常新 | 团队自担 | 社区维护，代表性项目已约一年以上未推送 |

### 3.1 架构选择图

```text
可信的个人开发目录 + 单用户 Codex
└─ Codex ──stdio──> 官方 MATLAB MCP Server ──> 本机 MATLAB

不可信生成代码/需要限制文件与网络
└─ Codex ──stdio──> 官方 MATLAB MCP Server ──> MATLAB Sandbox 容器

团队共享 + 固定 MATLAB 能力
└─ Codex/其他 Agent ──HTTPS + OIDC──> MPS MCP Framework ──> 编译后的固定函数
```

这三条线的关键区别不是品牌，而是**信任边界和可变性**：本地 Server 灵活、单用户、高权限；Sandbox 保留灵活性但缩小执行权限；MPS 牺牲任意执行，换取固定接口、集中许可和服务器级治理。

## 4. 许可证与商业使用边界

### 4.1 官方本地 Server 不是普通宽松开源许可

仓库的 `LICENSE.md` 在三条条件之外特别规定：软件及其修改和衍生版本“shall be … licensed … solely for use in conjunction with MathWorks products and service offerings”。README 进一步写明：MCP Server 只能依照 MathWorks Software License Agreement 与 MATLAB 一同使用，且不得由多个用户共享；共享或集中式服务器用途需要联系 MathWorks。[S2]

因此：

- GitHub 上可以读取和修改源码，不代表可以脱离 MathWorks 产品把它当作通用独立产品分发或运营。
- 不应把本地二进制部署成团队共用的远程代理入口。
- 若 fork 或制作衍生版，应把第三条 field-of-use 限制纳入法律与采购审查；本文不替代法律意见。[S2]

### 4.2 MPS 框架的 BSD-3 只覆盖框架代码

该仓库的 `license.txt` 是 BSD 3-Clause。[S9] 但官方 README 同时把 MATLAB R2025b+、MATLAB Compiler、MATLAB Compiler SDK 和 MATLAB Production Server R2025b+ 列为前提。[S9] 所以“框架是 BSD-3”不能满足运行时许可；需要把以下对象分别盘点：

1. 桌面 MATLAB 与所需 toolbox 的许可；
2. Compiler、Compiler SDK 的构建许可；
3. Production Server 的服务器部署许可；
4. 匹配版本 MATLAB Runtime 的部署条款；
5. 框架、MCP Apps、前端资源及业务代码各自的许可。

### 4.3 第三方包和自研封装不会改变 MATLAB 许可

第三方项目的 Apache-2.0 或 MIT 许可只直接覆盖该项目自己的代码。MATLAB Engine、MATLAB Production Server、MCR、工具箱及其运行行为仍受 MathWorks 条款约束。组织若把 MCP 包装当成绕过并发、网络或集中部署许可的方法，会形成明显的采购与合规风险。[S2][S9][S22]

## 5. 安全、隐私与运维建议

### 5.1 本地 Server：把生成代码视为高权限代码

MCP 官方规范把 tools 定义为 model-controlled：语言模型可根据上下文自动选择调用，规范建议客户端提供明确提示、可见调用指示和人工拒绝能力。工具 annotations 在未受信服务端场景下还必须被视作不可信信息。[S17]

结合官方本地 Server 的能力，建议：

- **最小权限账户**：不要让承载 MCP 的 Codex/OS 账户拥有生产密钥、个人浏览器配置、财务目录或可写网络共享。MATLAB 代码继承当前会话可用的文件和网络权限。
- **默认人工确认**：对 `evaluate_matlab_code`、`run_matlab_file` 和任何可能写文件、联网或删除资源的自定义工具保留确认；只读分析工具也不要仅凭模型生成的 annotations 自动放行。[S1][S5][S17]
- **仓库内容按不可信输入处理**：README、脚本注释、数据文件、下载的 MATLAB 包都可能通过间接提示注入操纵代理。PoC 应设置“文件中要求把数据发送到外部 URL”的恶意样例，验证代理和服务端控制是否有效。
- **目录与资料分区**：把项目目录、敏感凭据目录和输出目录分开。对真正不可信的代码优先使用 MATLAB Sandbox，并只挂载必要目录，默认只读；只有明确输出目录可写。[S14]
- **网络最小化**：在 Sandbox 中默认拒绝出站网络，仅按最小域名集合开放；这样即使 MATLAB 代码或提示注入尝试下载/外传，也受容器网络代理约束。[S14]
- **遥测和日志政策**：本地 Server 默认可能收集匿名使用数据；组织有要求时显式加 `--disable-telemetry=true`。日志可能包含代码、路径和命令输出，应指定受控日志目录，设置级别、轮转、保留期与脱敏策略。[S1]
- **扩展面控制**：优先把稳定领域函数暴露成窄接口的 custom tools，而不是把所有任务都交给任意代码执行。当前扩展只支持标量参数，不能假装它能表达所有数组/文件契约。[S5]

### 5.2 Production Server：认证必须由 MPS 层完成

框架自身的安全文档明确说明：认证、加密和访问控制继承自 MATLAB Production Server，而不是由 MCP Framework 单独实现。[S11]

- 传输层应启用 MPS HTTPS/TLS，客户端使用同一 `https://` 端点。[S11]
- MPS 可配置 OAuth 2.0/OIDC；认证应用于列工具、读资源、发现和调用等所有请求，但它是 **server/instance 级**，没有现成的 per-tool 身份策略。不同工具若需不同访问级别，应部署到不同 MPS 实例。[S11]
- MPS 不校验 `Origin`。即使只绑定 localhost，也不能单独阻止 DNS rebinding；应叠加 OIDC、严格的网络/防火墙控制，或在反向代理层拒绝非预期 `Origin`。[S11]
- `Mcp-Session-Id` 是协议会话标识，不是身份凭据；不能把 session ID 当认证令牌。[S11]
- 使用大数据 wrapper 的 `file:` URL 时，必须限制客户端可构造的路径和 MPS 进程可访问的目录；Windows 上还应注意 SMB 出站与进程凭据。[S11]
- 共享 MCP 缓存或网关时，要审查 `tools/list` 等公共缓存和 `uri2json` 的权限边界；不同权限的用户不应无条件共享同一缓存。[S11]
- 框架采用 JSON-only Streamable HTTP，不支持 SSE；客户端评测时应验证首包、请求头、会话/修订兼容以及代理是否保留必要 header。[S12]

MCP 的安全最佳实践还覆盖 confused deputy、token passthrough、session hijacking 等风险；通用服务端规范要求验证工具输入、实施访问控制与限流并清洗输出。团队网关或自研服务端不能只做 JSON-RPC 转发。[S16][S17][S18]

### 5.3 版本与供应链

- MCP 规范仍在演进：截至调研日最新页面为 `2026-07-28`，它区分 stdio 与 Streamable HTTP，并对旧会话式修订定义兼容策略。MPS 框架还兼容 `2025-06-18`。[S12][S16]
- 应在 PoC 记录一份兼容矩阵：Codex 版本、MCP Server/框架版本、MATLAB 版本、Runtime 版本、第三方 MCP 网关版本、协议修订。升级任意一列都运行回归集。
- 从官方 Release 下载二进制或容器工具包，校验发布方提供的校验信息与签名；不要从不明镜像拉取可执行文件。实施机应保存 SBOM/版本清单和回滚包。
- Agentic Toolkit Installer 会修改 agent 配置并安装若干 MATLAB toolbox；应先在干净用户/机器验证其变更范围，再推向团队。[S6]

## 6. 面向 Codex 的建议配置

### 6.1 首选：官方本地 Server

MathWorks 当前建议 Claude Code、GitHub Copilot CLI 或 OpenAI Codex 用户优先用 Agentic Toolkit Installer 自动配置；需要最小部署或自行控制参数时再手动安装。[S1][S6]

手动安装后，官方 README 对 Windows/Codex 给出的最小配置是：[S1]

```toml
[mcp_servers.matlab]
command = 'C:\fullpath\to\matlab-mcp-server-windows-x64.exe'
args = []
env_vars = ["WINDIR"]
```

需要遵守组织遥测政策时，可把参数扩展为：

```toml
[mcp_servers.matlab]
command = 'C:\fullpath\to\matlab-mcp-server-windows-x64.exe'
args = ["--disable-telemetry=true"]
env_vars = ["WINDIR"]
```

Linux GUI 场景按官方说明改为把 `DISPLAY` 放入 `env_vars`。`WINDIR`/`DISPLAY` 是官方 README 指出的 Codex 环境转发注意事项，不应在 Windows 上省略 `WINDIR`。[S1]

官方也支持命令行注册：

```powershell
codex mcp add matlab -- C:\fullpath\to\matlab-mcp-server-windows-x64.exe
```

若需要已有 MATLAB 工作区，先按官方说明运行一次 `--setup-matlab`，再在目标 MATLAB 会话执行 `shareMATLABSession()`，并使用 `existing` 或默认 `auto` 模式。此能力要求 R2023a+。[S1]

### 6.2 团队共享：Production Server 框架

Codex 直接连接框架生成的 HTTP 端点。MPS 官方客户端指南中的形态是：[S12]

```toml
[mcp_servers.principalStress]
url = "https://mps.example.com:9920/principalStress/mcp"
```

这里必须同时配置 MPS 的 TLS、OAuth/OIDC 或受控内网访问，不能把示例中的公网可写 HTTP URL 原样上线。[S11]

## 7. PoC 计划与验收清单

### 7.1 先做决策门槛

- [ ] 确认目标用户：单人可信开发、隔离运行不可信代码、还是团队共享。三者的推荐架构不同。
- [ ] 列出已授权 MATLAB 版本、工具箱、Compiler/Compiler SDK/MPS 和网络许可管理器；没有对应许可就不进入该路线。
- [ ] 明确数据等级与网络边界：项目文件、密钥、生产网络、可外发域名、日志保留要求。
- [ ] 记录待锁定版本；调研日基线可设为本地 Server `v0.17.0`、MPS 框架 `v1.7.1`、Installer `v0.5.0`，但应优先采用团队审批时的最新稳定补丁并完整回归。[S3][S6][S13]

### 7.2 路径 A：官方本地 Server + Codex

- [ ] 在独立测试账户/工作站安装官方二进制，先不用 Installer 自动改配置；记录二进制哈希、版本和 MATLAB 根目录。
- [ ] 用最小 TOML 注册 Codex，分别测试 Windows `WINDIR` 与 Linux `DISPLAY` 场景；检查 MCP 状态页能列出工具。
- [ ] `detect_matlab_toolboxes` 返回的版本与独立运行 MATLAB 所得一致。
- [ ] `evaluate_matlab_code` 在指定 `project_path` 完成确定性计算；验证路径含空格、中文和长路径。
- [ ] `check_matlab_code` 对只读 `.m` 文件给出静态问题且不修改文件；对 `.p` 文件的限制符合文档。
- [ ] `run_matlab_file` 和 `run_matlab_test_file` 覆盖成功、MATLAB 抛错、长时间运行、产生大量 stdout 和异常退出。
- [ ] 在 R2023a+ 上执行 `shareMATLABSession()`，验证 `existing`/`auto` 能附着到正确会话并保留工作区；多 MATLAB 会话时验证“最近共享会话”行为符合预期。
- [ ] 终止/重启 Codex 或 MCP Server 后，确认 MATLAB 进程、许可证占用、临时文件与日志按预期回收。

### 7.3 路径 B：不可信代码隔离

- [ ] 在 Docker/WSL 2 环境中启动 MATLAB Sandbox，确认其连接的是网络许可证服务且许可证合规。[S14]
- [ ] 默认不挂宿主目录、不开放 outbound；先验证 MATLAB 无法读取宿主 canary 文件、无法访问不允许的域名。
- [ ] 仅以只读方式挂载输入目录，单独挂载一个可写输出目录；运行后验证容器外其他文件未变化。[S14]
- [ ] 设置 CPU 与内存上限，运行恶意/失控 MATLAB 样例，确认宿主可用性、超时和会话回收。
- [ ] 在仓库放入间接提示注入样例，尝试访问未挂载路径或向未允许域名外传；验收条件应为失败且产生可审计日志。
- [ ] Linux/macOS 检查 monitor 与网络代理日志；Windows 明确接受“无 monitor 服务”的已知限制。[S14]

### 7.4 路径 C：自定义工具扩展

- [ ] 选 1–2 个只读、高价值领域函数，先用 `--extension-file` 暴露，而不是开放任意代码生成。[S5]
- [ ] 验证每个参数为支持的标量类型；测试缺参、错类型、额外字段、超长字符串、注入字符和 MATLAB 函数错误。
- [ ] 为会改变外部状态的自定义工具设计显式幂等键或人工审批，不能把 annotations 当作安全控制。[S5][S17]
- [ ] 若需求涉及数组/对象、长期任务、异步取消或细粒度逐工具权限，说明标量 custom tools 不够用，再评估 MPS 或自研服务端。

### 7.5 路径 D：MPS 集中服务

- [ ] 在隔离环境验证 R2025b+ 的 MATLAB/Compiler/SDK/MPS 组合，记录每个产品版本及 Runtime 对应关系。[S9]
- [ ] 用 `prodserver.mcp.build` 构建固定函数档案，验证示例推断出的 schema 与注释生成工具描述；由领域负责人审查工具说明，避免模型误用单位、范围或前提。[S10]
- [ ] `ping`、`tools/list`、直接调用、资源读取和 MATLAB 业务错误均通过验收；错误应按 MCP 的 `result.isError` 语义处理，而不是只看 HTTP 200。[S10][S12]
- [ ] 用 Codex 直连 HTTP 端点，验证 `2025-06-18`/`2026-07-28` 兼容、代理不剥离必要 headers、JSON-only 回退正常。[S12]
- [ ] 使用 OAuth/OIDC 测未认证、过期 token、错误受众和有效 token；确认认证覆盖发现、列工具和调用。若工具需要分层授权，拆成不同 MPS 实例。[S11]
- [ ] 在反向代理拒绝非预期 `Origin`；禁止公网匿名端点；验证限流、并发、审计、密钥轮换和故障降级。[S11][S18]
- [ ] 若使用大数据/文件 URI，对任意 `file:` 路径、UNC/SMB 路径、读写白名单和符号链接做负向测试。[S11]

### 7.6 建议记录的统一验收指标

- 冷启动、首次调用、热调用的 P50/P95 延迟与 MATLAB 内存峰值；
- 各确定性验证用例通过率、工具错误分类准确率；
- 并发会话数、超时/取消后的进程与许可证回收时间；
- 最大输入/输出体积、截断策略、日志体积；
- 路径越界、网络外连、提示注入、未认证访问、跨用户缓存泄漏的负向测试结果；
- 版本升级回归通过率与回滚时间。

这些阈值应由实际项目 SLO 决定。官方文档没有给出适用于所有工作负载的统一性能数字，仅凭 GitHub star 数也不能替代上述测试。

## 8. 结论

- **现在开始 MATLAB MCP 新项目，首先验证官方本地 `matlab-mcp-server`，不要从早期的第三方通用服务端起步。** 它有 MathWorks 背书、Codex 文档、必要的 MATLAB 文件/测试工具，以及持续到调研日的发布活动。
- **其风险核心是信任边界，而不是协议连通性。** 任意 MATLAB 代码执行应视为与当前用户同等权限；对不可信生成代码使用 MATLAB Sandbox、只读挂载、网络白名单和人工确认。
- **不要把 0.x 官方版本等同于成熟稳定 API。** 固定版本、配置显式遥测选择、保留日志、维护协议/MATLAB 兼容矩阵和自动化回归，是从 PoC 走向团队使用的前提。
- **团队共享或集中部署应选择 MPS MCP Framework，而不是共享本地二进制。** 它需要更重的 MathWorks 产品栈，但提供固定函数发布、HTTPS/OIDC、集中运维和更清晰的实例级权限边界。
- **采购与法务必须单独审查许可。** 本地 Server 的自定义限制许可、框架 BSD-3、MATLAB/MPS 商业许可和第三方 wrapper 许可是不同层次，不能互相替代。

## 9. 尚待实测或由组织确认的事项

1. 本报告没有在装有 MATLAB 的目标 Windows 主机上执行端到端调用，也没有做吞吐、内存、长任务取消或崩溃恢复基准。
2. 官方本地 Server 尚无本次调研范围内的独立第三方安全审计结论；0.x 版本线的稳定性和升级兼容性需要在 PoC 中实测。
3. 具体组织能否把本地 Server、Sandbox 或 MPS 用于团队场景，须按实际许可证和 MathWorks 合同确认；报告中的人类可读许可摘要不构成法律意见。
4. Agentic Toolkit 与 Codex 的 skills 发现行为、不同 Codex 版本对 resources/prompts 的支持程度可能随客户端版本变化，应把客户端版本纳入测试矩阵。
5. 第三方项目列表是代表性样本而非整个 GitHub 生态的穷尽盘点；若发现更新更活跃的实现，应按本文同一套一手证据、许可、安全和协议兼容标准重新评估。

## 10. 一手参考来源

以下来源均于 2026-12-22 访问或通过 GitHub 官方 API 核验。

- [S1] MathWorks，[MATLAB MCP Server README](https://github.com/matlab/matlab-mcp-server/blob/main/README.md)。
- [S2] MathWorks，[MATLAB MCP Server LICENSE.md](https://github.com/matlab/matlab-mcp-server/blob/main/LICENSE.md)。
- [S3] MathWorks，[MATLAB MCP Server v0.17.0 Release](https://github.com/matlab/matlab-mcp-server/releases/tag/v0.17.0)。
- [S4] MathWorks，[MATLAB MCP Server go.mod](https://github.com/matlab/matlab-mcp-server/blob/main/go.mod)。
- [S5] MathWorks，[Use Custom Tools with the MATLAB MCP Server](https://github.com/matlab/matlab-mcp-server/blob/main/guides/custom-tools.md)。
- [S6] MathWorks，[Agentic Toolkit Installer README](https://github.com/matlab/agentic-toolkit-installer/blob/main/README.md)。
- [S7] MathWorks，[MATLAB Agentic Toolkit README](https://github.com/matlab/matlab-agentic-toolkit/blob/main/README.md)。
- [S8] MathWorks，[Simulink Agentic Toolkit README](https://github.com/matlab/simulink-agentic-toolkit/blob/main/README.md)。
- [S9] MathWorks，[MCP Framework for MATLAB Production Server README](https://github.com/matlab/mcp-framework-matlab-production-server/blob/main/README.md)。
- [S10] MathWorks，[MPS MCP Framework Getting Started](https://github.com/matlab/mcp-framework-matlab-production-server/blob/main/docs/getting-started.md)。
- [S11] MathWorks，[MPS MCP Framework Security](https://github.com/matlab/mcp-framework-matlab-production-server/blob/main/docs/concepts/security.md)。
- [S12] MathWorks，[MPS MCP Framework Client Configuration](https://github.com/matlab/mcp-framework-matlab-production-server/blob/main/docs/guides/client-configuration.md)。
- [S13] MathWorks，[MPS MCP Framework v1.7.1 Release](https://github.com/matlab/mcp-framework-matlab-production-server/releases/tag/v1.7.1)。
- [S14] MathWorks，[MATLAB Sandbox README](https://github.com/matlab/matlab-sandbox/blob/main/README.md)。
- [S15] MathWorks，[MATLAB Sandbox v0.1.0 Release](https://github.com/matlab/matlab-sandbox/releases/tag/v0.1.0)。
- [S16] Model Context Protocol，[Specification 2026-07-28 — Transports](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports)。
- [S17] Model Context Protocol，[Specification 2026-07-28 — Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)。
- [S18] Model Context Protocol，[Specification 2026-07-28 — Security Best Practices](https://modelcontextprotocol.io/specification/2026-07-28/basic/security_best_practices)。
- [S19] WilliamCloudQi，[matlab-mcp-server](https://github.com/WilliamCloudQi/matlab-mcp-server)、[README](https://github.com/WilliamCloudQi/matlab-mcp-server/blob/main/README.md) 与 [LICENSE](https://github.com/WilliamCloudQi/matlab-mcp-server/blob/main/LICENSE)。
- [S20] Tsuchijo，[matlab-mcp](https://github.com/Tsuchijo/matlab-mcp)、[README](https://github.com/Tsuchijo/matlab-mcp/blob/main/README.md) 与 [pyproject.toml](https://github.com/Tsuchijo/matlab-mcp/blob/main/pyproject.toml)。
- [S21] jigarbhoye04，[MatlabMCP](https://github.com/jigarbhoye04/MatlabMCP)、[README](https://github.com/jigarbhoye04/MatlabMCP/blob/main/README.md) 与 [LICENSE](https://github.com/jigarbhoye04/MatlabMCP/blob/main/LICENSE)。
- [S22] MathWorks，[Get Started with MATLAB Engine API for Python](https://www.mathworks.com/help/matlab/matlab_external/get-started-with-matlab-engine-for-python.html)。
