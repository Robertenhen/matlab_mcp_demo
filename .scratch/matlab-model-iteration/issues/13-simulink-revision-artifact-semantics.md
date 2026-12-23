# Simulink 修订工件的保存、依赖与差异语义

Label: wayfinder:research  
Type: research  
Status: resolved

## Question

从 MathWorks 一手文档和官方 API 看，一个可复现的 Simulink 模型修订必须捕获哪些文件、模型依赖、数据字典、工作区或配置？Simulink 如何可靠地保存、重新加载、比较、回滚和检测并发修改？`.slx` 的二进制差异、模型比较、评审 XML、编译缓存、自动保存和文件锁各自能提供什么保证？

产物要给出修订清单、保存与晋级协议必须遵守的事实约束和仍需实验验证的假设，尤其区分“文件字节一致”“模型语义一致”“仿真结果一致”三件事。

## Comments

- 2026-12-22：由 Chart the map 创建。解题时先读取并遵循 `research` 技能；优先 MathWorks 官方文档、版本说明和可核验源码，不把社区经验当权威事实。

## Answer

决策事实基线见 [Simulink 模型修订工件、保存与差异语义](../../../docs/research/simulink-revision-artifact-semantics.md)。

结论：

- **模型修订**必须由产品版本库定义为不可变工件闭包，包含主/引用模型、库、数据字典、持久工作区源、可执行依赖、行为配置、工具环境、验证接口与每个文件的摘要；Simulink 的 Model version 只是会随保存递增的文件元数据，不能当修订身份。
- `dependencies.*`、`Simulink.findVars`、MATLAB Project 的 `listRequiredFiles`、`find_mdlrefs`/`libinfo` 可作为闭包证据，但必须组合使用，并通过干净会话重载发现动态或遗漏依赖。缺失文件/产品或未解析变量应阻止晋级。
- Simulink 文档提供同盘变更检测和默认保存报错，没有承诺跨文件原子保存、跨进程排他锁或网络文件系统 compare-and-swap；产品必须自己实现工作副本、写租约、预期基线校验和不可变提交。`mlAutoMerge` 只适合同 release、非重叠 subsystem 的后续优化。
- `.autosave`、`.original`、视图偏好、缓存与代码生成目录不能定义修订身份；验证运行应使用会话专属的空缓存。回滚应切换基线并重新物化旧修订，不能依赖比较工具的单项恢复操作。
- 字节校验、模型功能 checksum、模型比较、行为验证分别回答不同问题。产品必须同时保存四层证据；顶层模型比较不包含引用模型/库，默认过滤非功能变化，且可能按当前 release 重存输入。
- 旧式 `save_system(...,ExportToXML=true)` 已是不再支持的简单 XML 导出并将移除；`visdiff`/`xmlcomp.Edits` 属 release-specific MATLAB 对象。不要把 SLX 内部 XML或旧 XML 导出作为稳定修订格式。
- 推荐封存协议是：产品托管工作副本 → 保存/关闭 → 从磁盘重建依赖与变量清单 → 内容摘要封存 → 干净环境重载 → 验证通过后原子切换基线。保存成功本身绝不等于修订可晋级。

仍需真实 MATLAB 实验确认：单文件写入崩溃原子性、真实跨进程/共享盘锁行为、动态回调依赖覆盖、checksum 跨 release/编译模式稳定性、diff 对象跨版本解析、空缓存跨平台逐位复现性。
