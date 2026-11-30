# 02 · 8 个实锤坑（教案核心）

> 全部来自 L2 三关实测，每个坑都有复现条件和修复方案。

## 坑 1：Code 节点里模板字面量 `${...}` 被当 n8n 表达式

**现象**：把模板 Format 节点的 IIFE 原样塞进 Code 节点 jsCode，报 `Missing } in template expression`。
**原因**：n8n 在保存/解析 jsCode 时把 `${` 当作自己的表达式插值起始符。
**修复**：移植进 Code 节点的一切字符串一律用 `+` 拼接，禁用反引号模板字面量。

## 坑 2：n8n 2.33.3 表达式解析器不认 `{{ }}` 内嵌 `${}`

**现象**：官方模板 Format 节点里 `` `<${url}|[${i}]>` `` 在 Set 节点表达式中执行报 `NodeOperationError: invalid syntax`——**模板原样导入本机 2.33.3 会在 Format 节点直接崩**（新版 Cloud 无此问题）。
**修复**：改成 `'<' + url + '|[' + i + '>'` 字符串拼接。判断标准：Set 表达式里只出现 n8n 的 `{{ }}`，内部不再出现 JS 模板字面量。

## 坑 3：removeDuplicates 只管跨执行去重

**现象**：同一次执行里同 URL 的镜像文章照样通过去重节点（B 关 a5 镜像篇进了输出）。
**原因**：`removeItemsSeenInPreviousExecutions` 只对比历史执行见过的 key，同执行内不查。
**修复**：如果要管内去重，自己在前面加 Code 节点按 urlKey 去重；或接受语义——它是「防重复推送」不是「防重复抓取」。

## 坑 4：去重历史不随 import 覆盖清空

**现象**：重新导入同名工作流后，上次跑过的 URL 仍被过滤。
**修复**：复跑前把 removeDuplicates 节点操作切到 clearDeduplicationHistory 跑一次（本包附 `workflow-l2c-free-clear.json`），runner 已固化该步骤。

## 坑 5：runOnceForEachItem Code 节点返回形态

**现象**：返回数组报 `A 'json' property isn't an object`。
**规则**：每 item 模式必须 `return { json: {...} }`（单对象）；多 item 用 `return items.map(...)` 时模式必须是 runOnceForAllItems。

## 坑 6：免费英文新闻源在本机的可用性

**现象**：Google News RSS 本机被墙超时；Bing News RSS 返回 HTML 反爬页（RSS 解析器报 Invalid attribute name）。
**结论**：**HN Algolia API（免 key）是本机唯一通畅的英文科技新闻源**。代价是覆盖偏开发者圈，适合做 AI 技术晨报。

## 坑 7：HTTP 节点 includeInputData 不可靠

**现象**：search 节点设了 includeInputData，下游 topic 却变 null。
**修复**：Code 节点用 `$('Config').first().json.topics` 按输入顺序对齐 topic（splitOut 后顺序稳定，下标即主题序）。通用法则：httpRequest 全量替换 item 后，下游必须回捞上游字段。

## 坑 8：jsonBody 嵌套 `{{ }}` 静默失败 + 余额哨兵

**现象**：HTTP 节点 jsonBody 外层 `={{ }}` 里再嵌 `{{ }}` 占位符，执行不报错但请求体为空——DeepSeek 返回体没有 choices，评分全落兜底 0，整条链「假成功」。
**修复**：请求体一律用 JS 拼接构造（`JSON.stringify({...})`），不要用嵌套插值。
**哨兵**：首次 C 关失败就是 DeepSeek 402 余额不足（-0.02），且走了 onError 分支静默通过。**判 C 关失败第一件事：查余额**（platform.deepseek.com → 充值记录），第二件事：打印原始返回体。