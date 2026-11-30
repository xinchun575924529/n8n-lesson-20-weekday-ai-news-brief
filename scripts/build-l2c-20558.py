# -*- coding: utf-8 -*-
# build-l2c-20558.py — L2-C free-tier real run for template 20558
# Replacements: You.com search -> Google News RSS (free); Jev -> DeepSeek (3-question JSON);
# You.com research -> DeepSeek brief writer; Slack -> Feishu group push (tenant token).
import json, os

BASE = os.path.dirname(__file__)
OUT = os.path.join(BASE, "wf-20558-l2c-real.json")
try:
    DS_KEY = json.load(open(os.path.join(BASE, "..", "..", "..", "state", "deepseek-key.json"), encoding="utf-8"))["apiKey"]
except Exception:
    DS_KEY = "sk-REDACTED"  # 本课程包不附带密钥：把你自己的 DeepSeek key 放到 factory/state/deepseek-key.json 后重新生成
FEISHU_APP_ID = "YOUR_FEISHU_APP_ID"  # 换成你自己的飞书自建应用 App ID
FEISHU_APP_SECRET = "YOUR_FEISHU_APP_SECRET"  # 换成你自己的 App Secret
FEISHU_CHAT = "YOUR_FEISHU_CHAT_ID"  # 换成目标飞书群 chat_id

def node(nid, name, ntype, pos, params, tv=1, extra=None):
    n = {"id": nid, "name": name, "type": ntype, "position": pos, "parameters": params, "typeVersion": tv}
    if extra: n.update(extra)
    return n

def code(nid, name, pos, js, mode="runOnceForEachItem"):
    return node(nid, name, "n8n-nodes-base.code", pos, {"jsCode": js, "mode": mode}, 2)

HITS_JS = r"""
// HN Algolia: expand hits -> one item per article, attach topic, limit 6 per topic
// NOTE: HTTP includeInputData unreliable here; align by input order with Config.topics
const topics = $('Config').first().json.topics;
const out = [];
let idx = 0;
for (const item of $input.all()) {
  const topic = topics[idx++] || item.json.topic;
  for (const h of (item.json.hits || []).slice(0, 6)) {
    out.push({ json: {
      topic,
      title: h.title || '',
      description: (h.title || '') + ' — HackerNews story, points: ' + (h.points || 0),
      link: h.url || ('https://news.ycombinator.com/item?id=' + h.objectID),
      pubDate: h.created_at || '',
    } });
  }
}
return out;
"""

WRAP_JEV_JS = r"""
const item = $json;
let ans = { reports_new_development: { noul: 0 }, about_topic: { noul: 0 }, materiality: { score: 0 } };
try {
  const raw = item.choices[0].message.content;
  const m = raw.match(/\{[\s\S]*\}/);
  const c = JSON.parse(m[0]);
  ans = {
    reports_new_development: { noul: Number(c.reports_new_development) || 0 },
    about_topic: { noul: Number(c.about_topic) || 0 },
    materiality: { score: Number(c.materiality) || 0 },
  };
} catch (e) {}
const src = $('Prepare article').item.json;
return { json: { topic: src.topic, title: src.title, url: src.url, answers: ans } };
"""

WRAP_BRIEF_JS = r"""
const g = $('Group articles by topic').item.json;
let content = '';
try { content = $json.choices[0].message.content; } catch (e) {}
const sources = g.appended_url.map(u => ({ url: u }));
return { json: { output: { content, sources } } };
"""

FEISHU_JS = (r"""
const tok = await this.helpers.httpRequest({ method: 'POST',
  url: 'https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal',
  body: { app_id: '%s', app_secret: '%s' }, json: true });
const res = await this.helpers.httpRequest({ method: 'POST',
  url: 'https://open.feishu.cn/open-apis/im/v1/messages?receive_id_type=chat_id',
  headers: { Authorization: 'Bearer ' + tok.tenant_access_token },
  body: { receive_id: '%s', msg_type: 'text', content: JSON.stringify({ text: $json.text }) }, json: true });
return { json: { sent: res.code === 0, feishuCode: res.code } };
""" % (FEISHU_APP_ID, FEISHU_APP_SECRET, FEISHU_CHAT))

