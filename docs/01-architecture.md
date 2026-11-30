# 01 · 架构拆解（免费替身链 16 节点版）

```
Every weekday at 8am (scheduleTrigger, 实例时区)
  └─ Config (Set): topics[3] / team / caresAbout / materialityThreshold 1.3
      └─ One item per topic (splitOut)
          └─ HN Algolia search (HTTP Request ×每主题, 免 key)
              └─ Expand hits (Code): 每主题取前 6 篇, 按 Config.topics 顺序对齐 topic
                  └─ Prepare article (Set): urlKey 剥离 query/hash、description ?? ''
                      └─ Skip articles already seen (removeDuplicates, 跨执行记忆)
                          └─ DeepSeek judge article (HTTP): 三问 JSON
                              └─ Wrap Jev answers (Code): 对齐 answers.xxx.noul/score, 兜底 0
                                  └─ Keep only material news (Filter): 0.8/0.8/1.3
                                      └─ Material article details (Set)
                                          └─ Group articles by topic (summarize)
                                              └─ DeepSeek write brief (HTTP): 带引用写晨报
                                                  └─ Wrap brief output (Code)
                                                      └─ Format Slack brief (Set, IIFE 拼接版)
                                                          └─ Feishu push (HTTP): tenant_token → 群消息
```

## 与官方模板的对应关系

| 官方节点 | 免费版替代 | 说明 |
|----------|-----------|------|
| You.com search（社区节点） | HN Algolia HTTP | `https://hn.algolia.com/api/v1/search?query=...&tags=story`，无需 key |
| Prepare article | 保留 | 教学点：urlKey 剥离 |
| removeDuplicates | 保留 | 教学点：跨执行记忆语义 |
| Jev 三问 | DeepSeek chat | prompt 复刻模板 questionsJson，要求输出 `{answers:{reports_new_development:{noul},about_topic:{noul},materiality:{score}}}` |
| You.com research | DeepSeek chat | 输入聚合后的文章列表，输出带 `[[1]]` 引用的 markdown 晨报 |
| Format Slack brief | 保留但改拼接 | 本机 2.33.3 不支持模板字面量，IIFE 内全部字符串拼接（坑 #2） |
| Post to Slack | 飞书 push | Code 取 tenant_access_token → 发 `im/v1/messages?receive_id_type=chat_id` |

## 关键数据流

- **topic 对齐**：HTTP 节点 includeInputData 不可靠（坑 #7），Expand hits 用 `$('Config').first().json.topics` 按下标对齐
- **判分兜底**：DeepSeek 返回缺字段时 Wrap 节点填 0，避免下游 Filter 崩
- **格式转换**：飞书消息体与 Slack mrkdwn 高度兼容，`*bold*`/`<url|[1]>` 直接可用