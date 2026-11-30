# -*- coding: utf-8 -*-
# build-l2-mock-20558.py — L2-B mock full-chain for template 20558
# Keeps every template node & connection; replaces 4 externals with mocks:
#   You.com search (community node, not installed) -> Code mock with canned articles
#   Jev (community node) -> Code mock rule-based scoring mirroring questionsJson
#   You.com research -> Code mock generating cited markdown
#   Slack -> Code mock collecting texts
# NOTE: Format Set uses concatenation instead of template literal because
# local n8n 2.33.3 expression parser rejects ${} inside {{ }} (A-route finding).
import json, os

OUT = os.path.join(os.path.dirname(__file__), "wf-20558-l2b-mock.json")

def node(nid, name, ntype, pos, params, tv=1, extra=None):
    n = {"id": nid, "name": name, "type": ntype, "position": pos, "parameters": params, "typeVersion": tv}
    if extra: n.update(extra)
    return n

def code(nid, name, pos, js, mode="runOnceForEachItem"):
    return node(nid, name, "n8n-nodes-base.code", pos, {"jsCode": js, "mode": mode}, 2)

ARTICLES = {
  "AI model releases": [
    {"title": "Lab X releases frontier model Orion", "description": "new weights", "url": "https://news/a1", "page_age": "2026-10-31"},
    {"title": "New AI models: live release tracker", "description": "tracker", "url": "https://news/a2", "page_age": "2026-10-31"},
    {"title": "Lab X Orion: what it means for cooking recipes", "description": "off", "url": "https://news/a3", "page_age": "2026-10-31"},
    {"title": "Framework Y 2.0 adds multi-agent orchestration", "description": "agent tooling", "url": "https://news/a4", "page_age": "2026-10-31"},
    {"title": "Lab X releases frontier model Orion (mirror)", "description": "dup url", "url": "https://news/a1", "page_age": "2026-10-31"},
  ],
  "AI regulation": [
    {"title": "Governor signs AI hiring bill into law", "description": "signed", "url": "https://news/b1", "page_age": "2026-10-31"},
    {"title": "Top 7 AI regulation explainers in 2026", "description": "listicle", "url": "https://news/b2", "page_age": "2026-10-31"},
    {"title": "AI disclosure law takes effect January 1", "description": "effect", "url": "https://news/b3", "page_age": "2026-10-31"},
    {"title": "Experts debate whether AI rules are overhyped", "description": "opinion", "url": "https://news/b4", "page_age": "2026-10-31"},
    {"title": "Cross-topic duplicate of a1", "description": "dup", "url": "https://news/a1", "page_age": "2026-10-31"},
  ],
}

MOCK_SEARCH_JS = ("const arts = %s;\n"
  "const t = $json.topic;\n"
  "return { json: { results: { web: arts[t] || [] } } };") % json.dumps(ARTICLES, ensure_ascii=False)

MOCK_JEV_JS = r"""
const a = $json;
const t = (a.title || '').toLowerCase();
const notNew = /tracker|top 7|what is|explainers/.test(t);
let about = 0.1;
if (a.topic === 'AI model releases' && /model|framework|agent/.test(t)) about = 0.95;
if (a.topic === 'AI regulation' && /law|bill|regulation|ai /.test(t + ' ')) about = 0.95;
let mat = 1.0;
if (/frontier|orchestration|law|bill|signs|takes effect/.test(t)) mat = 1.8;
if (/debate|dark mode/.test(t)) mat = 0.5;
a.answers = {
  reports_new_development: { noul: notNew ? 0.1 : 0.95 },
  about_topic: { noul: about },
  materiality: { score: mat },
};
return { json: a };
"""

MOCK_RESEARCH_JS = r"""
const g = $json;
const sources = g.appended_url.map(u => ({ url: u }));
const content = g.appended_title.map((t, i) => '**' + t + '** [[' + (i + 1) + ']]').join('\n');
return { json: { output: { content, sources } } };
"""

MOCK_SLACK_JS = r"""
return { json: { slackReceived: true, text: $json.text } };
"""

