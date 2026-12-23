# Simulink 模型修订工件、保存与差异语义

> 调研日期：2026-12-22（Asia/Shanghai）  
> 对应票据：[Simulink 修订工件的保存、依赖与差异语义](../../.scratch/matlab-model-iteration/issues/13-simulink-revision-artifact-semantics.md)  
> 范围：回答一个 Simulink **模型修订**必须捕获什么，以及 Simulink 对保存、重载、比较、回滚、并发修改、自动保存和缓存分别提供了什么保证。  
> 方法与限制：只使用 MathWorks 一手帮助文档和官方 API 说明；本次没有可执行 MATLAB 的授权环境，因此不把文档中未承诺的行为当成事实。最后一节单列必须通过实验确认的假设。

## 1. 决策摘要

一个可复现的 **模型修订**不能只是一张 `.slx` 或一个“模型版本号”。它必须是一个不可变工件包：

1. 主模型以及加载、编译或仿真时实际解析到的模型引用、子系统引用、库链接、数据字典、脚本、函数、S-Function/MEX 和外部输入；
2. 模型配置、变体选择、持久设计数据、验证配置和固定测试输入；
3. MATLAB 版本、产品/工具箱版本、平台及会影响构建的配置；
4. 每个工件的字节校验值，以及依赖清单、缺失依赖、解析来源和生成该清单的工具版本。

同时必须区分四种完全不同的“相同”：

| 判定层次 | 含义 | 能证明什么 | 不能证明什么 |
|---|---|---|---|
| 字节一致 | 修订包中每个文件的内容校验值相同 | 拿到了完全相同的文件字节，可用于审计和复现工件 | 外部未打包依赖、回调或运行环境相同 |
| 修订闭包一致 | 文件清单、数据字典、变量来源、工具箱与运行配置相同 | 运行所需的设计输入被明确固定 | 不同 MATLAB 平台或数值环境一定给出逐位相同的输出 |
| 结构/功能指纹一致 | Simulink 的模型构造指纹或比较报告显示没有受关注的模型变化 | 在相同编译语境下，模型结构和相关参数没有某类变化 | 完整的语义等价或仿真结果等价 |
| 行为一致 | 从封闭修订重新运行后，断言通过，日志信号在声明容差内一致 | 对指定输入、工具链和验收规则，模型行为满足要求 | 对所有输入、未来版本或不同平台都等价

因此，产品应同时保存文件字节摘要、依赖/环境清单、Simulink 比较摘要和**验证证据**；任何单个校验值都不能代替其余三层。

## 2. Simulink 修订中必须考虑什么

### 2.1 文件序列化不是稳定、语义化的存储 API

- 新模型默认保存为 `.slx`。它是符合 Open Packaging Conventions 的压缩包，模型信息以 UTF-8 XML 和其他国际格式保存；该格式支持增量加载与保存，只加载所需部分、只写回已修改部分。[S1]
- MathWorks 明确要求第三方版本控制把 `.slx` 当作二进制文件处理，否则文本假设可能破坏文件。SLX/MDL 内部内容格式也可能变化，操作模型数据应使用 `get_param`、`find_system`、`Simulink.MDLInfo` 等文档化 API。[S1]
- 同一个保存操作还写入审计和偏好数据：Simulink 会在模型中记录最后保存者、最后保存日期，并按保存次数更新 release-dependent 的模型版本；R2023b 起默认不压缩 SLX，不同压缩设置也会改变仓库体积和文件字节。[S5]
- 从 R2026b 起，窗口、缩放和滚动等视图状态默认写入用户偏好目录中的外部 JSON，而不是模型文件；只有 `SaveViewStateInModelFile="on"` 时才嵌入模型。这表明个性化视图应视为非功能性环境状态，不应作为模型语义版本的一部分。[S1]
- 模型可带 `PreLoadFcn`、`LoadFcn`、`PreSaveFcn`、`PostSaveFcn` 等回调。加载模型会执行 preload/load 回调，保存可执行前后回调；MathWorks 也警告不可信模型的自定义块和回调可能执行意外代码。[S2][S3][S4]

