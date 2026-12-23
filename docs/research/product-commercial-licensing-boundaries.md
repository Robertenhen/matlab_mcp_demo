# MATLAB 模型迭代产品：商业化与分发许可边界

> 调研日期：2026-12-23（Asia/Shanghai）  
> 对应票据：`.scratch/matlab-model-iteration/issues/15-product-commercial-licensing-boundaries.md`  
> 范围：MATLAB MCP Server、Agentic Toolkit Installer、MATLAB/Simulink Agentic Toolkit、MATLAB Sandbox、MCP Framework for MATLAB Production Server、MATLAB Engine API、MATLAB Runtime 与 MATLAB Production Server 在产品打包、分发、修改、托管和多用户使用中的许可边界。  
> 性质：面向产品、销售和工程的条件清单，不是法律意见。许可证的解释、客户合同和具体商业模型必须由法务与 MathWorks 书面确认。

## 1. 执行摘要

1. **首版最稳妥的商业模式是“客户自带授权 MATLAB 栈，产品负责编排”。** 客户自行安装并授权 MATLAB、Simulink、所需工具箱及官方 Agentic Toolkit/MCP Server；自研产品只包含自己编写的编排、状态、审批、修订和证据代码。这样仍需遵守与官方组件交互的条款，但避免了直接转售或打包 MathWorks Programs 的问题。[S1][S4][S6][S8][S9][S12][S13]
2. **官方本地 MATLAB MCP Server、Agentic Toolkit Installer 以及 MATLAB/Simulink Agentic Toolkit 不是普通 BSD/MIT 开源软件。** 它们的代码许可允许在满足条件时再分发和修改，但附加了“只能为与 MathWorks 产品和服务一起使用而许可”的 field-of-use 条件。其 README 还明确：本地 MCP Server 不得由多个用户共享。[S1][S2][S4][S5][S6][S7][S8][S9]
3. **Production Server MCP Framework 的仓库许可是标准 BSD 3-Clause，但产品授权与代码许可必须分开看。** 该框架代码可依 BSD 条件再分发和修改；运行它仍需要客户持有相应版本的 MATLAB、Compiler、Compiler SDK、Production Server 和 Runtime。不能把框架的 BSD 许可当作服务器产品或 MATLAB 运行时的免费许可。[S10][S11][S12][S14]
4. **MATLAB Compiler 与 Compiler SDK 明确提供编译成果的免版税部署路径，但有边界。** 官方说明由这些工具创建的应用/组件可免版税共享给没有 MATLAB 的用户，由匹配的 MATLAB Runtime 执行；同时仍要求遵守 MathWorks Software License Agreement 和 Program Offering Guide。它不授权产品免费提供 MATLAB Production Server 本身，也不授权绕过模型、工具箱或服务器许可。[S15][S16]
5. **MATLAB Engine API for Python 不会把 MATLAB 变成免费可嵌入运行时。** 官方 `matlabengine` 包的许可证同样带 field-of-use 限制；其用途是调用已安装的 MATLAB。自研产品可依赖客户机器上的 Engine API/MATLAB，但若要把 Engine 包或其二进制随商业产品打包，必须另行书面确认。[S17][S18]
6. **MATLAB Sandbox 的代码许可不覆盖 MATLAB Programs 或容器镜像。** 仓库明确区分“代码文件”与“MathWorks Programs”；使用还需网络许可证管理器，且 README 禁止在多个用户间共享一个 sandbox。不得把 Sandbox 镜像、MATLAB 容器产品或运行时当作普通应用依赖再分发。[S19][S20]
7. **遥测、日志和商标是独立于代码许可的三类义务。** 官方 MCP Server 和 Agentic Toolkit Installer 默认可能向 MathWorks 发送匿名使用数据，并各有明确关闭参数。产品若自动安装、启动或包装它们，必须披露默认值并尊重用户/企业策略。模型内容、生成代码、路径和运行输出仍可能是客户机密，应默认留在客户环境。MATLAB、Simulink、MathWorks 等是 MathWorks 商标；代码许可没有授予品牌、Logo 或“官方合作”背书。[S1][S4][S21]