FORMAT_EXPR = ("={{ (() => { const sources = $json.output?.sources ?? []; "
    "const body = ($json.output?.content ?? '').replace(/\\*\\*(.+?)\\*\\*/g, '*$1*')"
    ".replace(/^#+\\s*(.+)$/gm, '*$1*')"
    ".replace(/\\[\\[([\\d,\\s]+)\\]\\]/g, (m, n) => n.split(',').map(i => i.trim())"
    ".filter(i => sources[i - 1]).map(i => '<' + sources[i - 1].url + '|[' + i + ']>').join('')); "
    "const g = $('Group articles by topic').item.json; "
    "const meta = g.appended_url.length + ' new ' + (g.appended_url.length === 1 ? 'article' : 'articles') + ' since yesterday'; "
    "return ['*' + g.topic + ': morning brief*', '_' + meta + '_', '', body.trim()].join('\\n'); })() }}")

nodes = [
 node("t1", "When Executed by Another Workflow", "n8n-nodes-base.executeWorkflowTrigger", [0, 300], {}, 1, {"settings": {}}),
 node("cfg", "Config", "n8n-nodes-base.set", [220, 300], {"mode": "manual", "options": {}, "assignments": {"assignments": [
    {"id": "c1", "name": "topics", "type": "array", "value": "[\"AI model releases\", \"AI regulation\"]"},
    {"id": "c2", "name": "team", "type": "string", "value": "A team of developers building AI agents and AI-powered products"},
    {"id": "c3", "name": "caresAbout", "type": "array", "value": "[\"New AI models they could build with\", \"Laws, rules, or rulings that change what they can ship\"]"},
    {"id": "c4", "name": "materialityThreshold", "type": "number", "value": 1.3}]}}, 3.5),
 node("s1", "One item per topic", "n8n-nodes-base.splitOut", [440, 300], {"include": "noOtherFields", "options": {"destinationFieldName": "topic"}, "fieldToSplitOut": "topics"}, 1),
 code("m1", "MOCK You.com search", [660, 300], MOCK_SEARCH_JS),
 node("s2", "One item per article", "n8n-nodes-base.splitOut", [880, 300], {"include": "noOtherFields", "options": {"destinationFieldName": "article"}, "fieldToSplitOut": "results.web"}, 1),
 node("p1", "Prepare article", "n8n-nodes-base.set", [1100, 300], {"mode": "manual", "options": {}, "assignments": {"assignments": [
    {"id": "p1", "name": "topic", "type": "string", "value": "={{ $('One item per topic').item.json.topic }}"},
    {"id": "p2", "name": "title", "type": "string", "value": "={{ $json.article.title }}"},
    {"id": "p3", "name": "description", "type": "string", "value": "={{ $json.article.description ?? '' }}"},
    {"id": "p4", "name": "url", "type": "string", "value": "={{ $json.article.url }}"},
    {"id": "p5", "name": "urlKey", "type": "string", "value": "={{ $json.article.url.split('?')[0].split('#')[0] }}"},
    {"id": "p6", "name": "publishedAt", "type": "string", "value": "={{ $json.article.page_age ?? '' }}"}]}}, 3.5),
 node("dd", "Skip articles already seen", "n8n-nodes-base.removeDuplicates", [1320, 300], {"options": {}, "operation": "removeItemsSeenInPreviousExecutions", "dedupeValue": "={{ $json.urlKey }}"}, 2),
 code("m2", "MOCK Jev judge", [1540, 300], MOCK_JEV_JS),
 node("f1", "Keep only material news", "n8n-nodes-base.filter", [1760, 300], {"options": {}, "conditions": {"options": {"version": 2, "leftValue": "", "caseSensitive": True, "typeValidation": "strict"}, "combinator": "and", "conditions": [
    {"id": "f1", "operator": {"type": "number", "operation": "gte"}, "leftValue": "={{ $json.answers?.reports_new_development?.noul ?? 0 }}", "rightValue": 0.8},
    {"id": "f2", "operator": {"type": "number", "operation": "gte"}, "leftValue": "={{ $json.answers?.about_topic?.noul ?? 0 }}", "rightValue": 0.8},
    {"id": "f3", "operator": {"type": "number", "operation": "gte"}, "leftValue": "={{ $json.answers?.materiality?.score ?? 0 }}", "rightValue": "={{ $('Config').first().json.materialityThreshold }}"}]}}, 2.3),
 node("p2", "Material article details", "n8n-nodes-base.set", [1980, 300], {"options": {}, "assignments": {"assignments": [
    {"id": "m1", "name": "topic", "type": "string", "value": "={{ $json.topic }}"},
    {"id": "m2", "name": "title", "type": "string", "value": "={{ $json.title }}"},
    {"id": "m3", "name": "url", "type": "string", "value": "={{ $json.url }}"}]}}, 3.5),
 node("sm", "Group articles by topic", "n8n-nodes-base.summarize", [2200, 300], {"options": {}, "fieldsToSplitBy": "topic", "fieldsToSummarize": {"values": [{"field": "title", "aggregation": "append"}, {"field": "url", "aggregation": "append"}]}}, 1.1),
 code("m3", "MOCK You.com research", [2420, 300], MOCK_RESEARCH_JS),
 node("fm", "Format Slack brief", "n8n-nodes-base.set", [2640, 300], {"mode": "manual", "options": {}, "assignments": {"assignments": [
    {"id": "x1", "name": "text", "type": "string", "value": FORMAT_EXPR}]}}, 3.5),
 code("m4", "MOCK Slack post", [2860, 300], MOCK_SLACK_JS),
]