# content passed as a JS fragment (single outer {{ }} expression; nested {{ }} breaks n8n parser)
JEV_PROMPT = r'''"You are a strict news classifier for a team. Answer ONLY with a JSON object, no prose.\n"
+ "Team: " + $('Config').first().json.team + "\n"
+ "They care about: " + JSON.stringify($('Config').first().json.caresAbout) + "\n"
+ "Topic: " + $json.topic + "\n"
+ "Article title: " + $json.title + "\n"
+ "Article description: " + $json.description + "\n"
+ "Answer three questions as JSON keys:\n"
+ "1. 'reports_new_development': 0.0-1.0 confidence that the article reports ONE specific recent development (release, launch, law, ruling). Trackers, roundups, explainers, guides, rankings, opinion = 0.\n"
+ "2. 'about_topic': 0.0-1.0 confidence the article is MAINLY about the topic (not a passing mention).\n"
+ "3. 'materiality': score 0-2: 0=noise/opinion/minor patch; 1=minor feature or early-stage proposal; 2=notable release, significant tool update, law passed/taking effect, final ruling.\n"
+ "Return only the JSON object."'''

BRIEF_PROMPT = ("'Write a short morning brief on ' + $json.topic + ' for ' + $('Config').first().json.team + '. "
 "In 1 to 4 bullet points, one per distinct development, say what happened and why it matters. "
 "Cite sources inline as [[1]], [[2]] matching the article order. Use product and model names exactly as given. "
 "Todays articles: ' + $json.appended_title.map((t, i) => t + ' (' + $json.appended_url[i] + ')').join('; ')")

FORMAT_EXPR = ("={{ (() => { const sources = $json.output?.sources ?? []; "
    "const body = ($json.output?.content ?? '').replace(/\\*\\*(.+?)\\*\\*/g, '*$1*')"
    ".replace(/^#+\\s*(.+)$/gm, '*$1*')"
    ".replace(/\\[\\[([\\d,\\s]+)\\]\\]/g, (m, n) => n.split(',').map(i => i.trim())"
    ".filter(i => sources[i - 1]).map(i => '<' + sources[i - 1].url + '|[' + i + ']>').join('')); "
    "const g = $('Group articles by topic').item.json; "
    "const meta = g.appended_url.length + ' new ' + (g.appended_url.length === 1 ? 'article' : 'articles') + ' since yesterday'; "
    "return ['*' + g.topic + ': morning brief*', '_' + meta + '_', '', body.trim()].join('\\n'); })() }}")

def ds_http(nid, name, pos, user_content):
    return node(nid, name, "n8n-nodes-base.httpRequest", pos, {
        "method": "POST", "url": "https://api.deepseek.com/chat/completions",
        "sendHeaders": True, "headerParameters": {"parameters": [
            {"name": "Authorization", "value": "Bearer " + DS_KEY},
            {"name": "Content-Type", "value": "application/json"}]},
        "sendBody": True, "specifyBody": "json",
        "jsonBody": "={{ JSON.stringify({ model: 'deepseek-chat', temperature: 0.2, messages: [{ role: 'user', content: " + user_content + " }] }) }}",
        "options": {"timeout": 60000}}, 4.2, {"onError": "continueRegularOutput", "retryOnFail": True, "maxTries": 2, "waitBetweenTries": 3000})

