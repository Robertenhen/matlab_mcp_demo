# 本地模型工作台的 API 与后台任务传输

> 调研日期：2026-12-23（Asia/Shanghai）  
> 范围：FastAPI 与 React 组成的单用户本机工作台，重点比较长任务状态、刷新恢复、只读数据刷新、连接恢复和服务重启后的行为。  
> 方法：只使用 FastAPI、Starlette、React 和 MDN Web 平台文档。本文没有实现或压测工作台。

## 1. 结论

首版采用 **持久业务状态加 HTTP 轮询**。

1. FastAPI 的 `BackgroundTasks` 可以在响应发送后启动工作，但它属于当前应用进程，不是持久任务系统。进程退出、机器重启或部署替换后，官方文档没有承诺任务会继续或自动恢复。[F1][F2]
2. 产品状态中的任务记录必须成为唯一事实。浏览器通过普通 GET 请求读取任务记录。连接状态只能说明浏览器能否联系服务，不能证明 MATLAB 正在运行、任务已失败或修订已回滚。
3. Server-Sent Events 适合单向推送低频状态变化，浏览器 `EventSource` 默认会在连接断开后重连。它可以在后续作为降低轮询延迟的优化，但不能代替持久状态和重新读取完整快照。[M1][M2]
4. WebSocket 是全双工连接。当前工作台通过普通 HTTP 命令写入、只需要读取任务状态，因此首版没有必须使用 WebSocket 的双向需求。浏览器还要求应用自己处理断线后的重连与状态重建。[M3][M4]
5. 后续若加入 SSE，只把它当作“可能已经变化”的通知。每次建立或恢复连接后先重新读取任务和产品快照，再处理增量通知。服务重启后不假设旧连接能补发遗漏事件。

这个结论不要求引入 Redis、RabbitMQ 或 Celery。首版只有一个本机用户和一个 Python 服务进程。需要补的是持久任务记录、单进程后台执行、启动时核对中断任务，以及可重试的命令编号。

## 2. FastAPI BackgroundTasks 能保证什么

FastAPI 把后台任务定义为“响应返回后运行”的函数，并给出慢处理场景的示例：先返回 HTTP 202，再在后台处理。`async def` 和普通 `def` 都可作为任务函数，框架会按函数形态处理。[F1]

Starlette 是 FastAPI 后台任务实现的上游。它的文档把后台任务称为 **in-process background tasks**，任务附着在响应上，并在响应发送后运行。多个任务按顺序执行；一个任务抛出异常后，后面的任务不会获得执行机会。[F2]

由此能直接确认三点。

- 任务运行与 FastAPI 服务进程绑定。
- 返回 202 只表示服务接受了这次 HTTP 请求，不表示任务已经写入持久存储，也不表示任务在进程退出后还能继续。
- 任务函数抛错会中止同一响应上后续已排队的任务。每个长任务应独立封装并自行记录终态。

FastAPI 对重型后台计算给出明确取舍。任务若不需要与应用共享内存或变量，可以将工作移到 Celery 等独立系统，代价是增加任务队列和消息中间件。若任务需要访问同一进程中的对象，或只是小型后台工作，可以直接使用 `BackgroundTasks`。[F1]

本地模型工作台属于第二种情况，但有额外要求。验证需要访问当前 `ProductService`、选定后端和本地状态目录，因此首版可以保留单进程工作器。这个选择只有在任务开始时先持久化记录，且服务重启后能辨认未完成任务，才适合跨刷新和服务重启的使用场景。

## 3. 对现有产品代码的影响

当前 `ProductService.verify(revision_id, request_id)` 在调用后端前没有把“排队”或“运行中”的独立任务写入状态。它只在验证结束后保存 `VerificationEvidence`，并以此前用过的 `request_id` 提供重试幂等。[P1]

因此，直接在一个 FastAPI 路由里调用 `BackgroundTasks.add_task(service.verify, ...)` 仍不足以恢复页面。

