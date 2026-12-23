# MATLAB 官方 Docker 容器的免费激活方式调研

> 调研日期：2026-12-23（Asia/Shanghai）  
> 范围：官方 `mathworks/matlab` Docker 镜像、MATLAB Trial for Docker、MathWorks 教育或组织许可证、免费 MATLAB Online，以及这些方式是否适合本项目。  
> 证据口径：只使用 MathWorks 官方 Docker Hub、GitHub、产品与许可证资料。MathWorks 的多个试用与定价页面会对自动请求返回 403；本文不会把无法打开的页面内容补成确定事实。

## 1. 结论

1. **不存在匿名、无需 MathWorks 账号或组织许可证即可长期激活官方 MATLAB Docker 镜像的免费方式。** 镜像可以公开下载，但启动 MATLAB 仍要通过 Online License Manager 登录，或通过 Network License Manager 使用组织许可证。
2. **MathWorks 有官方 MATLAB Trial for Docker。** 官方镜像说明直接链接到该试用。它是临时评估渠道，不应当作可持续生产许可证。试用页面为定向注册页，本次自动访问返回 403；公开可核实资料没有写明其当前时长、地区资格和完整产品清单，因此不能确认是否包含 Simscape Fluids。
3. **如果用户属于学校或企业，最接近“个人不付费”的方式是组织已有许可证。** Concurrent、Network Named User 或组织的 Campus-Wide Network License Manager 可由管理员提供服务器地址，容器使用该地址签出许可证。费用由组织承担，用户通常需要管理员授权或许可证服务器地址。
4. **Individual、Home、Student 和 Online Campus-Wide 许可证不是匿名激活。** 容器端要求使用关联了有效许可证的 MathWorks 账号登录。
5. **MATLAB Online 的免费或受限访问不能等同于本地容器许可证。** 它是 MathWorks 托管的浏览器会话，不能给 `mathworks/matlab` 容器激活，也不能充当官方本地 MATLAB MCP Server 所需的本地 MATLAB 安装。
6. **没有找到第一方公开发放的 Cloud Center 通用免费额度可以替代上述许可证。** 是否存在定向促销或地区计划需登录 MathWorks 或联系销售确认。

## 2. 官方容器究竟要求什么

MathWorks 官方 Docker Hub 镜像说明写明：

- 镜像包含受 MathWorks Software License Agreement 约束的商业软件。
- 运行前必须配置许可证，并且许可证必须支持 cloud use。
- Individual 和 Campus-Wide 许可证已配置为可用于该容器；其他类型要联系许可证管理员。
- Online License Manager 要登录 MathWorks 账号；Network License Manager 要提供 `27000@server` 形式的许可证服务器地址。
- `-browser` 模式会打开 MathWorks 登录或 Network License Manager 配置页。[S1]

官方 `matlab-proxy` 许可说明进一步列出对应关系：[S2]

| 许可证 | 官方要求 |
|---|---|
| Individual、Home、Student | 用关联该许可证的 MathWorks 账号，经 Online License Manager 登录。 |
| Campus-Wide | 用关联校园许可证的 MathWorks 账号登录；也可由管理员配置组织网络许可服务器。 |
| Concurrent、Network Named User | 使用组织开展的 Network License Manager 地址；并发席位占用和 named user 选项由管理员控制。 |

因此，“免费”只可能来自以下两种含义之一：MathWorks 提供的**限时试用**，或学校、雇主已经购买的**组织许可证由组织付费**。不是软件变成免费，也不是匿名破解或许可证绕过。

## 3. MathWorks Trial for Docker

官方 `mathworks/matlab` 镜像说明在许可证章节明确写道：

> If you don't have a MATLAB license, you can get a trial license at MATLAB Trial for Docker.

原始链接是：[S1]

- <https://www.mathworks.com/campaigns/products/trials/targeted/dkr.html>

能确认的事实：

- MathWorks 官方为 Docker 用户提供了专门的试用入口。
- 该试用面向没有 MATLAB 许可证的评估者。
- 它位于 MathWorks 的 trials 路径下，属于限时评估，不是永久免费许可证。

本次无法从公开一手页面确认的内容：