## 2. 版本与许可证快照

以下是 2026-12-23 的版本快照，商业化审批必须绑定具体发布版本重新核对：

| 组件 | 调研日版本 | GitHub 识别许可 | 仓库许可文本的实质 |
|---|---:|---|---|
| [MATLAB MCP Server S1/S2/S3] | `v0.17.0` | `NOASSERTION` | 类似 BSD 的再分发/修改条款 + MathWorks field-of-use；第三方组件另附许可。 |
| [Agentic Toolkit Installer S4/S5] | `v0.5.0` | `NOASSERTION` | 同上；仓库内按 Go 依赖逐项附带第三方许可。 |
| [MATLAB Agentic Toolkit S6] | `MATK-2026.12.b` | `NOASSERTION` | 同上，没有另行声明可脱离 MathWorks 产品使用。 |
| [Simulink Agentic Toolkit S7] | `SATK-2026.12.c` | `NOASSERTION` | 同上；工具描述明确要求与 MATLAB 和 Simulink 一起使用。 |
| [MATLAB Sandbox S8/S19] | `v0.1.0` | `NOASSERTION` | 自定义 MathWorks Cloud Reference Architecture License；只覆盖仓库代码，不覆盖 MathWorks Programs。 |
| [MPS MCP Framework S10/S11] | `v1.7.1` | `BSD-3-Clause` | 标准三条款 BSD；前提产品另有商业许可。 |
| [`matlabengine` PyPI 包 S17/S18] | `26.2.5`（访问时最新） | PyPI 元数据指向包内 `LICENSE.txt` | 版权保留 + 类似 BSD 条款 + MathWorks field-of-use。 |

版本链接：

