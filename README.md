# Lesson 20: 工作日 AI 新闻晨报自动推送（免费替身链实测版）

> 基于 n8n 官方模板 [#20558](https://n8n.io/workflows/20558/)（Send weekday AI news briefs to Slack with You.com and TypeSafe Jev）

## 是什么?

一个 **定时新闻晨报工作流**：每个工作日早上 8 点，按配置的主题自动完成「搜新闻 → 去重 → AI 三问打分 → 阈值过滤 → 按主题聚合 → AI 写晨报 → 推送到群」全链路，产出带引用链接的简短晨报。

官方原版用 You.com（搜索 + research）+ TypeSafe Jev 打分 + Slack 推送。本课程包交付的是 **L2C 免费替身链实测版**：

| 模板节点 | 付费原版 | 本课免费替身（真跑验证 ✅） |
|----------|---------|---------------------------|
| You.com search | 付费 API | **HackerNews Algolia API**（免 key，本机唯一通畅英文新闻源） |
| Jev 三问评估 | 付费 | **DeepSeek** 一次调用输出三问 JSON |
| You.com research 写晨报 | 付费 | **DeepSeek** deepseek-chat 写带引用晨报 |
| Slack 推送 | 需建 app | **飞书群推送**（tenant token 直发） |

**教学卖点：一条「能 0 元跑起来」的定时情报流水线**，附带 8 个实锤坑（版本兼容、去重语义、表达式陷阱、余额哨兵），全是实测踩出来的。

## 课程包内容

| 文件 | 说明 |
|------|------|
| `workflow-l2c-free.json` | **主交付**：免费替身链工作流（HN Algolia + DeepSeek + 飞书推送，实测真跑通过） |
| `workflow-l2c-free-clear.json` | 同链路的「清去重历史」版本（复跑前必须先跑它一次，坑 #4） |
| `workflow-l2a-unit.json` | L2-A 单元测试流（48 节点 / 15 用例 / 23 断言） |
| `workflow-l2b-mock.json` | L2-B mock 全链流（15 节点，外部件全 mock） |
| `docs/00-overview.md` | 课程总览与适用人群 |
| `docs/01-architecture.md` | 逐节点架构拆解（16 节点免费版） |
| `docs/02-pitfalls.md` | **8 个实锤坑** + 修复方案（教案核心） |
| `docs/03-l2-verification.md` | L2 三关验证报告（A 23/23 + B 10/10+去重 + C 真跑全绿） |
| `docs/04-free-replacements.md` | 免费替身链对照与接入指南 |
| `exercises/exercise.md` | 4 个动手练习 |
| `scripts/` | L2 三关测试生成器、运行器与结果（可复跑） |

## 快速开始

1. 把官方模板研究一遍：https://n8n.io/workflows/20558/
2. 准备密钥：DeepSeek key 放到工厂 `state/deepseek-key.json`（`{"apiKey": "sk-..."}`），飞书自建应用 App ID / Secret / 目标群 chat_id 填入 `scripts/build-l2c-20558.py` 顶部占位符
3. 重新生成：`python scripts/build-l2c-20558.py` → 得到你自己的 `workflow-l2c-free.json`
4. 导入 n8n，先跑 clear 版清去重历史，再激活定时

> ⚠️ 本课程包不附带任何密钥；workflow JSON 中的凭证全部是 `sk-REDACTED` / `YOUR_FEISHU_*` 占位符。

## 8 个实锤坑（速览）

1. Code 节点里反引号模板字面量会被 n8n 当表达式 → 移植必须改字符串拼接
2. n8n 2.33.3 表达式解析器不认 `{{ }}` 内嵌 `${}` → Format 节点原样导入会崩，要用 `'<' + url + '|[' + i + '>'` 拼接
3. removeDuplicates 只管跨执行去重，同一次执行内的重复 URL 照样放行
4. 去重历史不随导入覆盖清空 → 复跑前必须先跑 clear 版
5. runOnceForEachItem 的 Code 节点必须返回单对象 `{json:...}`，返回数组报错
6. Google News RSS 本机被墙、Bing 返反爬 HTML → HN Algolia 是唯一通畅免费源
7. HTTP 节点 includeInputData 不可靠 → 用 `$('Config').first().json.topics` 按输入顺序对齐
8. jsonBody 外层 `={{ }}` 嵌套 `{{ }}` 占位符静默失败 → prompt 必须用 JS 拼接；判失败先查余额（402 会走 onError 静默过）

## 验证结论

L2 三关全绿：A 单元级 23/23、B mock 全链 S1 10/10 + S2 去重通过、C 免费真跑全绿（HN 真搜 12 篇 → DeepSeek 真评 → 真写晨报 → 飞书群推送 code 0）。详见 `docs/03-l2-verification.md`。