nodes = [
 node("t1", "When Executed by Another Workflow", "n8n-nodes-base.executeWorkflowTrigger", [0, 300], {}, 1, {"settings": {}}),
 node("cfg", "Config", "n8n-nodes-base.set", [220, 300], {"mode": "manual", "options": {}, "assignments": {"assignments": [
    {"id": "c1", "name": "topics", "type": "array", "value": "[\"AI model releases\", \"AI regulation\"]"},
    {"id": "c2", "name": "team", "type": "string", "value": "A team of developers building AI agents and AI-powered products"},
    {"id": "c3", "name": "caresAbout", "type": "array", "value": "[\"New AI models they could build with\", \"Laws, rules, or rulings that change what they can ship\"]"},
    {"id": "c4", "name": "materialityThreshold", "type": "number", "value": 1.3}]}}, 3.5),
 node("s1", "One item per topic", "n8n-nodes-base.splitOut", [440, 300], {"include": "noOtherFields", "options": {"destinationFieldName": "topic"}, "fieldToSplitOut": "topics"}, 1),
 node("rss", "HN Algolia search", "n8n-nodes-base.httpRequest", [660, 300], {
    "method": "GET",
    "url": "={{ 'https://hn.algolia.com/api/v1/search_by_date?tags=story&hitsPerPage=10&query=' + encodeURIComponent($json.topic) }}",
    "includeInputData": True,
    "options": {"timeout": 20000}}, 4.2, {"retryOnFail": True, "maxTries": 2, "waitBetweenTries": 3000}),
 code("lm", "Hits to articles", [880, 300], HITS_JS, "runOnceForAllItems"),
 node("p1", "Prepare article", "n8n-nodes-base.set", [1100, 300], {"mode": "manual", "options": {}, "assignments": {"assignments": [
    {"id": "p1", "name": "topic", "type": "string", "value": "={{ $json.topic }}"},
    {"id": "p2", "name": "title", "type": "string", "value": "={{ $json.title }}"},
    {"id": "p3", "name": "description", "type": "string", "value": "={{ $json.description }}"},
    {"id": "p4", "name": "url", "type": "string", "value": "={{ $json.link }}"},
    {"id": "p5", "name": "urlKey", "type": "string", "value": "={{ $json.link.split('?')[0].split('#')[0] }}"},
    {"id": "p6", "name": "publishedAt", "type": "string", "value": "={{ $json.pubDate ?? '' }}"}]}}, 3.5),
 node("dd", "Skip articles already seen", "n8n-nodes-base.removeDuplicates", [1320, 300], {"options": {}, "operation": "removeItemsSeenInPreviousExecutions", "dedupeValue": "={{ $json.urlKey }}"}, 2),
 ds_http("j1", "DeepSeek judge article", [1540, 300], JEV_PROMPT),
 code("j2", "Wrap Jev answers", [1760, 300], WRAP_JEV_JS),
 node("f1", "Keep only material news", "n8n-nodes-base.filter", [1980, 300], {"options": {}, "conditions": {"options": {"version": 2, "leftValue": "", "caseSensitive": True, "typeValidation": "strict"}, "combinator": "and", "conditions": [
    {"id": "f1", "operator": {"type": "number", "operation": "gte"}, "leftValue": "={{ $json.answers?.reports_new_development?.noul ?? 0 }}", "rightValue": 0.8},
    {"id": "f2", "operator": {"type": "number", "operation": "gte"}, "leftValue": "={{ $json.answers?.about_topic?.noul ?? 0 }}", "rightValue": 0.8},
    {"id": "f3", "operator": {"type": "number", "operation": "gte"}, "leftValue": "={{ $json.answers?.materiality?.score ?? 0 }}", "rightValue": "={{ $('Config').first().json.materialityThreshold }}"}]}}, 2.3),
 node("p2", "Material article details", "n8n-nodes-base.set", [2200, 300], {"options": {}, "assignments": {"assignments": [
    {"id": "m1", "name": "topic", "type": "string", "value": "={{ $json.topic }}"},
    {"id": "m2", "name": "title", "type": "string", "value": "={{ $json.title }}"},
    {"id": "m3", "name": "url", "type": "string", "value": "={{ $json.url }}"}]}}, 3.5),
 node("sm", "Group articles by topic", "n8n-nodes-base.summarize", [2420, 300], {"options": {}, "fieldsToSplitBy": "topic", "fieldsToSummarize": {"values": [{"field": "title", "aggregation": "append"}, {"field": "url", "aggregation": "append"}]}}, 1.1),
 ds_http("r1", "DeepSeek write brief", [2640, 300], BRIEF_PROMPT),
 code("r2", "Wrap brief output", [2860, 300], WRAP_BRIEF_JS),
 node("fm", "Format Slack brief", "n8n-nodes-base.set", [3080, 300], {"mode": "manual", "options": {}, "assignments": {"assignments": [
    {"id": "x1", "name": "text", "type": "string", "value": FORMAT_EXPR}]}}, 3.5),
 code("fs", "Push to Feishu", [3300, 300], FEISHU_JS),
]

edges = [("When Executed by Another Workflow", "Config"), ("Config", "One item per topic"),
 ("One item per topic", "HN Algolia search"), ("HN Algolia search", "Hits to articles"),
 ("Hits to articles", "Prepare article"), ("Prepare article", "Skip articles already seen"),
 ("Skip articles already seen", "DeepSeek judge article"), ("DeepSeek judge article", "Wrap Jev answers"),
 ("Wrap Jev answers", "Keep only material news"), ("Keep only material news", "Material article details"),
 ("Material article details", "Group articles by topic"), ("Group articles by topic", "DeepSeek write brief"),
 ("DeepSeek write brief", "Wrap brief output"), ("Wrap brief output", "Format Slack brief"),
 ("Format Slack brief", "Push to Feishu")]
connections = {}
for s, d in edges:
    connections.setdefault(s, {"main": [[]]})["main"][0].append({"node": d, "type": "main", "index": 0})

wf = {"id": "L2Cstm20558001", "name": "L2Cstm20558001", "nodes": nodes,
      "connections": connections, "settings": {}, "pinData": {}}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(wf, f, ensure_ascii=False, indent=1)
print("written", OUT, len(nodes), "nodes")