- [MATLAB MCP Server v0.17.0](https://github.com/matlab/matlab-mcp-server/releases/tag/v0.17.0)
- [Agentic Toolkit Installer v0.5.0](https://github.com/matlab/agentic-toolkit-installer/releases/tag/v0.5.0)
- [MATLAB Agentic Toolkit MATK-2026.12.b](https://github.com/matlab/matlab-agentic-toolkit/releases/tag/MATK-2026.12.b)
- [Simulink Agentic Toolkit SATK-2026.12.c](https://github.com/matlab/simulink-agentic-toolkit/releases/tag/SATK-2026.12.c)
- [MATLAB Sandbox v0.1.0](https://github.com/matlab/matlab-sandbox/releases/tag/v0.1.0)
- [MPS MCP Framework v1.7.1](https://github.com/matlab/mcp-framework-matlab-production-server/releases/tag/v1.7.1)

## 3. 逐组件边界

### 3.1 官方本地 MATLAB MCP Server

许可证原文允许源代码和二进制再分发及修改，但要求保留版权/条件/免责声明，并要求软件及修改和衍生版本“solely for use in conjunction with MathWorks products and service offerings”。仓库同时说明项目包含适用各自条款的第三方组件。[S2]

README 的额外产品边界是：MCP Server 只能依照 MathWorks Software License Agreement 与 MATLAB 一起使用，must not be shared by multiple users；共享或集中服务器用途需联系 MathWorks。官方文档的默认运行方式也是单客户端启动本机 stdio 进程。[S1]

对产品意味着：

- **可作为客户环境中的依赖。** 客户有合法 MATLAB 授权，产品启动或连接其本地官方 Server，通常比把 Server 嵌入产品更容易解释。
- **代码许可证确实有再分发文字，但商业打包不能只看这段文字。** field-of-use、README 的单用户限制、目标客户是否拥有 MATLAB、是否修改二进制、是否把多个 Agent/用户接到一个实例，都需要写进 MathWorks 确认问题。
- **不得把本地 Server 做成团队共享入口或 SaaS 后端。** 即使技术上可改成 HTTP，也超出 README 对 shared/centralized server 的提示范围；应改用 Production Server 路线或取得 MathWorks 明确授权。
- **修改或 fork 不是规避许可的方法。** 修改和衍生版本仍受同一 field-of-use；外层自研代码采用 MIT/Apache 不会改变内置官方二进制或 MATLAB 行为的条款。[S2]

### 3.2 Agentic Toolkit Installer 与 MATLAB/Simulink Agentic Toolkit

安装器和两个 toolkit 仓库的许可证同样允许在保留声明等条件下再分发与修改，并附加只能配合 MathWorks 产品使用的限制。安装器 README 明确，它会下载 toolkit、安装所需 MATLAB 工具箱、写入 Agent skills 与 MCP 配置；选择 MATLAB MCP 的用途同样不得由多个用户共享。[S4][S5][S6][S7][S8][S9]

对产品意味着：

- 产品可以把官方安装器作为**客户主动选择的准备步骤**，检测其状态并提供精确命令，而不是默认把自己的安装包变成 MathWorks 组件转售包。
- 若产品要静默调用安装器，应事先提示它可能修改用户级或项目级 Agent 配置、安装 MATLAB 工具箱并下载组件；许可与产品体验都要求可撤销、可审计。
- 若产品把 toolkit skills 或安装器二进制打进自己的付费安装包，应取得书面确认，并保留 `LICENSE.md`、第三方许可目录及版本来源。[S4][S5]
- Simulink Agentic Toolkit README 对 MCP Server 的说明更明确：只能与 MATLAB 和 Simulink 一起依照 MathWorks Software License Agreement 使用，且不得多用户共享。[S9]

### 3.3 MCP Framework for MATLAB Production Server

该仓库的 `license.txt` 是 BSD 3-Clause：允许源代码和二进制再分发、修改及商业使用，条件是保留版权与免责声明，且不能未经书面许可用 MathWorks 名称或贡献者名称推广衍生品。[S11]

但框架 README 同时列明运行前提：MATLAB R2025b+、MATLAB Compiler、MATLAB Compiler SDK、MATLAB Production Server R2025b+ 和匹配 MATLAB Runtime；服务器要启用 archive management，并依照 MPS 配置。MPS 许可证由 Network License Manager 管理并在 server instance 中配置 license server/files。[S10][S12][S14]

对产品意味着：

- **可以复用、修改并按 BSD 条件随产品分发框架代码。** 仍需附带版权、条件和免责声明，并审查仓库平台二进制内 `yaml2json` 等第三方许可。[S11]
- **框架 BSD 不提供 MATLAB 产品或 MPS 的运行权。** 客户自托管时，客户应取得对应版本组合；产品供应商对外托管时，供应商必须确认由谁持有服务器、Compiler SDK、运行时及相关部署许可。
- **Compiler SDK 的免版税分发不等于 MPS 服务器免费。** 官方说明由 Compiler/Compiler SDK 生成的应用或组件可免版税共享并由 MATLAB Runtime 执行，但 MPS 自身仍需有效许可证。二者必须分别列在报价和合规清单中。[S14][S15][S16]
- **多用户能力是许可与产品的分界点。** MPS 是官方面向共享/生产请求的路线；本地 MCP Server 则明确排除多用户共享。产品若想提供团队共享，应把这一路线放进架构和采购，而不是共享本地 Server。[S1][S10][S14]

### 3.4 MATLAB Sandbox

Sandbox 的许可证标题为 `MATHWORKS CLOUD REFERENCE ARCHITECTURE LICENSE`。它首先明确：仓库只“refer to”商业产品、服务和虚拟机镜像等 MathWorks Programs；Programs 另按 MathWorks Software License Agreement 授权。随后才把再分发、修改、保留声明和 field-of-use 条件适用于**仓库中的文件**，并指向 `thirdpartylicenses.txt`。[S19]

README 还要求 Docker、由网络许可证管理器管理的 MATLAB 许可证，并明确不得在多个用户间共享一个 sandbox；集中共享需联系 MathWorks。[S20]

对产品意味着：

- 不应把 Sandbox 仓库代码许可误读为 MATLAB 容器镜像或 MATLAB 程序的再分发许可；许可证明确把二者排除在外。[S19]
- 首版产品若把 Sandbox 作为不可信代码隔离选项，最好是可选集成：客户自行安装 Docker、配置 NLM 并启动 Sandbox，产品通过文档化接口连接和治理。
- 若产品要代为推送 MATLAB 镜像、打包容器或提供一个共享 sandbox，须取得 MathWorks 的商业与许可确认。多用户共享更明确落在禁止范围。[S19][S20]
- Sandbox 的仓库级第三方许可汇总在 `thirdpartylicenses.txt`，其中包含多种组件条款；若分发 CLI 二进制而非仅依赖官方发布，仍在产品发布时附带适用的完整 notices。[S19][S21]

### 3.5 MATLAB Engine API for Python 与自研适配器

MathWorks 官方文档把 MATLAB Engine API for Python 定义为从 Python 调用 MATLAB 函数的包；安装来源包括 MATLAB 安装目录或官方 PyPI 包 `matlabengine`。[S17] PyPI `26.2.5` 的源码包 `LICENSE.txt` 是带 field-of-use 的 MathWorks 限制许可：允许在条件满足时再分发和修改，但软件及衍生版本只能为配合 MathWorks 产品和服务使用。[S18]

对产品意味着：

- Engine API 适合自研适配器，但不会改变“MATLAB 是独立商业程序”的事实。客户仍需安装兼容 MATLAB 并拥有相应许可；开源 MCP SDK 与自研服务端代码不能替代 MATLAB 授权。
- 默认最稳妥的做法是让客户从 MathWorks 官方渠道或自己的 MATLAB 安装中取得 Engine API，而不是由产品重新分发 `matlabengine` 源码/二进制。
- 若产品商业安装包要捆绑 Engine 包、MEX 库或其他 MathWorks 二进制，必须确认再分发、支持版本、修改义务和 target machine 仍需 MATLAB 的条件。
- 自研适配器只使用 MATLAB MCP 协议或 Engine API，不复制 MathWorks MCP Server 的受限源代码，可以降低代码许可耦合；但不能降低 MATLAB、工具箱、Production Server 与运行时的产品许可。

### 3.6 MATLAB Compiler SDK、MATLAB Runtime 与编译成果

MathWorks 官方明确：

- MATLAB Runtime 是可在未安装 MATLAB 的机器上执行编译应用的共享库和文件集合；应用由 MATLAB Compiler 或 Compiler SDK 构建时需要匹配版本 Runtime。[S15]
- MATLAB Compiler 与 Compiler SDK 生成的应用/组件可以按其条款免版税共享给没有 MATLAB 的用户。[S15][S16]
- MATLAB Compiler 产品 FAQ 进一步写明，可以分发并向应用收费而无需向 MathWorks 支付版税，但应用必须遵守 MathWorks Software License Agreement 和 Program Offering Guide。[S16]

因此，产品有两条不同技术商业路径：

1. **交互式本地迭代：**客户必须有可启动并执行任意代码的授权 MATLAB 环境；产品是上层应用。
2. **固定受控能力编译部署：**将产品自己的固定 MATLAB 函数用 Compiler SDK 编译成组件/档案，按官方许可路径交付或部署；MPS 服务器本身仍另行取得许可证。

不得把“编译应用可免版税分发”扩张为：可以免费分发 MATLAB、工具箱、MPS、MATLAB Runtime 修改版，或把编译成果用于其 Program Offering 未允许的产品形态。具体应用是否属于获准的 Program Offering，应让法务按客户合同和 MathWorks 确认。

## 4. 推荐的产品分发模式

### 4.1 首版：客户自带 MATLAB，产品只分发原创编排层

建议默认采用：

```text
客户自行取得并安装：
  MATLAB + Simulink + 工具箱 + 官方 MCP/Agentic Toolkit
                    ▲
                    │ 客户机器上的授权依赖
自研产品：
  Codex gateway + 能力目录 + 状态机 + 审批 + 修订 + 证据
```

产品交付物只包含自研源代码/二进制、文档与可选的开源依赖。安装器执行**环境检测**并给出官方安装链接/命令；客户确认后才调用官方安装器或填入已有官方 Server 路径。这是当前证据下最少需要 MathWorks 特批的模式，但仍应在商业发布前让法务确认官方软件的调用、配置与推荐方式不构成未经授权的捆绑或托管。[S1][S4][S6][S8][S9][S10]

### 4.2 可选：经确认后打包官方本地组件

只有取得 MathWorks 对具体商业模型的确认后，才考虑把官方本地 MCP Server、Installer 或 toolkit 放进产品安装包。获批后的最低工程控制应包括：

- 每个组件和第三方依赖的许可证、版权声明、版本、来源、哈希与 SBOM 随发行物保存；
- 不删除或弱化 field-of-use、第三方许可与免责声明；
- 产品只在客户有相应 MATLAB 权益的单用户环境使用本地 Server；
- 默认参数显式遵守组织遥测策略，并在产品 UI/EULA 中说明 MathWorks 的数据收集；
- 升级前重新做法务差异审查，不能因为上一版获批就覆盖新版本。

### 4.3 团队或托管：明确由谁取得 MPS/Compiler 许可

存在两种不同商业模式，不能混为一谈：

- **客户自托管：**客户在自己的数据中心部署 MPS 和有 license 的框架/工具；产品供应商交付上层应用或适配器。客户负责 MPS、Compiler SDK、Runtime、用户认证与数据合规。
- **供应商托管：**产品供应商运营 MPS、向多个客户提供服务。供应商需自行确认产品许可、托管权、云部署权、MPS 版本、Compiler SDK 和 Program Offering；可能需要 MathWorks 商业合作或再销售协议。不能押注“客户的桌面 MATLAB 许可证覆盖供应商服务器”。

本地官方 Server 不得作为这两种团队/托管路线的共享后端。[S1]

## 5. 遥测、日志、商标与第三方组件

### 5.1 遥测

- MATLAB MCP Server 可能向 MathWorks 发送 fully anonymized 使用信息，文档写明默认开启，可用 `--disable-telemetry=true` 关闭。[S1]
- Agentic Toolkit Installer 也可能发送 installer 与 MCP Server 的匿名使用信息，默认开启；`--disable-telemetry=true` 的设置会跨后续会话保持。[S4]
- 调研到的 Sandbox、Simulink Agentic Toolkit 与 MPS MCP Framework README 没有给出同等级别的数据收集声明；**README 未写不等于证明不收集**。产品应在捆绑版本上审计出站流量、许可文件和隐私声明，必要时向 MathWorks 书面询问。
- 产品若自动启动或安装官方组件，应让用户看见 MathWorks 遥测开关，而不是把匿名收集隐藏在安装日志里。企业客户可能要求统一关闭；产品的自有遥测应是独立、可解释、可关闭的策略。

### 5.2 日志与模型内容

上述代码许可不授予产品把客户模型、代码、路径、工作区变量、仿真结果上传到供应商云端的权利。任意 MATLAB 代码和 Simulink 结果可能包含核心知识产权。产品应默认本地保存与最小化采集，日志脱敏、加密、设置保留期；任何跨设备上传都由客户明确授权并写入 DPA/安全条款。官方许可证中的匿名遥测不能替代产品自己的隐私合规。

### 5.3 商标与宣传

MathWorks 商标页面列明 MathWorks、MATLAB、Simulink、MATLAB Production Server、MATLAB Compiler SDK 等均为其商标或注册商标，并说明名称未出现在列表中不构成放弃权利。[S21]

建议：

- 产品使用独立品牌；描述性文字可写“works with MATLAB® and Simulink®”，不要在商业产品名中把 MATLAB 当作自己的名称主体。
- 没有明确授权时不要使用 MathWorks/MATLAB 官方 Logo、徽章、“官方合作伙伴”“官方认证”或暗示由 MathWorks 赞助、审核、背书。
- MPS Framework 的 BSD 许可还明确禁止未经书面许可用 MathWorks 名称推广衍生品。[S11]
- 营销材料、安装包名称、域名和社媒账号应经过法务/品牌审查；代码许可不是商标使用许可。

### 5.4 第三方依赖

- 官方 MCP Server 的 `go.mod` 包含 MCP Go SDK、OpenTelemetry、gRPC、OAuth、UUID、JSON Schema 等大量组件；仓库的 `licenses/` 为每个组件保存许可与 `component.json`。[S3]
- Installer 的 `licenses/` 目录同样逐项保存依赖许可；这些条款独立于 MathWorks 顶层许可。[S5]
- Sandbox 用单个 `thirdpartylicenses.txt` 汇总第三方条款。[S19]
- MPS Framework 的平台二进制目录下也带 `yaml2json` 等 legal 文件，不能只复制顶层 BSD 文本。[S11]

产品发布应保留实际分发二进制对应的完整 notices。Apache-2.0、BSD、MIT 等义务不同，某些条款还要求 NOTICE/非背书声明；是否包含 copyleft 或额外专利条款必须按锁文件与二进制 SBOM 自动扫描，不能凭“都是 Go 依赖”判断。

## 6. 建议的许可色彩清单

### 绿色：通常可先做，但保留书面记录

- 产品自行实现 MCP 中介、能力目录、状态机、审批、修订和证据，不复制受限官方源码。
- 客户自行从其 MathWorks 账户安装 MATLAB/Simulink/工具箱、官方 MCP Server 和 Agentic Toolkit；产品做检测与连接。
- 依 BSD-3 条件复用 MPS MCP Framework 代码并保留声明，同时明确运行前提高度商业依赖。
- 销售产品自己的工程、治理、培训和集成服务；收费本身不触发上述代码许可的版税条款，但整体商业模式仍需法务确认。
- 若产品包含 Compiler SDK 生成的固定应用，按官方“可免版税分发”路径设计，同时让 MathWorks 确认具体 Program Offering 和部署形态。[S15][S16]

### 黄色：发布前必须取得书面确认

- 在付费产品安装包内捎带官方本地 MCP Server、Installer 或 toolkit 二进制/源码。
- 修改官方 MCP Server 后以自研品牌发行，或由产品自动更新其二进制。
- 自动调用 Installer 修改客户 Agent 配置、安装 MATLAB 工具箱，或默认改变 MathWorks 遥测。
- 将 `matlabengine` 作为产品依赖再分发。
- 由供应商运营 MPS 或多租户服务、把 Compiler SDK 产物作为云服务的重要组成部分。
- 在产品名称、Logo、网站或销售材料中使用 MathWorks 商标超出纯说明性兼容表述。
- 把 Sandbox CLI、镜像或网络许可配置纳入商业安装流程。

### 红色：当前证据下不要做

- 让多个用户共享官方本地 MATLAB MCP Server；README 明确禁止并要求联系 MathWorks。[S1]
- 在多个用户间共享一个 MATLAB Sandbox；README 明确禁止。[S20]
- 把 MPS Framework BSD 许可宣传为“MATLAB/MPS 可免费商用”。
- 通过自研 MIT/Apache MCP 封装向没有 MATLAB 权益的客户提供任意 MATLAB 代码执行。
- 把 MATLAB Runtime、MATLAB 容器镜像、Engine 二进制或第三方组件当作无许可约束的普通 Docker/Go/Python 依赖再分发。
- 在没有 MathWorks 授权时使用官方 Logo 或暗示官方背书。

## 7. 需要 MathWorks 或法务书面回答的问题

1. 若商业产品安装器只下载并调用官方 Release，而不在自身产物中保存二进制，是否仍构成需要单独许可的再分发或托管？
2. 在付费产品安装包中打包未修改的官方本地 MCP Server 二进制，允许的客户、收费模式、声明和升级责任是什么？
3. 对官方本地 Server 的修改或衍生版本能否按产品品牌分发，如何判断仍属于“use in conjunction with MathWorks products”？
4. 产品自动安装 Agentic Toolkit/Installer 并修改 Codex 配置是否需要额外许可、遥测披露或用户同意文本？
5. MATLAB Sandbox 的官方二进制、CLI、Docker 镜像与 MATLAB Programs 分别允许怎样再分发？商业产品只做连接器与集成是否足够？
6. `matlabengine` PyPI 包可否作为商业产品的安装依赖自动安装；若打包，哪些文件可以随应用再分发？
7. 供应商自营的 MPS 团队服务、私有云服务或多租户 SaaS 各需要什么级别 MPS、Compiler SDK、Runtime 和合作协议？
8. 使用 MATLAB Compiler SDK 构建的自有模型操作函数是否属于可免版税 Program Offering；向客户收费、由客户托管或由供应商托管是否有不同结论？
9. 哪些 MathWorks 名称属于可直接使用的兼容性描述，哪些产品名、域名、Logo 和“MATLAB MCP”宣传措辞需要品牌批准？
10. 如果产品默认以 `--disable-telemetry=true` 启动官方组件，是否满足客户隐私要求并符合相应使用条款？

建议由法务把问题整理成一页商业流程和一张发布包清单后发给 MathWorks；不要向技术支持只问抽象“能否商用”，而应描述实际安装包、谁持有许可证、谁运行进程、是否收费和是否多用户。

## 8. 工程发布清单

- [ ] 生成组件清单：自研代码、官方组件、MATLAB Programs、第三方依赖分别列出版本、来源、许可与是否随包分发。
- [ ] 为每个官方 Release 保存对应 `LICENSE.md`/`license.txt`、第三方许可目录和 SBOM；不把 “NOASSERTION” 自动当作无许可。
- [ ] 安装包只包含法务批准的文件；默认“客户自带”模式不拷入未批准的 MathWorks Programs。
- [ ] 安装器展示将修改的 Agent 配置、将安装的 MATLAB 工具箱、网络下载与遥测默认值。
- [ ] 产品或客户策略能明确关闭/控制 MATLAB MCP Server 与 Installer 的遥测；产品自有遥测独立披露。
- [ ] 客户模型、代码、路径、工作区与输出默认本地存储；云端上传需 opt-in 和合同依据。
- [ ] 多用户访问在产品层直接禁用本地 Server/Sandbox 共享；团队模式要求 MPS 或其他获批后端。
- [ ] 产品品牌、网站、Logo 和销售话术经过商标/背书审查。
- [ ] 每次升级官方组件、框架或第三方依赖时重新跑许可差异和 Program Offering 检查。

## 9. 一手来源

以下来源均于 2026-12-23 访问。GitHub `main` 链接是当日内容；正式发行仍需绑定发布 tag/提交哈希。

- [S1] MathWorks，[MATLAB MCP Server README](https://github.com/matlab/matlab-mcp-server/blob/main/README.md)，尤其 Data Collection、Security、Licensing and Usage。
- [S2] MathWorks，[MATLAB MCP Server LICENSE.md](https://github.com/matlab/matlab-mcp-server/blob/main/LICENSE.md)。
- [S3] MathWorks，[MATLAB MCP Server go.mod](https://github.com/matlab/matlab-mcp-server/blob/main/go.mod) 与 [逐组件 licenses 目录](https://github.com/matlab/matlab-mcp-server/tree/main/licenses)。
- [S4] MathWorks，[Agentic Toolkit Installer README](https://github.com/matlab/agentic-toolkit-installer/blob/main/README.md)。
- [S5] MathWorks，[Agentic Toolkit Installer LICENSE.md](https://github.com/matlab/agentic-toolkit-installer/blob/main/LICENSE.md) 与 [licenses 目录](https://github.com/matlab/agentic-toolkit-installer/tree/main/licenses)。
- [S6] MathWorks，[MATLAB Agentic Toolkit README](https://github.com/matlab/matlab-agentic-toolkit/blob/main/README.md) 与 [LICENSE.md](https://github.com/matlab/matlab-agentic-toolkit/blob/main/LICENSE.md)。
- [S7] MathWorks，[Simulink Agentic Toolkit README](https://github.com/matlab/simulink-agentic-toolkit/blob/main/README.md) 与 [LICENSE.md](https://github.com/matlab/simulink-agentic-toolkit/blob/main/LICENSE.md)。
- [S8] MathWorks，[Agentic Toolkit Installer Releases](https://github.com/matlab/agentic-toolkit-installer/releases)。
- [S9] MathWorks，[Simulink Agentic Toolkit Releases](https://github.com/matlab/simulink-agentic-toolkit/releases)。
- [S10] MathWorks，[MCP Framework for MATLAB Production Server README](https://github.com/matlab/mcp-framework-matlab-production-server/blob/main/README.md)。
- [S11] MathWorks，[MCP Framework for MATLAB Production Server license.txt](https://github.com/matlab/mcp-framework-matlab-production-server/blob/main/license.txt) 与 [平台二进制 legal 目录示例](https://github.com/matlab/mcp-framework-matlab-production-server/tree/main/bin/win64/yaml2json/legal)。
- [S12] MathWorks，[MATLAB Production Server：On-Premises Installation](https://www.mathworks.com/help/mps/on-premise-installation.html)。
- [S13] MathWorks，[MATLAB Production Server 产品页](https://www.mathworks.com/products/matlab-production-server.html)。
- [S14] MathWorks，[Manage Licenses for MATLAB Production Server](https://www.mathworks.com/help/mps/qs/license-management-for-matlab-production-server.html)。
- [S15] MathWorks，[About MATLAB Runtime](https://www.mathworks.com/help/compiler/about-the-matlab-runtime.html) 与 [Download and Install MATLAB Runtime](https://www.mathworks.com/help/compiler/install-the-matlab-runtime.html)。
- [S16] MathWorks，[Deploy Applications with MATLAB Compiler](https://www.mathworks.com/help/compiler/deploy-application-with-mcr.html) 与 [MATLAB Compiler 产品页/FAQ](https://www.mathworks.com/products/compiler.html)。
- [S17] MathWorks，[Get Started with MATLAB Engine API for Python](https://www.mathworks.com/help/matlab/matlab_external/get-started-with-matlab-engine-for-python.html)、[Install MATLAB Engine API for Python](https://www.mathworks.com/help/matlab/matlab_external/install-the-matlab-engine-for-python.html)。
- [S18] MathWorks 官方文档指向的 PyPI 包，[matlabengine 26.2.5 项目页](https://pypi.org/project/matlabengine/26.2.5/)；[PyPI JSON](https://pypi.org/pypi/matlabengine/26.2.5/json) 对应的源码包 `LICENSE.txt`。
- [S19] MathWorks，[MATLAB Sandbox LICENSE.md](https://github.com/matlab/matlab-sandbox/blob/main/LICENSE.md) 与 [thirdpartylicenses.txt](https://github.com/matlab/matlab-sandbox/blob/main/thirdpartylicenses.txt)。
- [S20] MathWorks，[MATLAB Sandbox README](https://github.com/matlab/matlab-sandbox/blob/main/README.md)。
- [S21] MathWorks，[Trademarks](https://www.mathworks.com/company/aboutus/policies_statements/trademarks.html)。

## 10. 对产品决策的直接建议

票据要支持的决策已经清楚：**首版采用“BYOL / bring your own licensed MATLAB stack”模式，产品不把 MathWorks 商业程序、镜像或受限官方二进制当作默认依赖再分发；团队路线只在客户自持 MPS 或另行取得 MathWorks 商业确认后开放。**

这不是放弃商业收费。产品可以销售自研的编排、能力目录、审批、修订、证据、恢复、审计和垂直领域能力；若未来需要编译交付自有 MATLAB 算法，再按 Compiler SDK 的免版税 Program Offering 路径让法务确认。把 MATLAB 权利留在客户或明确合作关系中，可以让产品的工程与销售路线在许可证上最透明。