**结论：**修订的身份应由产品计算的内容地址决定，不能复用 Simulink 的“Model version”或最后一次保存时间。系统也不应解压并重写 `.slx` 内部 XML；应以 Simulink 的加载和保存结果为权威。模型保存可能触发回调，所以“保存”不只是写文件，也可有外部副作用。

### 2.2 持久数据不止模型文件

模型运行可能需要以下任一种数据边界：

- 每个模型有自己的模型工作区。其数据源可以是模型文件本身、单独的 MAT 文件、MATLAB 文件，或存于模型中的 MATLAB 初始化代码；MAT/文件源有显式的 reload 与 save-to-source 操作，初始化代码会被执行。[S12][S13]
- 关闭模型时，未保存的工作区数据会丢失。需要复用的数据应保存为 MAT 文件或以数据字典持久化。[S1]
- 数据字典是模型设计数据的持久仓库，可分为 Design Data、Architectural Data、Configurations、Embedded Coder Dictionary 和 Other Data。配置集合与变体配置也可存于字典，因此它可能同时决定行为和仿真配置，不只是“参数值表”。[S12]
- 自 R2026b 起 `.sldd` 可使用压缩二进制或未压缩 JSON，扩展名相同。JSON 更便于版本控制差异，但 MathWorks 明确警告在 Simulink 外直接改动 JSON 字典可能导致结构不一致和加载失败；也不建议使用普通文本 merge，而应配置 MATLAB 的 diff/merge 工具。[S12]
- `Simulink.findVars` 可以发现被模型、子系统和引用模型使用的变量，并把来源区分为 base workspace、model workspace、mask workspace、data dictionary 和自 R2024b 起的外部源；搜索整个引用层次需显式启用 `SearchReferencedModels`。`compiled` 返回最新结果但会编译，`cached` 更快但依赖上一次编译缓存。[S11]
- `Simulink.SimulationInput` 的块参数、变量、模型参数、初始状态、外部输入和前后仿真函数只在该次仿真中临时应用，结束后恢复；`Simulink.SimulationOutput` 汇总日志数据、模型配置、计时和错误/警告等元数据。[S25][S26]

**结论：**需要区分修订自带的“设计数据”和某次运行的“运行输入”。前者进入修订；运行覆盖项、测试数据集和随机种子等进入运行请求，并作为**验证证据**的被引用输入固定下来。临时 `SimulationInput` 不能冒充已保存的模型修改。

### 2.3 应通过官方依赖分析形成闭包，而不是猜测文件列表

MathWorks 的 Dependency Analyzer 可展示顶层模型引用的模型、子系统、库和数据字典文件，用于定位发布或纳入源码控制所需文件和产品。还可以从模型创建 MATLAB Project，作为打包和共享边界。[S10]

- `dependencies.fileDependencyAnalysis` 返回模型当前能解析到的全部已存在文件路径，也返回无法找到的引用；它还能分析带未保存修改的模型并生成 `.smf` manifest。旧式 `.smd` 用户依赖文件只能被读取，不能从 R2020b 起新建；要手动补充或排除依赖，文档建议创建 Project。[S7]
- `dependencies.toolboxDependencyAnalysis` 根据文件返回所需产品及安装目录。[S8]
- 对 MATLAB Project，`listRequiredFiles` 返回指定项目文件运行所需的项目文件；从 R2025a 起可选择是否分析被引用项目并更新依赖图。[S9]
- `find_mdlrefs` 遍历模型引用及其 Model block，`libinfo` 返回模型及其子系统、引用模型使用的库块、来源库、引用块和链接状态；`Simulink.MDLInfo` 可不加载模型而读取文件版本、描述和引用概要，但其用途是元数据查询，不是完整语义或运行闭包证明。[S14]