ASSERT_JS = r"""
const items = $input.all().map(i => i.json);
const checks = [];
const texts = items.map(i => i.text || '');
checks.push({ name: 'exactly 2 briefs (one per topic with material news)', pass: texts.length === 2, got: String(texts.length) });
const ta = texts.find(t => t.indexOf('*AI model releases: morning brief*') === 0) || '';
const tb = texts.find(t => t.indexOf('*AI regulation: morning brief*') === 0) || '';
checks.push({ name: 'topic A brief header', pass: ta !== '', got: texts.map(t => t.split('\n')[0]).join(' | ') });
checks.push({ name: 'topic B brief header', pass: tb !== '' });
// NOTE: removeDuplicates removeItemsSeenInPreviousExecutions only dedupes ACROSS executions;
// within-run duplicate urlKeys (a5 mirror, b5 cross-topic dup) legitimately survive run 1.
checks.push({ name: 'topic A meta 3 new articles (a1+a4+a5 within-run dup survives)', pass: ta.indexOf('_3 new articles since yesterday_') >= 0, got: ta.split('\n')[1] || '' });
checks.push({ name: 'topic B meta 2 new articles (b1+b3; b5 filtered as off-topic by Jev mock)', pass: tb.indexOf('_2 new articles since yesterday_') >= 0, got: tb.split('\n')[1] || '' });
checks.push({ name: 'A cites a1+a4 as links', pass: ta.indexOf('<https://news/a1|[1]>') >= 0 && ta.indexOf('<https://news/a4|[3]>') >= 0, got: ta });
checks.push({ name: 'B cites b1+b3 as links', pass: tb.indexOf('<https://news/b1|[1]>') >= 0 && tb.indexOf('<https://news/b3|[2]>') >= 0, got: tb });
checks.push({ name: 'no [[ ]] citation residue', pass: texts.every(t => !/\[\[/.test(t)) });
checks.push({ name: 'no ** residue', pass: texts.every(t => t.indexOf('**') === -1) });
checks.push({ name: 'filtered-out urls absent (a2 tracker/a3 offtopic/b2 listicle/b4 lowmat)', pass: texts.every(t => ['a2','a3','b2','b4'].every(u => t.indexOf('https://news/' + u) === -1)), got: texts.join(' || ') });
const passed = checks.filter(c => c.pass).length;
return [{ json: { verdict: passed === checks.length ? 'ALL_PASS' : 'FAIL', passed, total: checks.length, checks, texts } }];
"""
nodes.append(code("as", "Assert chain", [3080, 300], ASSERT_JS, "runOnceForAllItems"))

edges = [("When Executed by Another Workflow", "Config"), ("Config", "One item per topic"),
 ("One item per topic", "MOCK You.com search"), ("MOCK You.com search", "One item per article"),
 ("One item per article", "Prepare article"), ("Prepare article", "Skip articles already seen"),
 ("Skip articles already seen", "MOCK Jev judge"), ("MOCK Jev judge", "Keep only material news"),
 ("Keep only material news", "Material article details"), ("Material article details", "Group articles by topic"),
 ("Group articles by topic", "MOCK You.com research"), ("MOCK You.com research", "Format Slack brief"),
 ("Format Slack brief", "MOCK Slack post"), ("MOCK Slack post", "Assert chain")]
connections = {}
for s, d in edges:
    connections.setdefault(s, {"main": [[]]})["main"][0].append({"node": d, "type": "main", "index": 0})

wf = {"id": "L2Mock205580001", "name": "L2Mock205580001", "nodes": nodes,
      "connections": connections, "settings": {}, "pinData": {}}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(wf, f, ensure_ascii=False, indent=1)
print("written", OUT, len(nodes), "nodes")