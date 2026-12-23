# 安全策略与审批矩阵

Label: wayfinder:grilling  
Type: grilling  
Status: open

## Question

首版对哪类能力自动允许、只提示、逐次审批或永久禁止？如何限制工作目录之外的读写、任意 Shell/网络访问、外部路径、凭据、日志泄密、提示注入和受控高级调用？审批权在产品、Codex 还是操作系统层，如何防止 Agent 自己伪造“已验证”或跳过策略？

## Comments

- 2026-12-22：由 Chart the map 创建。无未决阻塞；答题时同时遵循 `grilling` 与 `domain-modeling`。已确认本地官方 Server 继承用户权限，产品必须拥有自己的治理层。