- 2026-12-23 当天是否对当前地区和个人开放。
- 当前试用天数、续期可能和条款。
- 是否要求已有 MathWorks Account，还是允许新注册。
- 是否包含 Simulink、Simscape、Simscape Fluids，以及是否有产品数量或云端并发限制。
- 试用能否用于商业项目或部署给其他用户。

目标页面直接请求返回 403，官方登录与试用流程又位于需要账号的登录域，所以这些限制必须在实际注册页阅读并确认，不能沿用旧文章中的“30 天全产品”说法。

**对本项目的判断：** 可以尝试作为一次性 PoC 评估，但不能成为正式共享产品架构。即使试用包含 Simscape Fluids，也应预设到期后模型执行会停止。

## 4. 学校或公司的网络许可证

这是没有个人付费账号时最现实的正规路线。

### 4.1 Concurrent 或 Network Named User

官方 `matlab-proxy` 说明指出，Concurrent 和 Network Named User 使用组织 Network License Manager：[S2]

1. 联系学校的 IT、院系软件管理员或公司的许可证管理员。
2. 确认组织许可证覆盖容器使用，并允许运行 MATLAB、Simulink、Simscape、Simscape Fluids。
3. 管理员授予 Network Named User 使用权，或确认 Concurrent 席位可用。
4. 获取 `port@hostname`，例如 `27000@license.example.edu`。
5. 在 MATLAB Proxy 页面选择 **Network License Manager** 输入地址，或启动容器时设置 `MLM_LICENSE_FILE`。

示例命令：

```powershell
docker run --rm --shm-size=2g -p 127.0.0.1:8888:8888 `
  -e MLM_LICENSE_FILE=27000@license.example.edu `
  mathworks/matlab:r2025a -browser
```

MathWorks 官方 Dockerfile 仓库同样把 Network License Manager 或 `network.lic` 列为可重复构建的许可方式。[S3]

注意：

- 这通常不需要把个人 MathWorks 密码交给容器，但必须有组织发放的许可证权利。
- 每个并发实例可能占用一个席位；多人共享一个许可服务不是免费扩容。
- Network Named User 要求用户被管理员明确列入选项文件。官方资料不建议把通用 named user 共享给多人。[S2]
- 许可证服务器地址、VPN、防火墙和端口必须可达。不要把它写到公开仓库。

### 4.2 Campus-Wide Online Licensing

学校购买 Campus-Wide License 后，个人通常需要把学校许可证关联到自己的 MathWorks Account，然后用该账号登录容器。[S2]

因此，这条路可能对个人没有直接费用，但仍然需要：

- 学校 CTL、IT 或院系确认该许可证覆盖你和使用场景；
- 注册并关联 MathWorks Account；
- 产品或容器授权中包含所需工具箱。

## 5. MATLAB Online 与其他免费访问

MathWorks 官方入口确实引导用户登录 MATLAB Online、获取试用、查找校园或企业许可证。[S4] 但这不等于容器许可证：

- MATLAB Online 运行在 MathWorks 托管的浏览器环境中。
- 它不会激活本地 `mathworks/matlab` Docker 镜像。
- 它不提供本项目所需的本地 `matlab.exe`、Linux 原生 MATLAB 二进制或可附加到容器的许可证。
- 免费或受限访问的具体时长、存储和产品清单受账号、地区及活动影响。本次官方产品页返回 403，不能把旧资料中的固定额度当成 2026-12-23 的有效条款。

官方 MATLAB MCP Server 在安装说明中要求本机 MATLAB R2021a 或更高版本，并发布 Windows、Linux 与 macOS 原生服务端二进制。[S5] 浏览器里的 MATLAB Online 会话不能直接替代这种安装。

MATLAB Onramp、教程和免费课程也不需要被当成软件许可证。它们适合学习，不会激活 Docker 中的商业产品。

## 6. 方案对比

