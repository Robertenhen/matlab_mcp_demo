# Simulink 修订工件的保存、依赖与差异语义

Label: wayfinder:research  
Type: research  
Status: open

## Question

从 MathWorks 一手文档和官方 API 看，一个可复现的 Simulink 模型修订必须捕获哪些文件、模型依赖、数据字典、工作区或配置？Simulink 如何可靠地保存、重新加载、比较、回滚和检测并发修改？`.slx` 的二进制差异、模型比较、评审 XML、编译缓存、自动保存和文件锁各自能提供什么保证？

产物要给出修订清单、保存与晋级协议必须遵守的事实约束和仍需实验验证的假设，尤其区分“文件字节一致”“模型语义一致”“仿真结果一致”三件事。

## Comments

- 2026-12-22：由 Chart the map 创建。解题时先读取并遵循 `research` 技能；优先 MathWorks 官方文档、版本说明和可核验源码，不把社区经验当权威事实。
