# 03 · L2 三关验证报告

日期：2026-11-01 ｜ 结论：**三关全绿 ✅**（C 关为 2026-11-01 充值 50 元后重跑通过）

## L2-A 单元级：23/23

- 测试流 `L2Test205580001`（48 节点 / 15 用例 / 23 断言），生成器 `build-l2-test-20558.py`，驱动 `run-l2a-20558.py`，结果 `l2a-result.json`
- 覆盖三个逻辑单元（模板无 Code 节点，逻辑全在表达式）：
  - **Prepare article**：urlKey 剥离 query/hash；description/page_age 缺失 `?? ''` 兜底
  - **过滤阈值**：0.79/0.80、1.29/1.30 边界；answers 整体缺失、score 缺失——`?.`/`??` 可选链在 2.33.3 表达式中工作正常
  - **Format IIFE**：`**`→`*`、标题降级、`[[1,2]]`→`<url|[i]>` 链接、越界引用丢弃、单复数 meta
- 产出坑 #1、#2

## L2-B mock 全链：S1 10/10 + S2 去重通过

- 测试流 `L2Mock205580001`（15 节点，模板全节点全连线保留；You.com/Jev/research/Slack 四外部件换 mock），生成器 `build-l2-mock-20558.py`，结果 `l2b-result.json`
- S1：2 主题 × 5 篇（常青 tracker、列表文、题外话、低分观点、同 URL 镜像）→ 精确过滤，A 组 3 篇 / B 组 2 篇，引用链接全对，被滤 URL 零残留
- S2：二次执行 → removeDuplicates 跨执行记忆全滤，下游零产出
- 产出坑 #3、#4、#5

## L2-C 免费真跑：全绿

- 测试流 `L2Cstm20558001`（16 节点）：HN Algolia 换 You.com、DeepSeek 换 Jev+Research、飞书群换 Slack；生成器 `build-l2c-20558.py`，驱动 `run-l2c-20558.py`（含去重历史预清），结果 `l2c-result.json`
- 真跑记录：HN 真搜 12 篇 → DeepSeek 真评 12 篇（1 篇 0.85/0.9/2 过阈值：Mistral 4 发布，Reuters 源）→ DeepSeek 写真晨报 → **飞书群推送 code 0**
- 推送成品实测：`*AI model releases: morning brief*` + `_1 new article since yesterday_` + 带 `<url|[1]>` 引用的 bullet
- 产出坑 #6、#7、#8
- 首跑曾遇 DeepSeek 402（账户 -0.02），充值 50 后一把过——「判失败先查余额」由此而来

## 成本

真跑一次：HN Algolia 0 元 + DeepSeek 12 次判分 + 1 次写晨报 ≈ 不到 0.01 元。官方宣称 $0.01~0.04/天，免费替身链更便宜。