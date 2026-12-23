# MATLAB MCP 能力契约矩阵

> 调研日期：2026-12-22（Asia/Shanghai）  
> 范围：官方本地 MATLAB MCP Server、Simulink Agentic Toolkit 的 MCP 扩展、官方 MCP Framework for MATLAB Production Server，以及它们对“MATLAB 模型迭代产品”的能力目录、协议适配、证据与恢复设计的影响。  
> 方法：以固定 Release 的官方源码、工具清单、schema、安装说明、协议一致性文档和 Release Notes 为一手证据。本文没有运行 MATLAB、MCP Server 或 Production Server；未执行的行为一律标为待实测，不把工具描述当成运行保证。

## 1. 决策摘要

1. **默认本地能力面是可数的，不是“自动暴露全部 MATLAB”。** 官方本地 Server `v0.17.0` 默认注册 5 个单会话工具和 2 个内置 Resource。把 Simulink Agentic Toolkit `2026.12.c` 作为 extension file 加载后，再增加 9 个模型工具，形成 14 个工具的默认组合。[L1][L2][S1][S2]
2. **模型工具有了，但完整模型生命周期工具还没有。** Simulink 扩展覆盖结构读取、表达式读取、参数查询/解析、内存内编辑、诊断、结构检查、已保存文件扫描和 Gherkin 测试；没有名为模型保存、仿真、比较、晋级或回滚的独立 MCP 工具。仿真等动作仍需通过 `evaluate_matlab_code`、自定义 MATLAB 函数或 Production Server 包装函数完成。[S2]
3. **本地与 Production Server 是两种不同契约。** 本地 Server 的工具输出多数是面向人的 Text/PNG，只有少数工具声明结构化输出；Production Server `v1.7.1` 为构建时选定的 MATLAB 函数生成 `inputSchema`、`outputSchema` 和 `structuredContent`，适合稳定领域接口，但不能在运行时任意执行新代码。[L1][L2][P1][P2]
4. **可动态发现的只是协议表面。** `tools/list`、`resources/list`、工具名称、描述、输入 schema 和 annotations 可以发现；真实副作用、事务边界、取消效果、测试通过语义、并发顺序和结果可复现性不能从 schema 推出，必须按“Server 版本 × MATLAB 版本 × 工具箱 × 工具版本”建立实测契约。[L1][S1][P1]
5. **两边都没有为通用长任务提供完整合同。** 本地文档直接建议把客户端工具超时提高到例如 600 秒；Production Server 文档明确写明服务端不发送进度通知，收到 `notifications/cancelled` 也不会停止正在执行的请求。产品必须自己的作业 ID、外部状态和恢复协议，不能把 MCP 请求 ID 当作业 ID。[S9][P1][P5]
6. **annotations 只能辅助路由，不能成为审批或安全的唯一依据。** 本地多会话的 `start_matlab_session` 被标成 `readOnlyHint: true`，而它显然会启动进程；Simulink `model_test` 标成 `idempotentHint: true`、`destructiveHint: false`，同时文档又说它会自动创建测试工件。工具说明本身甚至要求调用方不要相信错误分类之外的隐含保证。[L4][S2]
7. **“全部已暴露能力”的合理产品定义是：** 动态发现原始能力，维护归一化的稳定产品操作；原始工具作为有版本、有审批、有结果归类的受控高级入口。不要把所有工具无差别地自动升级为产品的安全操作。[L1][L3][S1][P1]

## 2. 版本与证据口径