- 后台任务已经启动但尚未结束时，刷新页面重新读取状态只能看到旧证据，无法知道任务正在运行。
- 服务进程在 MATLAB 运行期间退出时，状态中没有可识别的运行中记录，界面无法区分“从未开始”和“被中断”。
- 浏览器断线不表示后台函数被取消，但页面重新连接后也不能仅凭连接恢复判断任务仍由原进程执行。
- 修改应用同样先有 `approved` 记录，完成前没有独立 `running` 状态。长调用期间，另一入口可能无法从状态判断它是否正在执行。[P1]

实现首版 UI 前，应新增产品或服务层的持久任务记录。记录至少包含任务编号、命令编号、项目与修订、动作类型、`queued`、`running`、`succeeded`、`failed` 或 `interrupted` 状态、起止时间、结果引用和错误摘要。它描述的是产品接受的业务工作，不等同于一条 WebSocket 或 SSE 连接。

后台工作器启动任务前先把记录写成 `running`。任务成功或失败后在同一状态库中写终态。服务启动时扫描仍标为 `running` 的任务，但当前进程不拥有它们的执行句柄，应将其标为 `interrupted`，再由用户或自动恢复流程使用相同命令编号重试。不能因为浏览器重新连上，就把旧任务记录直接改回 `running`。

## 4. 三种传输的行为

### 4.1 普通 HTTP 轮询

轮询由浏览器按间隔发出普通 HTTP 请求。首版需要读取两类数据。

- 当前项目和修订快照，用于页面初次打开、切换项目和手动刷新。
- 活动任务记录，用于获取排队、运行和终态。

轮询的优势是每个请求都重新读取业务事实。页面刷新、浏览器进程重启或服务进程重启后，下一次请求直接读取持久状态，不需要恢复一条旧的事件流。请求容易通过 FastAPI 的 HTTP 测试客户端检查，也容易观察服务端日志和失败状态。[F4]

代价是状态变化到界面可见之间存在轮询间隔，空闲时也会发出周期请求。本地单用户场景可以用两档策略控制成本。

- 页面可见且存在活动任务时，每 1 到 2 秒读取任务记录。
- 页面不可见或没有活动任务时停止高频轮询。用户返回页面时立即读取完整状态。

React 官方文档提醒，Effect 建立的订阅或连接必须在 cleanup 中取消，否则开发模式的额外 setup、cleanup、setup 检查会暴露重复连接问题。读取请求也应在 cleanup 中中止或忽略过期结果。[R1]

轮询适合作为首个实现，还因为它不需要假设浏览器连接对象能够代表服务端任务生命周期。请求超时只说明这一次读取失败，任务记录仍是原状态。

### 4.2 Server-Sent Events

Server-Sent Events 是服务端到浏览器的单向文本流。服务端使用 `text/event-stream`，每条消息由 `event`、`data`、`id` 和 `retry` 等字段组成。浏览器通过 `EventSource` 读取。[M1]

浏览器默认会在连接关闭后重试。`retry` 可以指定毫秒级等待，`id` 可以记录最后事件编号，`EventSource.close()` 明确终止连接。连接错误会触发 `error` 事件。[M1][M2]

这些能力适合提示任务状态可能有变化，但不提供完整业务恢复。

- 自动重连恢复的是传输连接，不保证服务端还保有旧进程中的内存事件。
- 事件编号可以协助应用实现续传，但服务端仍要保存事件、验证编号并补发遗漏内容。
- 频繁重连会产生新的请求。MDN 记录 HTTP/1.1 下同一浏览器对同一域名的连接数量有限制，多标签页场景会受影响；HTTP/2 使用协商的并发流。[M1]
- FastAPI 文档提供 `StreamingResponse` 接收异步或普通生成器。对于无限流，生成器需要让出事件循环，使取消能够生效。[F3]
- FastAPI 官方响应文档没有提供一个完整的业务级 EventSource 协议层。SSE 消息编码、心跳、事件编号、补发和关闭仍由应用实现。

本机单用户、通常只开一个标签页时，连接数量不是主要问题。更关键的是事件流不能成为事实来源。首次建立连接、每次自动重连和浏览器从后台恢复时，都应先 GET 当前任务与项目快照，再接收后续变化。

### 4.3 WebSocket