| 方式 | 直接费用 | MathWorks 账号 | 组织管理员 | 可激活官方容器 | 可接本地 MATLAB MCP Server | 实际边界 |
|---|---:|---|---|---|---|---|
| 匿名无账号 | 无 | 不需要 | 不需要 | 否 | 否 | 不存在官方路径。 |
| MATLAB Trial for Docker | 试用期免费 | 很可能需要注册；当前页受限未核实 | 不需要 | 试用期内可能 | 容器内需另装 MCP 服务端，当前条款未核实 | 定向、限时，不能作生产依赖。 |
| Individual、Home、Student | 个人购买 | 需要 | 不需要 | 是 | 是 | 不是免费，除非已有该许可证。 |
| Campus-Wide Online | 个人通常不另付 | 需要并关联学校许可证 | 学校授权 | 是 | 是 | 学校付费并管理授权范围。 |
| Concurrent 或 Network Named User | 个人通常不另付 | 容器可用 NLM 地址 | 需要 | 是 | 是 | 需要管理员、服务器可达和席位。 |
| MATLAB Online 免费或受限层 | 可能有免费额度 | 需要登录 | 取决于账号 | 否 | 否 | 托管浏览器会话，不是容器许可证。 |
| OpenModelica Docker | 软件免费 | 不需要 | 不需要 | 不适用 | 不能替代 MATLAB MCP | 真正无需 MathWorks 许可证，但需要改产品后端与模型格式。 |

## 7. 对当前项目的建议

当前用户没有 MathWorks Account，也没有已知的组织许可证。此时：

- 不应寻找或使用破解激活，既不可持续，也会破坏项目和模型的可信度。
- 第一步应联系学校或公司的软件许可证管理员，询问是否有 MATLAB Campus-Wide、Concurrent 或 Network Named User 许可，以及是否包含 Simulink、Simscape 和 Simscape Fluids。
- 如果管理员能提供 Network License Manager 地址，容器路线可以继续，用户不必购买个人许可证，也通常不必输入个人 MathWorks 密码。
- 如果没有组织许可证，可尝试官方 Trial for Docker，但把它标记为临时 PoC，不部署为长期服务。
- 如果两条路都没有，真实免费的长期方案只能改成 OpenModelica。它会更换执行后端和模型生态，不能继续宣称使用 MATLAB MCP。

## 8. 一手来源

- [S1] MathWorks，[MATLAB Docker Container 官方镜像说明](https://hub.docker.com/r/mathworks/matlab)。许可证章节、Online/Network License Manager 和 MATLAB Trial for Docker 链接。
- [S2] MathWorks，[MATLAB Licensing Information for MATLAB Proxy](https://github.com/mathworks/matlab-proxy/blob/main/MATLAB-Licensing-Info.md)。不同许可证在 MATLAB Proxy 或容器中的登录与 Network License Manager 用法。
- [S3] MathWorks，[MATLAB Dockerfile 官方仓库](https://github.com/mathworks-ref-arch/matlab-dockerfile)。自定义产品、Network License Manager、`network.lic` 与 batch token。
- [S4] MathWorks，[Get MATLAB 登录与获取入口](https://login.mathworks.com/embedded-login/landing.html)。校园和企业许可证、试用与 MATLAB Online 官方入口。
- [S5] MathWorks，[MATLAB MCP Server](https://github.com/matlab/matlab-mcp-server)。本机 MATLAB R2021a+ 要求、各平台原生二进制与安装方式。
- [S6] MathWorks，[MATLAB Trial for Docker](https://www.mathworks.com/campaigns/products/trials/targeted/dkr.html)。官方定向试用链接，本次自动访问返回 403，条款需在浏览器注册流程中核对。
- [S7] MathWorks，[MATLAB Online](https://www.mathworks.com/products/matlab-online.html)。官方产品页，本次自动访问返回 403；本文只用其产品定位说明其与本地容器许可证不同。
- [S8] MathWorks，[Administer Network Licenses](https://www.mathworks.com/help/install/administer-network-licenses.html)。组织网络许可证管理入口。

## 9. 调研限制

- 没有登录、注册或提交试用表单，因此没有替用户创建账号，也没有接受任何试用条款。
- 目标试用页、MATLAB Online 产品页和部分定价页对自动请求返回 403。报告明确标出了无法核对的期限、产品包含范围和资格，没有把搜索摘要或旧教程当作官方条款。
- 免费资格可能随地区、学校合同和 MathWorks 活动变化。实际使用前应在登录后的官方页面核对。