| 表面 | 调研快照 | 证据状态 |
|---|---|---|
| 官方本地 MATLAB MCP Server | [`v0.17.0`](https://github.com/matlab/matlab-mcp-server/releases/tag/v0.17.0)，2026-12-10，提交 `2332b64f870c02f5a50827fcad393567c93d6a6f` | 固定 tag 的 README、Go 源码、工具定义、Resource 定义、Release Notes |
| Simulink Agentic Toolkit | [`SATK-2026.12.c`](https://github.com/matlab/simulink-agentic-toolkit/releases/tag/SATK-2026.12.c)，2026-12-17，提交 `716731d5f7416df40c34c184cc37a4e86015f992`；`tools/VERSION=1.0.39` | 固定 tag 的 `tools.json`、`registry.json`、安装说明、manifest |
| 本地 Server 使用的 MCP Go SDK | `v1.4.1`，提交 `580f2a09be5c5b7ed4d868aa74ad1019dfd5160a`；由本地 Server `go.mod` 固定 | 固定 tag 的 SDK 源码；用于推断协议协商，仍需实际握手确认 |
| MCP Framework for MATLAB Production Server | [`v1.7.1`](https://github.com/matlab/mcp-framework-matlab-production-server/releases/tag/v1.7.1)，2026-12-10，提交 `fb624da4e9f69d0533f39e96e92a3f34cc6249f8` | 固定 tag 的 README、协议一致性、schema、发现、资源、指标、Release Notes 与可见 MATLAB 源码 |

标记含义：

- **源码/清单**：固定 tag 的代码或机器清单直接支持。
- **官方文档**：官方仓库文档明确写出，但没有在本文环境执行。
- **推导**：由源码或协议结构直接推导，需运行时确认。
- **待实测**：一手材料没有给出足够保证。

## 3. 官方本地 Server `v0.17.0`

### 3.1 连接与发现契约

- 实现固定使用 MCP `StdioTransport`，客户端启动本地二进制并通过 stdin/stdout 交换 JSON-RPC；没有在此二进制中发现可配置的远程 HTTP transport。[L5]
- `go.mod` 固定 MCP Go SDK `v1.4.1`。该 SDK 默认最新协议是 `2025-06-18`，并识别 `2025-11-25` 草案及更早版本；支持列表没有 `2026-07-28`。因此按依赖源码推导，本地 Server 的默认握手是 `2025-06-18` 或客户端明确选择的已识别旧版/草案，不会原生使用 Production Server 的 `2026-07-28`；实际 Codex 握手仍应记录。[L8][SDK1]
- 工具与 Resource 在 Server 启动进入 MCP loop 前一次性注册。自定义工具文档要求修改 extension file 后重启 Server；源码未发现运行时热加载或 `listChanged` 发出逻辑。产品应在每个连接建立后重新读取清单，而不是假设进程存活期间集合不变。[L1][L3][L5]
- Server 会在客户端声明 MCP Roots 能力时请求 `roots/list`，并在收到 roots changed 后刷新。Roots 在这里用于选定 MATLAB 初始工作目录；它没有被实现成文件访问边界。[L1][L5]
- Server 通过初始化结果的 `instructions` 提供总则，但没有注册 MCP Prompts；能力面是 Tools 与 Resources。[L5]

### 3.2 默认单会话语义

默认 `--use-single-matlab-session=true`。Server 持有一个 MATLAB 会话，所有工具调用共享该会话的当前目录、路径、变量、图窗和模型内存状态；会话结束时停止。客户端设置的 `matlab-session-mode=auto|new|existing` 决定这个单会话如何找到或启动 MATLAB，不等同于下面的多会话模式。[L1][L6]

默认核心工具如下。这里的 `R/destructive/idempotent/openWorld` 是 `tools/list` 预期返回的 annotations 语义；`idempotent` 不是产品可依赖的重试保证。[L4]

## 3.3 默认 5 个核心工具

| 工具 | 输入 | 输出与错误表面 | 状态/副作用边界 | Annotations 与注意点 |
|---|---|---|---|---|
| `detect_matlab_toolboxes` | 无 | 结构化 `installation_info` 字符串 | 在 MATLAB 会话执行 `ver`；读取版本与安装产品 | `readOnly=true`；实现仍依赖/启动 MATLAB 会话，annotation 的 `idempotent=false` |
| `check_matlab_code` | `script_path`：绝对 `.m` 文件路径 | 结构化 `code_issues[]`：描述、行/列、严重度、是否可修复 | 调用 MATLAB Code Analyzer；官方称不执行、不修改脚本。仍需加载 MATLAB 会话 | `readOnly=true`；输出 schema 是本地核心工具中最适合产品消费的一个 |
| `evaluate_matlab_code` | `code`；可选绝对 `project_path` | 非结构化 Text 与 PNG；`nodesktop` 的 MATLAB error 从 v0.16 起转成 MCP tool error | 执行任意字符串，可修改会话、文件和外部世界；可改变当前目录；错误后是否留下部分状态由代码决定 | `readOnly=false, destructive=true, idempotent=false, openWorld=true`；无事务、提交、回滚或幂等键 |
| `run_matlab_file` | `script_path`：绝对 `.m`/`.p` 文件 | 非结构化 Text/PNG | 先将会话当前目录切到脚本所在目录，再按脚本名运行；同名 `.p` 优先于 `.m`；脚本可任意修改环境 | `destructive=true`；一次调用包含“切目录 + 执行”两个副作用 |
| `run_matlab_test_file` | `script_path`：绝对 `.m`/`.p` 测试文件 | 非结构化 Text；源码只把 `runtests(...)` 的捕获输出返回给模型 | 运行 MATLAB 测试框架，可改变会话、文件与环境 | `destructive=true`；实现没有检查 `TestResult` 对象，也没有声明结构化测试结果，故不能仅凭 MCP 成功认定测试全部通过 |

源码证据：[工具注册与模式选择](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/internal/adaptors/mcp/server/configurator/configurator.go)、[evaluate 定义](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/internal/adaptors/mcp/tools/singlesession/evalmatlabcode/definition.go)、[check 定义](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/internal/adaptors/mcp/tools/singlesession/checkmatlabcode/definition.go)、[run file 用例](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/internal/usecases/runmatlabfile/runmatlabfile.go)、[run test 用例](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/internal/usecases/runmatlabtestfile/runmatlabtestfile.go)、[错误与返回转换](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/internal/adaptors/mcp/tools/utils/responseconverter/responseconverter.go)。  
Annotations：[L4]。工具错误行为更新：[v0.16.0 Release](https://github.com/matlab/matlab-mcp-server/releases/tag/v0.16.0)。

### 3.4 路径、输出与错误限制

- `evaluate_matlab_code` 的 `project_path`、`run_matlab_file` 和测试文件的路径校验，只检查“是 MATLAB 主机上的绝对路径、类型/扩展正确且存在”。可见实现没有把路径限制到 MCP Roots、项目根或某个 allowlist；因此 `roots` 不能替代产品自己的路径边界。[L7]
- 运行成功时，核心执行工具把 Console Output 作为 Text、图窗作为 PNG 返回。大型数组、工作区对象和任意 MATLAB 返回值不会自动出现为结构化字段；需要显式 `disp`、`writetable`/`save` 等代码，或自定义工具输出。[L2]
- v0.16 起，`nodesktop` 下执行类 MATLAB 错误以 MCP tool error（`result.isError`）返回并带 identifier；桌面/调试模式又支持 `input` 提示词和 MATLAB debugger 的交互式继续调用。这提高了可调试性，但也说明一次调用可能在输入提示或调试断点处返回，而非执行到完成。产品不能把“收到响应”直接等同“脚本正常结束”。[v0.16.0 Release](https://github.com/matlab/matlab-mcp-server/releases/tag/v0.16.0)、[输入工作流源码测试](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/tests/system/input_workflow_test.go)、[调试工作流源码测试](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/tests/system/debug_workflow_test.go)。

### 3.5 内置 Resources

Server 启动时静态注册两个 Markdown Resource：[L10]

| 名称 / URI | 内容 | 契约 |
|---|---|---|
| `matlab_coding_guidelines` / `guidelines://coding` | 内嵌 MATLAB 编码规范 | 只读静态文本，估计约 20 KB；读取不调用 MATLAB |
| `plain_text_live_code_guidelines` / `guidelines://plain-text-live-code` | plain-text Live Code `.m` 生成规则 | 只读静态文本，估计约 10 KB；文档注明执行该格式需要 R2025a+ |

它们不是模型结构或参数数据，也不会随项目变化。对 Simulink 产品而言，可读性参考有限。

### 3.6 自定义 MATLAB 工具

`--extension-file` 在启动时加载 JSON。每个工具需要 `name/title/description/inputSchema`，并额外有 MATLAB `signature` 映射。当前限制：[L3]

- 顶层输入 schema 必须是 object，每个属性只支持 `string`、`number`、`integer`、`boolean`；不支持数组、对象等复杂 schema。
- 一个工具按 `input.order` 拼成 MATLAB 函数调用，因此复杂结构通常只能编码成字符串由 MATLAB 函数再解析。
- 函数必须已在 MATLAB path 上；工具定义更新后要重启 Server。
- 输出走与执行工具相同的非结构化 Text/PNG 转换；没有 `outputSchema`，也没有声明结构化输出。
- annotations 可写，也可省略；文档说明的是 MCP 默认语义，不是运行时安全校验。
- 只在单会话模式加载；自定义工具不能与内置工具重名。

这使 extension file 足以包装“读取模型摘要、保存、仿真、比较”等领域函数，但不是强类型模型 API。对结构体和数组，Product 要么约定 JSON 字符串协议并由 MATLAB 函数验证，要么使用 Production Server 的生成 schema。

### 3.7 隐藏的多会话工具面

固定 tag 源码还存在 README 未公开的 `--use-single-matlab-session=false`。设成 false 后，注册的是 4 个多会话工具，而不是默认 5 个加自定义工具：[L6]

| 工具 | 输入/输出 | 说明 |
|---|---|---|
| `list_available_matlabs` | 无输入；结构化版本与 `matlab_root[]` | 枚举主机 MATLAB |
| `start_matlab_session` | `matlab_root`；结构化 `session_id`、`ver_output`、`add_ons_output` | 启动会话；annotation 却标为只读，进一步说明 hints 不可作为策略事实 |
| `eval_in_matlab_session` | `session_id`、可选 `project_path`、`code`；非结构化 Text/PNG | 对指定会话执行代码 |
| `stop_matlab_session` | `session_id`；结构化确认文本 | 停止指定会话 |

此模式没有 `check_matlab_code`、`run_matlab_file`、`run_matlab_test_file`、两套 Resources 中的模式差异或自定义工具加载。由于 flag 是隐藏参数且未出现在 README，产品只能在能力探测后将其列为实验性适配，不能作为首版公开契约。

## 4. Simulink Agentic Toolkit `2026.12.c`

### 4.1 它怎样进入 MCP

Installer 把 p-code MATLAB 工具装入 MATLAB path，并把 `tools/tools.json` 传给官方 Server 的 `--extension-file`。因此这 9 个工具不是另一个 MCP Server，也不是 Protocol 层的 Prompts；它们是与核心工具并列的自定义工具。Skills 是单独的 `SKILL.md` 目录，由调用方 Agent 文件系统读取，不会出现在 `tools/list` 或 `resources/list`。[S1][S2][S9]

要求 MATLAB R2023a+ 与 Simulink；9 个工具在 `registry.json` 中都标为 `>=R2023a`。安装说明建议 MCP 客户端把工具超时提高到例如 600 秒，因为仿真和测试可能超过默认超时。[S1][S9]

### 4.2 9 个 MCP 工具

所有输入都在 `tools.json` 中建模为 string，数组、布尔值和对象以 JSON 文本或 `"true"/"false"` 字符串传入，这是本地自定义工具标量限制的直接结果。下表“输出”来自工具描述；协议层统一是非结构化 Text，未声明 `outputSchema`。[S2][L3]

| 工具 | 主要输入 | 描述承诺的结果 | 副作用、边界与证据 |
|---|---|---|---|
| `model_overview` | `model`、`scope`、`detail=tree/interfaces/full` | 子系统层次、接口和连接摘要 | annotations 为只读、幂等；通常需要加载模型。`scope` 支持 block ID；schema 未用 enum 限制 detail |
| `model_read` | `model`、`scope`、`depth=0/1/inf` | 拓扑、连接、表达块算法的表达式；变量引用保留为名称 | 只读；Model Reference、Subsystem Reference、Library 只显示接口；隐藏内容的 Masked Subsystem 需以其 block 为 scope 再读 |
| `model_query_params` | `model`、JSON 数组 `targets`、JSON 数组 `params`、string `compile` | 块、信号、模型配置及部分编译后参数 | annotations 称只读/幂等；`compile=true` 会编译模型，可能写入内存缓存、触发回调或诊断。把 “readOnly” 等同于“无进程副作用”没有依据 |
| `model_resolve_params` | `model`、JSON 数组 `expressions` | 在 base/model/mask workspace 与 data dictionary 中解析变量数值，并标出来源/遮蔽关系 | 只读查询；不支持算术、函数调用和矩阵字面量，这些要退回 MATLAB 执行 |
| `model_edit` | `model`、单一 `scope`、单行 JSON `operations`、`layout_mode` | 有序执行 add/connect/disconnect/configure/delete/replace/create_subsystem/layout，并返回 created 引用 | 修改模型内存状态；`destructive=true, idempotent=false`。描述明确写 **“Operations continue on error”**，即一个调用可能部分成功；没有声明原子提交、保存或自动回滚 |
| `model_read_diagnostics` | 模型/scope/severity 等筛选、分页、token 限制 | 最新 Diagnostic Viewer stage 的结构化语义结果 | 只读并且不会启动编译/仿真；返回依赖该 MATLAB 会话“最近一次”阶段，空结果不能证明模型正确，产品需把诊断与其触发动作绑定 |
| `model_check` | `model`、`scope`、JSON 数组 `checks` | 未连接端口、悬空线、Stateflow edit-time lint 的问题列表 | 描述用于 `model_edit` 后的结构审计；不等价于编译、仿真或全部 Model Advisor 规则 |
| `model_scan` | `model`、`command=grep`、RE2 `pattern` | 在已保存 `.slx` 的原始 XML 中做目标搜索，返回可供 edit 的 ID | 只读、速度快；读取磁盘而非内存，未保存修改可能得到 `MODEL_LOCKED`；过滤 config/package metadata；不解析变量或编译类型。它是官方提供的加速型原始文件扫描，不是完整 Simulink 语义解析器 |
| `model_test` | `model`、`gherkin_file`、JSON 场景数组、verbose、draft_mode、coverage | 用 Gherkin/TOML front matter 场景做行为测试，承诺 pytest-style 结果和失败信号轨迹 | 描述称会自动创建测试工件；README 明确该工具需要 Simulink Test，`coverage=decision` 另需 Simulink Coverage。manifest annotations 却是 `destructive=false, idempotent=true`；实际覆盖、并发和清理策略待实测 |

源码证据：[工具 schema、annotations 与 signatures](https://github.com/matlab/simulink-agentic-toolkit/blob/SATK-2026.12.c/tools/tools.json)、[MATLAB 版本与函数映射](https://github.com/matlab/simulink-agentic-toolkit/blob/SATK-2026.12.c/tools/registry.json)、[安装与超时说明](https://github.com/matlab/simulink-agentic-toolkit/blob/SATK-2026.12.c/Manual-Coding-Agent-Setup.md)。

### 4.3 产品必须自己补齐的缺口

- 没有 `model_save`、`model_load`、`model_simulate`、`model_compare`、`model_rollback` 或 `run_record` 工具。`model_edit` 明确只处理内存内模型；保存/仿真需 MATLAB 代码、自定义 extension 或 Production Server 包装函数。[S2][S9]
- 没有通用模型仿真 MCP 工具并不等于不能仿真：Agentic Toolkit 的 `simulink-simulate-model` 是 skills-catalog 中的技能，可指导 Agent 通过 `evaluate_matlab_code` 调用 MATLAB/Simulink。但技能不在协议层，其行为也不是可由 `tools/list` 验证的 MCP 契约。[S2][S3]
- 工具描述承诺“结构化输出”“pytest-style results”，但当前 transport 仍是 custom-tool handler 的 Console Text/PNG，没有 `outputSchema` 校验。产品需要为结果文本建立版本化解析器，或优先用自建函数/Production Server 返回正式结构。
- `model_edit` 的部分成功语义要求每次调用前后都重新读取模型事实；不能以 tool error 判断“没有任何修改”。这也让调用方必须自行重试、补偿和晋级。

## 5. Production Server MCP Framework `v1.7.1`

### 5.1 它暴露什么

它不是预装的一组模型工具。开发者使用 `prodserver.mcp.build` 将一个或多个 MATLAB 函数编译进 `.ctf` 档案，部署到 MATLAB Production Server，再通过 `/<archive>/mcp` 暴露为工具。构建时可附 Resources、可附一个共享所有工具的 MCP App。工具与资源列表在档案构建时固定，`listChanged=false`；更新能力需要重新构建、部署和等待新档案真正应答。[P1][P2][P8]

前提高：MATLAB R2025b+、MATLAB Compiler、MATLAB Compiler SDK、MATLAB Production Server R2025b+ 和匹配的 MATLAB Runtime。[P0]

### 5.2 工具与资源表面

| 项目 | 契约 |
|---|---|
| 用户函数生成的工具 | 工具名、函数注释描述、由 arguments/example/`%#schema` 生成的 `inputSchema` 与 `outputSchema`；成功结果可带 `structuredContent`。支持 multi-tool archive、标量/数组/struct、JSON 与 Invertible 两种 wire encoding。[P2][P3] |
| `read_mcp_resource` | 每个档案都有的内置工具，输入 `uri`，返回资源结构；未知 URI 成为 tool error。即使没有 Resources 也出现。[P4] |
| `uri2json` | 只有 build 了 MCP App 才存在；只对声明 `io.modelcontextprotocol/ui` 的客户端出现在列表，用 `_meta.ui.visibility=["app"]` 隐藏于模型；普通客户端调用被拒。[P6][P7] |
| 开发者 Resources | URI、文本/二进制内容、名称、描述、MIME 在构建时嵌入档案；只读、无动态数据、无 Resource templates。[P4] |
| MCP App Resource | 可选的单一内嵌 HTML，每个档案一个 view，并链接到所有工具。[P6] |
| Metrics / Discovery | `/api/metrics` 的实例、档案、工具调用计数和耗时（重启清零）；`/api/discovery` + `/<archive>/signature` 发现档案与 MATLAB 签名，需相应 MPS 配置。[P5][P7] |

复杂类型不是任意 JSON 都可用：plain JSON 不支持 categorical、table、timetable、复数等；Invertible 可编码更多 MATLAB 类型，但函数句柄、`containers.Map`、`calendarDuration` 仍不能直接传，需要 wrapper/typemap。大类参数默认超过 64 个元素可由 Auto wrapper改为 `file:`/`http:` URL；这类工具必须把 URL 可访问目录和外传风险纳入产品证据模型。[P3][P4]

### 5.3 协议与错误

- v1.7.1 支持 MCP `2025-06-18` 会话式与 `2026-07-28` 无会话式，两者都走 JSON-only HTTP；旧版 `2025-03-26`/`2024-11-05` 仅在 2025 会话模式下作为别名接受。没有 SSE，不支持 JSON-RPC batch、Prompts、Resource templates、Server-to-client requests/notifications。[P1]
- `tools/list`、`tools/call`、`resources/list`、`resources/read` 可用；2026-07-28 用 `_meta` 与 `MCP-Protocol-Version`/`Mcp-Method` 等 header 路由，并返回 cache hints；2025-06-18 用 `Mcp-Session-Id`。[P1]
- 协议错误与业务错误严格分离：请求结构、未知工具和参数校验属于 JSON-RPC error；函数实际运行后抛错走 HTTP 200 的 `result.isError=true`。2026-07-28 下部分参数校验也改成 `isError`，所以产品必须按 revision 解析，不能只查 HTTP status 或 `isError`。[P1]
- Tool 输入按 `inputSchema` 预校验；工具内 arguments block 的更深约束仍可能运行到函数后才报错。[P1]

### 5.4 长任务、取消、重试与状态

- 服务端不发送 server-to-client notifications；虽然没有单独的异步 job 协议，工具调用可能自然持续很久。官方高性能客户端 `prodserver.mcp.call` 对 `tools/call` **永不自动重放**，因为它可能已经执行；只对 discover/list 等无副作用请求重试。产品也不能把写工具自动当成“安全重试”。[P1][P5][P8]
- 服务端收到 `notifications/cancelled` 时只记录 `prodserver:mcp:RequestCancelled`，**不停止请求**。调用方可以断开等待，但无法据协议断言 MATLAB 计算已终止或文件未变化。[P5]
- 2025-06-18 的 session ID 只是能力路由 token，不是认证；MPS 不要求 worker 保留会话状态，2026-07-28 根本无会话。工具状态必须放外部存储或每次请求重建，不能依赖“上次调用的 MATLAB 内存”。[P1][P10]
- 更新同名档案时 URL 不变；`build/deploy` 通过 `MATLAB-MCP-Archive-UUID` 和 ping 等待新版本真正接管，超时抛 `DeployedArchiveStale`。这能证明部署版本切换，不等于业务模型修订已通过验证。[P8]

### 5.5 Schemas 与证据质量

Production Server 的机器契约明显强于本地扩展：

- 生成的 input/output schema 可用于参数错误定位和结构化结果；默认 plain JSON 对大矩阵、Inf/NaN、table 等有明确编码边界，Invertible 可解决其中一部分。[P2][P3]
- 结构化的“输出”仍只说明形状与类型，不自动说明业务成功。比如工艺函数可以合法返回一个表示失败或 saturate 的值；产品仍要定义 invariant、检查、断言和证据。
- v1.7.1 文档与可见源码没有声明框架自动生成 MCP tool annotations；不要假设有 readOnly/destructive/idempotent hints。工具权限和风险必须由产品按领域函数语义手工登记。[P1][P9]

## 6. 横向契约矩阵

| 维度 | 本地官方 Server + Simulink Toolkit | Production Server Framework |
|---|---|---|
| 物理模型 | 一个本地 stdio Server + 长驻/附着 MATLAB | HTTP 端点 + 编译档案 + MPS worker |
| 工具从哪里来 | 核心固定 + 启动时 extension file | build 时从选定函数生成；列表固定 |
| 能否任意执行 MATLAB | 能，核心工具就是高权限执行入口 | 框架本身不提供通用 eval；只能调用开发者预先包装的函数 |
| 发现 | 每次连接 `tools/list`/`resources/list`；工具描述与 input schema | `tools/list` 或 MPS `/signature` + `/api/discovery` |
| 机器可读输出 | 少数核心工具有 `outputSchema`；Simulink 9 工具均未声明 | 用户函数有生成 input/output schema 与 structuredContent |
| 复合参数 | 本地 extension 只有标量；Simulink 用 JSON 字符串规避 | 原生数组、对象、struct，支持大型数据 URI 包装 |
| 会话状态 | 默认同一 MATLAB 会话，跨调用共享且会影响后续 | worker/会话不保证亲和；领域状态需外部化 |
| 写操作原子性 | 框架不提供；`model_edit` 明言遇错继续 | 每个函数调用是一个自主 MATLAB 执行，框架不提供业务事务 |
| 取消 | 工具没有中断接口；请求 context 是否终止 MATLAB 计算待实测 | 明确不停止已开始的执行 |
| 进度 | 未发现工具级 progress 通知；长仿真靠提高 timeout | 明确不发送任何 server-to-client notifications |
| 幂等/重试 | annotations 只是 hint；没有幂等键或去重 | 框架无通用幂等键；官方调用器不重试 tools/call |
| 错误 | MATLAB error → `isError`（v0.16+ 的 nodesktop）；交互/桌面另有提示语义 | JSON-RPC protocol error 与 `result.isError` 两种通道 |
| 动态更新 | 改 extension 后重启；工具集合按模式变化 | 重新 build/deploy；`listChanged=false` |
| 观测 | 本地 Server 日志与客户端往返 | MPS 指标、server log、trace context 字段；计数重启清零 |
| 资源 | 两个静态内置 Markdown；Skill 不属于 Resources | 构建时嵌入的只读 Resources + 可选 App HTML + 内置读取工具 |
| 协议版本面 | 按 SDK `v1.4.1` 推导以 `2025-06-18` 为默认最新 | 同时支持 `2025-06-18` 与 `2026-07-28` |

## 7. 产品能力目录应怎样建模

### 7.1 发现层：保存原始事实，不覆盖它

每次连接生成不可变的 `CapabilitySnapshot`：

- Server 身份：`serverInfo.name/title/version`、backend kind、transport、端点和配置摘要；
- 协议协商：请求 revision、响应 revision、客户端版本、日期；
- 环境：MATLAB release、installed products、MATLAB root、单/多会话模式、extension 路径与内容哈希；
- 原始 Tools：name、title、description、inputSchema、outputSchema（若存在）、annotations、是否随客户端能力变化；
- 原始 Resources：URI、MIME、size、title/description、是否客户端相关；
- 指纹：Server/extension/原始 schema 的 canonical hash；任何变化生成新 snapshot，不能原地改写历史。

本地 Server 的工具顺序、注释和 JSON 字符串编码可能随版本变化；MPS 的 Schema 随函数、MATLAB 版本、编码和 wrapper 变化。产品不能把当前 tag 的名称直接写成永不变化的全局 enum。

### 7.2 语义层：用产品能力解释原始工具

原始工具上增加独立、可版本化的 `CapabilityProfile`，至少记录：

- 规范化动作：Inspect Structure、Read Algorithm、Query Parameter、Resolve Variable、Apply Model Patch、Structural Check、Read Diagnostics、Run Simulation、Save Revision、Verify Tests 等；
- 输入输出映射与单位、相对路径/绝对路径规则、文件格式；
- 访问效果：进程生命周期、会话状态、模型内存、磁盘、网络、外部系统；
- 原子性、已知部分成功条件、前置后置条件、幂等/重试分类；
- 是否同步阻塞、推荐/最大超时、证据产物、结果判定器；
- MATLAB/toolbox/toolkit/backend/protocol 要求；
- annotation 原文与产品风险分类分开存，后者不得直接复制前者；
- 风险级别、审批策略、允许目录与可利用的受控高级调用参数。

`CapabilityProfile` 是基于实测与产品判断的元数据，不应在每次 `tools/list` 后从自然语言描述重新猜。发现原文，再匹配已知 profile；未知工具自动标 `unprofiled`，不得悄悄获得写权限。

### 7.3 首条模型迭代闭环的依赖等级

**可直接作为首版产品操作输入契约的候选（仍需运行回归）：**

- 环境：`detect_matlab_toolboxes`；
- 只读理解：`model_overview`、`model_read`、`model_query_params`、`model_resolve_params`；
- 结构验证：`model_check`、`model_read_diagnostics`、`model_scan`；
- 写入：`model_edit`，但产品必须先快照前后事实，并把部分成功纳入状态机。

这些工具的名称与输入字段在固定 tag 的 `tools.json` 中明确；输出仍是文本，schema 之外的业务语义需要解析器与金样测试。

**首版需要自建包装或受控代码执行的缺口：**

- 入模型/刷新与保存：`load_system`、`save_system`、工作区/数据字典准备；
- 仿真：按固定输入运行 `sim`，捕获仿真输出、信号、错误、图和产物路径；
- 差异、晋级、回滚：文件/语义比较、原子切换和验证证据；
- 测试判定：不能只看 `run_matlab_test_file`/`model_test` 的 MCP 成功，需稳定结构化断言。

首版最稳妥的方式是写少量产品拥有的 MATLAB wrapper，通过本地 extension file 暴露为受治理工具；若进入共享 MPS，则把同样的领域函数做成 typed archives。不要在产品协议里把任意 MATLAB 字符串当长期公共 API。

**只宜作为受控高级能力：**

- `evaluate_matlab_code`、`run_matlab_file`、`run_matlab_test_file`；
- `model_test` 的自动工件/覆盖率和可变输入；
- 隐藏多会话工具；
- 任何 unknown/unprofiled 工具；
- 可能接受 `file:` URL、读取任意路径或访问外部网络的 MPS wrapper。

### 7.4 结果模型

不要定义统一的 `ToolResult = success:bool`。产品至少需要区分：

1. Transport/Client Error：连接断开、超时、stdio 崩溃；
2. Protocol Error：方法、revision、参数不符合 JSON-RPC；
3. Tool Rejected：本地路径校验失败，或 MPS 输入 schema 拒绝；
4. Tool Execution Error：MATLAB 抛错、资源不存在、MPS `result.isError`；
5. Completed Observation：工具返回了可解析结果，可能包含 warnings、测试失败或业务不满足；
6. Accepted Evidence：结果满足验证规则，且绑定到完整修订、输入、环境和输出哈希。

从 5 到 6 是产品判定，不是 MCP 自动给出。

## 8. 必须实测的契约缺口

以下项目无法由固定 tag 静态材料可靠回答，应成为首版 PoC 的契约测试：

1. **实际协商版本**：分别用目标 Codex 版本和 MCP Inspector 连接本地 Server、MPS，记录 initialize/discover、headers、服务器/客户端版本。
2. **真实 `tools/list` 金样**：保存默认单会话、加载 Simulink extension、隐藏多会话、MPS 单/多工具四组 JSON；验证 annotations 与本地文档一致。
3. **部分成功后的事实**：让 `model_edit` 第一项成功、第二项非法；确认返回格式、模型内存实际改动、如何保存以及是否生成诊断。
4. **保存与仿真边界**：验证 `model_edit → save_system → close_system → reopen` 后语义保持；验证参数覆盖是否进入模型、工作区或仿真对象，而非误当成修订。
5. **测试结果语义**：构造至少一个通过、一个断言失败、一个 MATLAB error 的 `.m` 测试和 Gherkin 场景；确认分别落在什么 content、`isError` 与文本格式，`model_test` 创建/覆盖了哪些文件。
6. **取消与超时**：运行可控长循环或长仿真，在调用中途发 `notifications/cancelled` 或断连；在 MATLAB 侧确认是否 `Interrupt`、是否继续占 CPU、是否写完文件、重新连接后状态如何。MPS 文档已明确“不停止”，仍需量化后果。
7. **并发与顺序**：同一本地会话并发两个写调用；验证是否串行、交错、拒绝或出现会话状态污染。MPS 并发调用同一函数时，验证是否依赖 persistent/global/文件锁。
8. **输出稳定性**：对每个模型读取结果做两次不同 session、不同工作目录、不同模型规模的金样差异；特别是 `model_read_diagnostics` 的会话相关性、`model_scan` 的未保存状态和文本截断。
9. **产品依赖**：对每个 Simulink 工具确认最低 MATLAB Update、必需/可选 products，以及缺工具箱时的错误；尤其是 Stateflow lint、Simulink Test、Simulink Coverage。
10. **真实资源/通知**：抓取 `resources/list`、订阅请求、progress token 与 notifications；确认本地 SDK 是否自动发出任何产品可用的变更/进度信号。

## 9. 一手来源

- [L1] MathWorks，[MATLAB MCP Server v0.17.0 README](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/README.md)。
- [L2] MathWorks，[核心工具与 Resource 注册](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/internal/adaptors/mcp/server/configurator/configurator.go)、[eval](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/internal/adaptors/mcp/tools/singlesession/evalmatlabcode/definition.go)、[check](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/internal/adaptors/mcp/tools/singlesession/checkmatlabcode/definition.go)、[toolbox detect](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/internal/adaptors/mcp/tools/singlesession/detectmatlabtoolboxes/definition.go)、[run file](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/internal/adaptors/mcp/tools/singlesession/runmatlabfile/definition.go)、[run test](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/internal/adaptors/mcp/tools/singlesession/runmatlabtestfile/definition.go)。
- [L3] MathWorks，[Use Custom Tools with the MATLAB MCP Server](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/guides/custom-tools.md)、[custom tool handler](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/internal/adaptors/mcp/tools/singlesession/custom/tool.go)、[schema validator](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/internal/adaptors/mcp/tools/singlesession/custom/loader/validator/validator.go)。
- [L4] MathWorks，[annotations factory](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/internal/adaptors/mcp/tools/annotations/annotations.go)、[MCP 2025-06-18 Tools](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)。
- [L5] MathWorks，[stdio Server 装配](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/internal/adaptors/mcp/server/server.go)、[SDK Server 初始化与 Roots 处理](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/internal/adaptors/mcp/server/sdk/sdk.go)。
- [L6] MathWorks，[隐藏会话模式和配置](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/internal/adaptors/application/config/config.go)、[参数默认值](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/internal/adaptors/application/parameter/defaultparameters/defaultparameters.go)、[多会话工具](https://github.com/matlab/matlab-mcp-server/tree/v0.17.0/internal/adaptors/mcp/tools/multisession)。
- [L7] MathWorks，[本地路径校验实现](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/internal/adaptors/matlab/pathvalidator/pathvalidator.go)。
- [L8] MathWorks，[MATLAB MCP Server go.mod](https://github.com/matlab/matlab-mcp-server/blob/v0.17.0/go.mod)。
- [L9] MathWorks，[MATLAB MCP Server Releases](https://github.com/matlab/matlab-mcp-server/releases)，尤其是 v0.3、v0.4、v0.6、v0.7、v0.8、v0.10、v0.15、v0.16。
- [L10] MathWorks，[内置 Resources](https://github.com/matlab/matlab-mcp-server/tree/v0.17.0/internal/adaptors/mcp/resources)。
- [SDK1] Model Context Protocol，[Go SDK v1.4.1 protocol negotiation](https://github.com/modelcontextprotocol/go-sdk/blob/v1.4.1/mcp/shared.go)、[server initialize](https://github.com/modelcontextprotocol/go-sdk/blob/v1.4.1/mcp/server.go)。
- [S1] MathWorks，[Simulink Agentic Toolkit README](https://github.com/matlab/simulink-agentic-toolkit/blob/SATK-2026.12.c/README.md)、[manifest](https://github.com/matlab/simulink-agentic-toolkit/blob/SATK-2026.12.c/manifest.yaml)。
- [S2] MathWorks，[Simulink tools.json](https://github.com/matlab/simulink-agentic-toolkit/blob/SATK-2026.12.c/tools/tools.json)、[registry.json](https://github.com/matlab/simulink-agentic-toolkit/blob/SATK-2026.12.c/tools/registry.json)。
- [S3] MathWorks，[Simulink Agentic Toolkit skills catalog](https://github.com/matlab/simulink-agentic-toolkit/tree/SATK-2026.12.c/skills-catalog)。
- [S9] MathWorks，[Manual Coding Agent Setup](https://github.com/matlab/simulink-agentic-toolkit/blob/SATK-2026.12.c/Manual-Coding-Agent-Setup.md)。
- [P0] MathWorks，[MPS MCP Framework v1.7.1 README](https://github.com/matlab/mcp-framework-matlab-production-server/blob/v1.7.1/README.md)。
- [P1] MathWorks，[Protocol Conformance](https://github.com/matlab/mcp-framework-matlab-production-server/blob/v1.7.1/docs/concepts/protocol-conformance.md)。
- [P2] MathWorks，[Building MCP Tools](https://github.com/matlab/mcp-framework-matlab-production-server/blob/v1.7.1/docs/guides/building-tools.md)。
- [P3] MathWorks，[Schemas](https://github.com/matlab/mcp-framework-matlab-production-server/blob/v1.7.1/docs/concepts/schemas.md)。
- [P4] MathWorks，[MCP Resources](https://github.com/matlab/mcp-framework-matlab-production-server/blob/v1.7.1/docs/guides/resources.md)、[read_mcp_resource.m](https://github.com/matlab/mcp-framework-matlab-production-server/blob/v1.7.1/server/tools/read_mcp_resource.m)。
- [P5] MathWorks，[Server Metrics](https://github.com/matlab/mcp-framework-matlab-production-server/blob/v1.7.1/docs/guides/server-metrics.md)。
- [P6] MathWorks，[MCP Apps](https://github.com/matlab/mcp-framework-matlab-production-server/blob/v1.7.1/docs/guides/mcp-apps.md)。
- [P7] MathWorks，[Discovery](https://github.com/matlab/mcp-framework-matlab-production-server/blob/v1.7.1/docs/concepts/discovery.md)。
- [P8] MathWorks，[Release Notes v1.7.1 及历史](https://github.com/matlab/mcp-framework-matlab-production-server/blob/v1.7.1/ReleaseNotes.md)。
- [P9] MathWorks，[v1.7.1 可见框架源码](https://github.com/matlab/mcp-framework-matlab-production-server/tree/v1.7.1/%2Bprodserver/%2Bmcp)。
- [P10] MathWorks，[MPS MCP Framework Security](https://github.com/matlab/mcp-framework-matlab-production-server/blob/v1.7.1/docs/concepts/security.md)。

以上 URL 均在 2026-12-22 作为固定 tag 或对应 release 来源核验。
