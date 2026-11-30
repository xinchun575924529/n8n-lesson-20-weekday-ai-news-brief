# 练习

## 练习 1：跑通免费链（30 分钟）

按 `docs/04-free-replacements.md` 配好 DeepSeek key 和飞书应用，重新生成 `workflow-l2c-free.json`，导入 n8n 手动执行一次，确认群里收到晨报。记录：判分了几篇、过了几篇、晨报几条 bullet。

## 练习 2：去重语义实验（20 分钟）

1. 连跑两次主流程，观察第二次输出
2. 回答：为什么第二次「0 篇入报」？removeDuplicates 的记忆存在哪？
3. 跑 `workflow-l2c-free-clear.json` 后再跑主流程，验证恢复——理解坑 #4

## 练习 3：阈值调参（20 分钟）

把 Config 里 materialityThreshold 从 1.3 改成 1.0，重跑，对比入选文章数变化。再试试把 about_topic 阈值表达式从 0.8 改成 0.6，观察噪声变化。体会「阈值是产品决策」。

## 练习 4：加一个新闻源（进阶）

仿照 HN Algolia 节点，再加一个免费源（如 Reddit JSON、arXiv API），用 Merge 节点合并两个源的文章后再进 Prepare article。注意去重 urlKey 冲突（坑 #3 的管内去重自己实现一版）。

## 练习 5：坑点排雷问答

不看 `docs/02-pitfalls.md`，回答：
1. 为什么模板原样导入本机 2.33.3 会在 Format 节点报错？
2. HTTP 节点 includeInputData 开着为什么 topic 还是 null？
3. DeepSeek 返回 200 但晨报全是「0 分兜底」，最可能的原因和第一排查动作？
答完再对照坑 #2/#7/#8 自评。