“文档化依赖分析 + 编译级变量解析 + Project 显式成员 + 干净环境重载”应组合使用。单靠一次静态扫描不足以保证回调、条件变体、运行时生成或外部服务带来的动态依赖，这类依赖必须靠后续隔离验证发现。

## 3. 保存、并发、自动恢复与差异的实际保证

### 3.1 保存、关闭与重新加载

- `load_system` 把模型载入内存并执行 preload/load 回调；不打开编辑器。`save_system` 返回保存后的文件路径，模型必须先打开或加载。[S2][S3]
- `bdIsDirty` / `Dirty` 表示未保存修改；`close_system(sys,0)` 可不保存关闭并卸载模型，`close_system(sys,1)` 则保存后关闭。[S2][S4]
- 保存带未保存引用的父模型时，默认会报错。只有显式启用 `SaveDirtyReferencedModels`，才按文档规则保存每一层直接引用的脏子模型；若子模型脏而中间父模型不脏，该分支不会被保存。[S2]
- `save_system` 的输出是文件名，不是“整个依赖树已经成为一个原子快照”的证明。

**结论：**产品需要把多文件保存封装在自己的事务中：先保存所有候选文件，再关闭、计算内容摘要、在隔离环境重载并验证，最后才提交不可变修订和切换基线。Simulink 没有在此文档范围内承诺跨多个文件或崩溃时刻的事务原子性。

### 3.2 并发修改检测强于“无锁”，但不是产品级互斥锁

Simulink 的 Model File Change Notification 可提醒模型自加载后已被另一个 MATLAB 会话、源码控制操作或其他用户改动。`save_system` 默认因此报错，除非指定 `OverwriteIfChangedOnDisk=true`；`slIsFileChangedOnDisk` 可程序化检查。[S5][S6]

这是有价值的乐观并发检查，但一手文档没有承诺：

- 两个独立进程对同一工作副本的排他写锁；
- 检查与最终替换之间的原子 compare-and-swap；
- 网络共享盘、符号链接或断电下的原子重命名保证；
- 跨产品版本、包含多个文件的修订级一致性。

MATLAB 的 `mlAutoMerge` 只能在相同 MATLAB release 下自动合并同一 SLX/MDL 中位于不同 subsystem、Stateflow chart 或 configuration set 的非重叠变更；不能合并由不同 release 创建的模型，其他冲突仍需人工三方合并。[S22][S23] 它适合作为冲突解决工具，不应成为产品允许并发直写同一修订的依据。

### 3.3 Autosave 是恢复辅助，不是产品持久化

Simulink 可在更新或仿真前，把备份写到同目录的 `MyModel.slx.autosave`。打开模型时若 autosave 更新，可恢复、忽略或删除；忽略后下次仍会提示，正常关闭已修改模型会删除 autosave。Parallel Computing Toolbox 中不执行 autosave；目录只读或 MATLAB 安装内模型也不会执行；发生 segmentation violation 后，Simulink 不会在事故后自动保存，且模型可能已损坏。[S6]

**结论：**`.autosave`、`.original` 和版本升级备份不能成为修订库的唯一副本，也不能直接晋级。产品必须在自己的暂存区先持久化候选修订，再交给 Simulink；应监控并排除这些恢复文件，避免将其混入内容摘要或源码控制。

### 3.4 缓存是生成的运行工件，必须与修订隔离

`Simulink.fileGenControl` 显示并设置会话级 `CacheFolder` 和 `CodeGenFolder`。`CacheFolder` 是仿真构建产物（包括 Simulink cache files）的根目录；修改缓存或代码生成目录会把该目录加入 MATLAB 搜索路径，并可能引发同名模型遮蔽冲突。[S24]

**结论：**验证运行应使用该次运行专属的干净缓存/代码生成目录，并与交互缓存隔离。缓存、编译产物和诊断日志不是源修订，不得用于定义模型身份；它们可作为运行证据的一部分引用。是否清空缓存会改变数值结果，当前文档没有承诺，必须实验。

### 3.5 比较报告适合评审，不等于完整语义等价

