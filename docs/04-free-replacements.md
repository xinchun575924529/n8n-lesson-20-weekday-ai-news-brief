# 04 · 免费替身链接入指南

## 总对照表

| 模板节点 | 付费原版 | 免费替身 | 本课状态 |
|----------|---------|---------|---------|
| You.com search（@youdotcom-oss 社区节点） | 付费 | HN Algolia HTTP（免 key） | ✅ 实测通畅 |
| Jev 三问评估（@typesafe-ai） | ~$0.00004/篇 | DeepSeek 三问 JSON | ✅ 实测 12/12 返回 |
| You.com research 写晨报 | 付费 | DeepSeek deepseek-chat | ✅ 实测产出合格晨报 |
| Slack 推送 | 免费需建 app | 飞书群 tenant token 推送 | ✅ 实测 code 0 |

## DeepSeek key 管理（工厂统一约定）

- 密钥不入库、不进工作流 JSON。运行时由 `build-l2c-20558.py` 从工厂 `state/deepseek-key.json` 读取：
  ```json
  {"apiKey": "sk-...", "source": "n8n cred 引用名"}
  ```
- 课程包内的 workflow JSON 中一律是 `sk-REDACTED` 占位符；重新生成后才会注入真实 key。
- 额度哨兵：DeepSeek 余额不足返回 402，且本工作流 onError 会静默兜底——**出问题时先查余额再查日志**。

## 飞书接入步骤

1. 开放平台创建自建应用，拿到 App ID / App Secret
2. 给应用开权限：`im:message`（发消息）、机器人能力
3. 把应用拉进目标群，拿到群 chat_id（或用 API 查）
4. 填入 `build-l2c-20558.py` 顶部三个占位符，重新生成 workflow

## HN Algolia 参数

```
GET https://hn.algolia.com/api/v1/search?query={{主题英文词}}&tags=story&hitsPerPage=10
```
- 免 key、无频率硬限制（礼貌使用即可）
- 返回 `hits[]`：`title / url / points / created_at / objectID`
- 无 url 的帖（Ask HN）用 `https://news.ycombinator.com/item?id={objectID}` 兜底