WebSocket 建立浏览器与服务之间的双向交互连接。它适合双方持续互发消息的交互，而工作台目前的写操作是离散命令，读取主要是服务端到浏览器的状态变化。[M3]

MDN 文档说明，连接断开时浏览器触发 `close` 事件，客户端负责清理资源。示例没有把断线后的业务恢复留给浏览器自动完成。连接还可能影响页面进入 bfcache，因此应在页面结束时显式关闭。[M4]

FastAPI 支持 WebSocket 路由，并在读取关闭连接时抛出 `WebSocketDisconnect`。官方示例也强调，连接列表存在应用内存中时只对当前进程有效；多进程或更持久的事件分发需要额外系统。[F5]

Starlette 测试客户端提供 `websocket_connect` 和收发消息接口。[F4] 这能测试路由行为，但不能证明浏览器返回、网络断开、服务重启或 bfcache 下的业务恢复。

因此，WebSocket 对当前需求增加双向协议、心跳、重连、消息排序和内存广播的维护，却不替代持久任务记录。除非以后出现持续双向交互，例如实时协作或由客户端持续发送控制指令，否则没有采用理由。

## 5. 对比

| 维度 | HTTP 轮询 | Server-Sent Events | WebSocket |
|---|---|---|---|
| 主要方向 | 浏览器按需发起 GET | 服务端向浏览器推送 | 双方持续收发 |
| 当前工作台适配 | 直接读取持久状态 | 可作为状态变化提示 | 超过当前单向观察需求 |
| 浏览器断线恢复 | 下一次请求重新读取 | `EventSource` 默认重连 | 应用监听 `close` 并自行重建 |
| 刷新页面 | 重新 GET 快照和任务 | 重新建立流并 GET 快照 | 重新握手并重建状态 |
| 服务进程重启 | 新进程从持久状态回答 | 连接断开并重连，旧内存事件不存在 | 连接关闭，旧广播状态不存在 |
| 业务事实来源 | 持久任务与产品状态 | 仍必须是持久状态 | 仍必须是持久状态 |
| 代理与中间层 | 普通 HTTP 最简单 | 普通 HTTP 长响应，需处理缓冲和保活 | 需要支持 Upgrade 与长连接 |
| 自动测试 | HTTP 测试最直接 | 需要验证流、重连与取消 | Starlette 可测路由，仍需真实连接测试 |
| 首版结论 | 采用 | 后续可选优化 | 不采用 |

## 6. UI 能从连接状态推断什么

| 观察到的情况 | 能确认 | 不能推断 |
|---|---|---|
| 一次 GET 成功 | 读取到该时刻的持久状态 | MATLAB 一定健康或下一次操作一定成功 |
| 一次 GET 超时 | 浏览器这一请求未得到结果 | 后台任务失败、MATLAB 已停止或修改已回滚 |
| 返回 HTTP 202 | 服务接受了请求 | 任务已持久化，或服务重启后还能运行 |
| SSE 建立或重连 | 浏览器重新收到服务端事件 | 原任务仍由同一进程执行 |
| SSE 长时间无事件 | 没有收到新消息 | 任务没有进展 |
| WebSocket 处于 `open` | 连接仍可收发 | 任务正在运行或验证结论有效 |
| WebSocket 关闭 | 该连接结束 | 任务已取消或修订状态已改变 |
| 刷新浏览器页面 | 页面重新加载 | 后台任务被取消 |
| 后台函数正在等待 MATLAB | 本机进程存在一个协程或线程 | 进程崩溃后工作仍会继续 |

界面应把连接问题显示为“无法确认最新状态”或“与服务连接中断”，不要直接把任务改成失败。重新连接后先读取完整状态，再由产品记录决定显示排队、运行、通过、失败还是中断。

## 7. 推荐落地顺序