MATLAB Comparison Tool、`visdiff`、Simulink Three-Way Merge 和 `mlAutoMerge` 是官方模型差异/合并能力。[S17][S18][S22]

- 工具可以比较磁盘模型或同一文件的两个修订，并在编辑器中高亮变化；必要时会把旧模型按当前 release 另存为 SLX 后再比较。[S18]
- 一次比较只覆盖所选顶层模型，**不包含被引用模型或链接库的变化**。引用模型是否在 MATLAB path 上还会影响顶层接口缓存信息，从而给报告增加条目。[S18]
- 报告默认隐藏位置、默认块参数等非功能性变化；可显式关闭过滤显示全部差异。报告对象还会记录实际应用的过滤器。[S19][S20]
- 对比合并可移植或恢复单个参数、块、子系统，但并非所有参数都可合并；删除/插入子系统时要求整体操作，合并后还可能需在编辑器手动连线，且报告不会自动刷新这些后续编辑。[S21]

因此，对模型包的评审必须分别比较所有修订成员，并比较 manifest 的增删；不能只看顶层模型的一份比较报告就宣布两个修订等价。

### 3.6 “评审 XML”的边界

MathWorks 提供三种常被混称为 XML diff 的机制：

1. `save_system(...,ExportToXML=true)` 导出“简单 XML”，不改变内存模型、也不执行回调；但该选项已标注不再支持并将在未来 release 移除，且不能与其他 Name-Value 参数同用。[S2]
2. 在较新 release，`visdiff` 可不打开 UI 返回 comparison 对象，并可发布 HTML、PDF、PDF/A 或 Word；并非所有文件类型都支持对象返回，PDF/A 报告在 Linux 不支持。[S17]
3. 导出比较结果到工作区可得到比较对象；旧式 `slxmlcomp.compare` 返回 `xmlcomp.Edits`，其中 `Version` 被定义为 MathWorks release-specific 版本号，树节点和过滤器也属于 MATLAB 对象模型。[S20]

**结论：**不要把 SLX 内部 XML、已弃用的 `ExportToXML` 或某个 release 的 MATLAB diff 对象当作稳定、完整、可回写的修订格式。产品可以保存官方 HTML/PDF 报告作人工证据，并另行提取产品自有的稳定差异摘要；若使用 `visdiff` 对象或 `slxmlcomp`，必须按 MATLAB release 锁定解析器并做升级回归。

## 4. 四种校验值/比较方式不能互换

### 4.1 文件字节摘要

`Simulink.getFileChecksum` 对任意文件计算 MD5，并明确用它判断文件内容是否变化、组成审计轨迹；移动一个块会改变文件校验值，即使模型功能未变。[S15]

产品可用它做官方一致性检查，但不应把 MD5 当作抗碰撞的内容寻址安全边界。修订库可另外计算 SHA-256 等现代摘要；无论选何种算法，校验范围都必须覆盖完整修订闭环，而不是只看 `.slx`。

### 4.2 Simulink 模型功能/结构指纹

`Simulink.BlockDiagram.getChecksum` 返回 128 位 checksum 及影响它的内容/接口项目。它会按需编译模型，结果取决于模型是用于仿真、作为顶层生成代码还是作为引用模型生成代码，也可能因采用不同程序入口预编译而变化。[S16]

它能捕获会影响仿真的结构变化，如求解器类型、块与连线、非可调参数、端口、状态和初始状态；块位置、连线位置、注释和信号重命名等不改变该结构 checksum。[S16]

**边界：**这是构建/加速器复用语境下的功能指纹，不是形式化语义哈希，也不是跨 release、跨编译模式的通用身份。若产品记录它，必须同时记录 release、产品、模型用途、编译方式和输入数据状态。

### 4.3 结构差异报告

`visdiff` 展示块、参数和模型结构差异，能回答“哪里改了”；默认过滤、只比较顶层、可能先按当前 release 重存，使其不等于完整等价判定。[S17][S18][S19] 报告适合评审和解释修订，不能单独证明无回归。

