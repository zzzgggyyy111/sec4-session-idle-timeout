空闲超时按会话创建时间算，一直在用的用户到了两小时也被踢出去，真正的闲置会话却还留着：请把空闲判定改为依据最后一次服务端记录的活动时间，活动只能由服务端记录，超时判定必须包含端点，一旦判为超时必须立即失效，后台请求不得计入活动，批量校验时每个会话必须独立计算。持续活动的会话不应因为创建时间而被踢出，真正闲置的会话必须过期。

## 契约

- 空闲时间按最后一次活动计算。
- 活动只能由服务端记录，客户端上报不作为活动依据。
- 超时判定包含端点，到达边界即视为空闲。
- 判定超时后会话必须立即失效。
- 后台请求不计入活动。
- 批量校验时每个会话独立计算。

## 不变量

- 持续活动的会话不会因为创建时间而被踢出。
- 真正闲置的会话必然过期。

## 接口

- `parse_session(session)`：解析创建时间、最后活动时间、最后服务端活动时间。
- `touch(session, now, source)`：记录一次活动，返回更新后的会话。
- `check_idle(session, now, policy)`：判断会话是否空闲超时。
- `check_source(source, policy)`：判断活动来源是否允许。
- `expire(session, now, policy)`：对会话执行超时处理。
- `check_server_clock(session, now)`：判断服务端时间是否发生回退。
- `validate_policy(policy)`：返回策略问题列表。
- `idle_batch(sessions, now, policy)`：批量判断多个会话。

策略字段为 `idle_seconds`、`allow_client_activity`、`include_endpoint`。会话字段包含 `created_at`、`last_activity`、`last_server_activity` 与 `active`。

## 测试

在仓库根目录运行 pytest。

## 字段表

| 字段 | 取值 |
| --- | --- |
| 所属领域 | 安全 |
| 子方向 | 漏洞检测与攻防 |
| 任务类型 | Bugfix |
| 语言/框架 | Python 3, pytest |
| 环境可复现等级 | 无外部依赖 |