1. 在产品领域增加持久任务记录和明确的合法状态转换。命令编号用于阻止同一请求被重复接受，连接编号只用于诊断。
2. 实现 FastAPI 后台工作器。路由把任务持久化后返回任务引用，再由进程内工作器执行 `ProductService` 调用。服务启动时核对遗留的 `running` 记录并标为 `interrupted`。
3. React 首屏 GET 项目和修订快照。只要选中项目存在活动任务，就按短间隔 GET 任务记录；终态到达后停止高频轮询。页面恢复可见时立即读取一次。
4. 每次命令仍由普通 HTTP 写入。界面按返回的任务或修订编号重新读取事实，不从本地乐观状态推断任务成功。
5. 只有在本地轮询延迟确实影响使用时，再增加 SSE 通知。SSE 只发送“任务编号已变化”，浏览器收到后仍 GET 任务记录。这样重连、漏事件和重复事件都不会改变业务结论。
6. WebSocket 不进入首版范围。若以后加入实时协作或持续交互控制，再单独评估双向连接与冲突解决。

## 8. 首版验收清单

- 启动验证后立即刷新页面，任务仍显示排队或运行，完成后无需保留原页面也能读到终态。
- 两个浏览器标签页读取同一任务，最终都收敛到同一持久状态。
- 服务在任务运行中退出并重新启动，遗留任务标为 `interrupted`，不会永远显示运行中。
- 使用同一命令编号重试被中断的任务，只产生一份业务结果。
- GET 超时或 SSE 断线时，任务状态不变，界面显示连接问题。
- 任务结束后高频轮询停止，页面恢复可见时执行一次刷新。
- React 开发模式重复执行 Effect 时，不产生多个轮询定时器或 SSE 连接。
- UI 测试覆盖任务记录的合法状态转换，以及浏览器根据持久记录渲染的结果，不根据 WebSocket 或 SSE 连接对象猜测业务状态。

## 9. 一手来源

- [F1] FastAPI，[Background Tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/)，源码版本：[background-tasks.md](https://github.com/fastapi/fastapi/blob/master/docs/en/docs/tutorial/background-tasks.md)。
- [F2] Starlette，[Background Tasks](https://starlette.dev/background/)，源码版本：[background.md](https://github.com/Kludex/starlette/blob/main/docs/background.md)。
- [F3] FastAPI，[Custom Response — StreamingResponse](https://fastapi.tiangolo.com/advanced/custom-response/#streamingresponse)，源码版本：[custom-response.md](https://github.com/fastapi/fastapi/blob/master/docs/en/docs/advanced/custom-response.md)。
- [F4] Starlette，[Test Client](https://starlette.dev/testclient/)，源码版本：[testclient.md](https://github.com/Kludex/starlette/blob/main/docs/testclient.md)。
- [F5] FastAPI，[WebSockets](https://fastapi.tiangolo.com/advanced/websockets/)，源码版本：[websockets.md](https://github.com/fastapi/fastapi/blob/master/docs/en/docs/advanced/websockets.md)。
- [M1] MDN，[Using server-sent events](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events)，源码：[using_server-sent_events](https://github.com/mdn/content/blob/main/files/en-us/web/api/server-sent_events/using_server-sent_events/index.md)。
- [M2] MDN，[EventSource](https://developer.mozilla.org/en-US/docs/Web/API/EventSource)，源码：[eventsource](https://github.com/mdn/content/blob/main/files/en-us/web/api/eventsource/index.md)。
- [M3] MDN，[The WebSocket API (WebSockets)](https://developer.mozilla.org/en-US/docs/Web/API/WebSockets_API)，源码：[websockets_api](https://github.com/mdn/content/blob/main/files/en-us/web/api/websockets_api/index.md)。
- [M4] MDN，[Writing WebSocket client applications](https://developer.mozilla.org/en-US/docs/Web/API/WebSockets_API/Writing_WebSocket_client_applications)，源码：[writing_websocket_client_applications](https://github.com/mdn/content/blob/main/files/en-us/web/api/websockets_api/writing_websocket_client_applications/index.md)。
- [R1] React，[Synchronizing with Effects](https://react.dev/learn/synchronizing-with-effects)，源码：[synchronizing-with-effects.md](https://github.com/reactjs/react.dev/blob/main/src/content/learn/synchronizing-with-effects.md)。
- [P1] 本项目，[ProductService](../../src/matlab_iteration/service.py) 与 [领域模型](../../src/matlab_iteration/domain.py)。该引用用于说明当前实现缺口，不是外部事实来源。