### 4.4 行为验证

即使修订字节和结构指纹一致，也要在声明的 MATLAB/产品/平台/输入配置下执行。`Simulink.SimulationOutput` 集中保留日志和仿真元数据；Simulation Data Inspector 的 `compareSignals`/`compareRuns` 可按时间与幅值容差比较信号并给出 `WithinTolerance` 或 `OutOfTolerance` 等状态。[S26][S27]

行为一致性必须由测试断言和带声明的容差比较证明。当前一手材料没有承诺 Simulink 仿真跨平台、跨 release、并行调度或带随机源模型时逐位一致，因此这项保证只能通过产品自己的验证矩阵建立。

## 5. 对产品的强制设计含义

以下是依据上述事实推导出的工程约束，不是 MathWorks 对产品实现的直接规定。

### 5.1 修订 manifest 的最小内容

| 类别 | 必须记录 | 说明 |
|---|---|---|
| 身份 | revision schema、revision id、父修订、创建时间、创建者、工具版本 | 与 Simulink 内部 Model version 分离 |
| 模型闭包 | 顶层模型、引用模型、子系统引用、用户库、保护/发布模型、缺失依赖 | 来自依赖分析与 Project，而不是手写白名单 |
| 持久设计数据 | `.sldd`/引用字典、MAT/MATLAB 工作区源、模型内嵌工作区、外部数据源 | 记录变量解析来源与格式 |
| 可执行依赖 | `.m`/`.mlx`/`.p`、MEX/S-Function、回调、mask init、类/包及运行时外部服务声明 | 加载、编译或仿真可能执行代码；不可信来源必须隔离 |
| 行为配置 | 模型配置集合、配置引用、变体配置、求解器相关设置、声明的默认测试配置 | 配置在字典时尤其不能漏 |
| 工具环境 | MATLAB release/update、平台、产品/工具箱与版本、必要的 MATLAB 路径顺序 | 至少记录产品名；关键环境应固定补丁版本 |
| 验证接口 | 测试入口、固定输入/数据集引用、初值/工作点、容差、需记录信号、通过规则 | 每次 Run 还可固定更具体输入 |
| 工件内容 | 每个文件的逻辑路径、大小、内容摘要、源格式/版本 | 只计算封存后的字节 |
| 清单证据 | 依赖分析时间、查询参数、解析出的文件/产品/缺失项、Project 成员/引用 | 区分自动解析与人工显式加入 |
| 明确排除 | autosave、临时锁、运行日志、缓存、代码生成目录、个人视图偏好 | 运行日志/缓存可作为证据单独引用 |

凭据只保存引用，不把明文密钥写进模型包。外部网络服务若参与仿真，应把服务版本/响应摘要纳入运行证据，或由隔离环境提供固定替代。

### 5.2 封存和晋级协议

1. **先有工作副本。**从已知基线修订物化产品控制的工作目录，记录期望基线摘要；不要直接覆盖用户原件。
2. **限制加载信任。**来自不可信来源的模型加载和仿真可能执行回调/自定义块；在隔离 MATLAB 会话或 Sandbox 中进行，并显式登记允许的依赖与网络。[S3][S26]
3. **保存并关闭。**通过 MATLAB MCP 保存所需模型，处理引用模型保存错误；不要用 `OverwriteIfChangedOnDisk` 掩盖并发冲突。保存前后记录 dirty 状态和回调/外部文件变化。
4. **从磁盘重建清单。**调用依赖文件/产品分析、变量解析、引用/库查询和 Project Required Files；任何缺失依赖或无法解析变量都阻止晋级。将这些命令的参数和结果一起封存。
5. **封存不可变工件。**关闭后对 manifest 中全部文件计算摘要，写入产品自己的内容寻址存储；Simulink 返回的文件名、模型版本、时间戳都不是内容身份。
6. **隔离重载。**在干净 MATLAB 会话、干净 CacheFolder/CodeGenFolder、显式路径与固定产品版本下，从封存副本重新加载并解析模型；不要继承交互草稿、autosave 或缓存。
7. **验证后再晋级。**只有声明的模型检查/测试和**验证运行**通过，才把该修订选为基线。失败候选仍保留为不可变修订和证据，但不晋级。
8. **回滚是切换引用。**回滚应把基线指回旧修订，并从其封闭工件重新物化；不要依赖 Simulink 的撤销栈或手工差异合并实现事务回滚。

### 5.3 并发与恢复

- 产品必须在版本库/工作副本层实现独占写租约、期望基线 compare-and-swap 和崩溃恢复；Simulink 的 change notification 只是最后一道防线。
- 启用默认的 change-on-disk 报错路径；只有用户明确选择“覆盖外部变化”且产品已保存被覆盖版本的独立修订时，才可考虑显式覆盖。
- 同一模型的并发改动在首版应拒绝或排队。`mlAutoMerge` 只能作为后续“同 release、非重叠子系统”的优化，且合并后仍必须重新封存并完整验证。
- autosave 可以用于人工灾备，但不能代替版本库预写；产品应在任何可能长时间运行的 MATLAB 调用前先持久化草稿或意图记录。

## 6. 仍需实测的假设

1. `save_system` 对单个 SLX 是否采用同目录临时文件加原子替换、断电时可能留下哪些临时文件；官方本页没有作崩溃原子性承诺。
2. 两个 MATLAB 进程、不同用户或网络共享盘上写入同一模型时的实际锁行为、错误时机和最后写入风险。
3. 依赖分析对回调动态生成文件、条件变体、运行时下载、数据库/HTTP 输入、Java 类路径和用户路径顺序的覆盖程度。
4. `.sldd` JSON、配置引用和外部数据源在依赖分析、比较和 Model Reference 层次中的完整可达性。
5. `Simulink.BlockDiagram.getChecksum` 在不同 release、平台、正常/加速器模式及预编译入口下的稳定性边界。
6. `visdiff` 返回对象及 `xmlcomp.Edits` 跨 release 的序列化、过滤和可解析性；目前只能确认版本随 MathWorks release 变化。
7. 新会话 + 空缓存下，同一修订和输入在不同 Windows/Linux、MATLAB update、并发设置及随机种子下是否可逐位复现；若不要求逐位，应定义信号/测试容差。
8. `mlAutoMerge` 对引用模型、数据字典、回调和非重叠变更的边界，以及合并后是否需要全套重构和验证。
9. autosave 与产品托管工作副本同时存在时，恢复提示、清理和用户源目录同步的实际行为。

## 7. 结论

- **模型修订是一个带环境与验证规则的工件闭包，不是单一 SLX 文件或 Simulink Model version。**
- **保存成功不等于修订成功。**必须先保存并关闭、计算闭包、从磁盘重新加载，再完成行为验证，最后才晋级。
- **文件校验、功能指纹、结构 diff、行为比较分别回答不同问题。**产品应保存四层结果，禁止以其中任一层替代其余层。
- **Autosave 和比较合并都不能承担版本库事务。**产品需要自己的不可变存储、写租约、基线指针和基于物化的回滚。
- **最紧迫的实现前置是干净的封存/重开实验。**在上真实 MATLAB 环境前，不应把官方文档没有承诺的原子写、跨进程锁或逐位可复现性写成产品保证。

## 8. 一手来源

以下官方页面均于 2026-12-22 访问，页面显示为 MathWorks R2026b 文档；release-specific 行为应在目标 MATLAB 版本上复测。

- [S1] MathWorks，[Save Models](https://www.mathworks.com/help/simulink/ug/save-models.html)。
- [S2] MathWorks，[save_system](https://www.mathworks.com/help/simulink/slref/save_system.html)。
- [S3] MathWorks，[load_system](https://www.mathworks.com/help/simulink/slref/load_system.html)。
- [S4] MathWorks，[close_system](https://www.mathworks.com/help/simulink/slref/close_system.html)。
- [S5] MathWorks，[Manage Model Versions and Specify Model Properties](https://www.mathworks.com/help/simulink/ug/managing-model-versions.html)。
- [S6] MathWorks，[Simulink Settings](https://www.mathworks.com/help/simulink/slref/simulinksettings.html)。
- [S7] MathWorks，[dependencies.fileDependencyAnalysis](https://www.mathworks.com/help/simulink/slref/dependencies.filedependencyanalysis.html)。
- [S8] MathWorks，[dependencies.toolboxDependencyAnalysis](https://www.mathworks.com/help/simulink/slref/dependencies.toolboxdependencyanalysis.html)。
- [S9] MathWorks，[listRequiredFiles](https://www.mathworks.com/help/matlab/ref/matlab.project.project.listrequiredfiles.html)。
- [S10] MathWorks，[Analyze Model Dependencies](https://www.mathworks.com/help/simulink/ug/model-dependency-viewer.html)。
- [S11] MathWorks，[Simulink.findVars](https://www.mathworks.com/help/simulink/slref/simulink.findvars.html)。
- [S12] MathWorks，[What Is a Data Dictionary?](https://www.mathworks.com/help/simulink/ug/what-is-a-data-dictionary.html)。
- [S13] MathWorks，[Specify Source for Data in Model Workspace](https://www.mathworks.com/help/simulink/ug/specify-source-for-data-in-model-workspace.html)。
- [S14] MathWorks，[Simulink.MDLInfo](https://www.mathworks.com/help/simulink/slref/simulink.mdlinfo.html)、[find_mdlrefs](https://www.mathworks.com/help/simulink/slref/find_mdlrefs.html) 与 [libinfo](https://www.mathworks.com/help/simulink/slref/libinfo.html)。
- [S15] MathWorks，[Simulink.getFileChecksum](https://www.mathworks.com/help/simulink/slref/simulink.getfilechecksum.html)。
- [S16] MathWorks，[Simulink.BlockDiagram.getChecksum](https://www.mathworks.com/help/simulink/slref/simulink.blockdiagram.getchecksum.html)。
- [S17] MathWorks，[visdiff](https://www.mathworks.com/help/matlab/ref/visdiff.html)。
- [S18] MathWorks，[Review Changes in Simulink Models](https://www.mathworks.com/help/simulink/ug/compare-simulink-model-files.html)。
- [S19] MathWorks，[Understand Simulink Model Comparison Changes](https://www.mathworks.com/help/simulink/ug/understand-model-comparison-results.html)。
- [S20] MathWorks，[Export, Print, and Save Model Comparison Results](https://www.mathworks.com/help/simulink/ug/exporting-printing-and-saving-comparison-results.html)。
- [S21] MathWorks，[Port or Restore Model Changes in Comparison Report](https://www.mathworks.com/help/simulink/ug/merge-simulink-models-from-the-comparison-report.html)。
- [S22] MathWorks，[Customize External Source Control to Use MATLAB for Comparison and Merge](https://www.mathworks.com/help/simulink/ug/customize-external-source-control-to-use-matlab-for-comparison-and-merge.html)。
- [S23] MathWorks，[Automatically Merge Models Locally and in CI Pipeline](https://www.mathworks.com/help/simulink/ug/enable-matlab-automerge.html)。
- [S24] MathWorks，[Simulink.fileGenControl](https://www.mathworks.com/help/simulink/slref/simulink.filegencontrol.html)。
- [S25] MathWorks，[Simulink.SimulationInput](https://www.mathworks.com/help/simulink/slref/simulink.simulationinput.html)。
- [S26] MathWorks，[sim](https://www.mathworks.com/help/simulink/slref/sim.html) 与 [Simulink.SimulationOutput](https://www.mathworks.com/help/simulink/slref/simulink.simulationoutput.html)。
- [S27] MathWorks，[Simulink.sdi.compareSignals](https://www.mathworks.com/help/simulink/slref/simulink.sdi.comparesignals.html)。
