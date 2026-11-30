# -*- coding: utf-8 -*-
# build-l2-test-20558.py — L2-A unit test workflow generator for template 20558
# Template 20558 has NO Code nodes; logic lives in Set expressions + Filter + IIFE.
# Units under test (verbatim ports):
#   A) prepareArticle Set: urlKey split, description/page_age ?? '' fallbacks
#   B) filterExpr Set: Jev answers optional-chaining thresholds (?. and ?? in n8n expr)
#   C) formatBrief IIFE: markdown->mrkdwn, [[1,2]] citations->links, meta singular/plural
import json, os

OUT = os.path.join(os.path.dirname(__file__), "wf-20558-l2a-test.json")

def node(nid, name, ntype, pos, params, tv=1, extra=None):
    n = {"id": nid, "name": name, "type": ntype, "position": pos, "parameters": params, "typeVersion": tv}
    if extra: n.update(extra)
    return n

def code(nid, name, pos, js):
    return node(nid, name, "n8n-nodes-base.code", pos, {"jsCode": js, "mode": "runOnceForAllItems"}, 2)

# --- Unit A: verbatim Set assignments from template 'Prepare article' (topic expression simplified: fed directly) ---
def prepare_set(nid, name, pos):
    return node(nid, name, "n8n-nodes-base.set", pos, {
        "mode": "manual", "options": {},
        "assignments": {"assignments": [
            {"id": "a1", "name": "topic", "type": "string", "value": "={{ $json.topic }}"},
            {"id": "a2", "name": "title", "type": "string", "value": "={{ $json.article.title }}"},
            {"id": "a3", "name": "description", "type": "string", "value": "={{ $json.article.description ?? '' }}"},
            {"id": "a4", "name": "url", "type": "string", "value": "={{ $json.article.url }}"},
            {"id": "a5", "name": "urlKey", "type": "string", "value": "={{ $json.article.url.split('?')[0].split('#')[0] }}"},
            {"id": "a6", "name": "publishedAt", "type": "string", "value": "={{ $json.article.page_age ?? '' }}"},
        ]}}, 3.5)

# --- Unit B: verbatim filter conditions as a single boolean expression (threshold via $('CFG20558')) ---
def filter_set(nid, name, pos):
    return node(nid, name, "n8n-nodes-base.set", pos, {
        "mode": "manual", "options": {},
        "assignments": {"assignments": [
            {"id": "b1", "name": "pass", "type": "boolean", "value":
                "={{ ($json.answers?.reports_new_development?.noul ?? 0) >= 0.8"
                " && ($json.answers?.about_topic?.noul ?? 0) >= 0.8"
                " && ($json.answers?.materiality?.score ?? 0) >= $('CFG20558').first().json.materialityThreshold }}"},
        ]}}, 3.5)

# --- Unit C: verbatim IIFE from 'Format Slack brief' as a Set expression ---
# (template literal ${} breaks inside a Code node jsCode; Set expression is the native home)
# only adaptation: $('Group articles by topic').item.json -> $json.g
FORMAT_EXPR = ("={{ (() => { const sources = $json.output?.sources ?? []; "
    "const body = ($json.output?.content ?? '').replace(/\\*\\*(.+?)\\*\\*/g, '*$1*')"
    ".replace(/^#+\\s*(.+)$/gm, '*$1*')"
    ".replace(/\\[\\[([\\d,\\s]+)\\]\\]/g, (m, n) => n.split(',').map(i => i.trim())"
    ".filter(i => sources[i - 1]).map(i => '<' + sources[i - 1].url + '|[' + i + ']>').join('')); "
    "const g = $json.g; "
    "const meta = g.appended_url.length + ' new ' + (g.appended_url.length === 1 ? 'article' : 'articles') + ' since yesterday'; "
    "return ['*' + g.topic + ': morning brief*', '_' + meta + '_', '', body.trim()].join('\\n'); })() }}")

def format_set(nid, name, pos):
    return node(nid, name, "n8n-nodes-base.set", pos, {
        "mode": "manual", "options": {},
        "assignments": {"assignments": [
            {"id": "c1", "name": "text", "type": "string", "value": FORMAT_EXPR},
        ]}}, 3.5)

def feed_code(nid, name, pos, inp):
    return code(nid, name, pos, "return [{ json: %s }];" % json.dumps(inp, ensure_ascii=False))

CASES = [
 # (case, unit, input, [(assert_name, expr, got), ...])
 ("urlkey-query-hash", "prepare", {"topic": "AI model releases", "article": {"title": "Lab X releases model", "description": "d", "url": "https://news.x/a/b? utm=1#frag".replace(" ", ""), "page_age": "2026-10-30"}}, [
   ("urlKey strips query+hash", "r.urlKey === 'https://news.x/a/b'", "r.urlKey"),
   ("url kept intact", "r.url === 'https://news.x/a/b?utm=1#frag'", "r.url"),
   ("topic passthrough", "r.topic === 'AI model releases'", None)]),
 ("urlkey-plain", "prepare", {"topic": "t", "article": {"title": "x", "description": "d", "url": "https://news.x/plain", "page_age": "2026-10-31"}}, [
   ("plain url unchanged", "r.urlKey === 'https://news.x/plain'", "r.urlKey")]),
 ("prepare-missing-desc", "prepare", {"topic": "t", "article": {"title": "x", "url": "https://u/1"}}, [
   ("missing description -> ''", "r.description === ''", "JSON.stringify(r.description)"),
   ("missing page_age -> ''", "r.publishedAt === ''", "JSON.stringify(r.publishedAt)")]),
 ("filter-all-pass", "filter", {"answers": {"reports_new_development": {"noul": 0.9}, "about_topic": {"noul": 0.85}, "materiality": {"score": 1.5}}}, [
   ("0.9/0.85/1.5 -> pass", "r.pass === true", "r.pass")]),
 ("filter-reports-079", "filter", {"answers": {"reports_new_development": {"noul": 0.79}, "about_topic": {"noul": 0.9}, "materiality": {"score": 1.5}}}, [
   ("reports 0.79 -> fail", "r.pass === false", "r.pass")]),
 ("filter-reports-080", "filter", {"answers": {"reports_new_development": {"noul": 0.8}, "about_topic": {"noul": 0.8}, "materiality": {"score": 1.3}}}, [
   ("all exactly at threshold -> pass (gte)", "r.pass === true", "r.pass")]),
 ("filter-about-079", "filter", {"answers": {"reports_new_development": {"noul": 0.9}, "about_topic": {"noul": 0.79}, "materiality": {"score": 2}}}, [
   ("about_topic 0.79 -> fail", "r.pass === false", "r.pass")]),
 ("filter-mat-129", "filter", {"answers": {"reports_new_development": {"noul": 1}, "about_topic": {"noul": 1}, "materiality": {"score": 1.29}}}, [
   ("materiality 1.29 < 1.3 -> fail", "r.pass === false", "r.pass")]),
 ("filter-mat-130", "filter", {"answers": {"reports_new_development": {"noul": 1}, "about_topic": {"noul": 1}, "materiality": {"score": 1.3}}}, [
   ("materiality 1.3 == threshold -> pass", "r.pass === true", "r.pass")]),
 ("filter-answers-missing", "filter", {"topic": "no answers at all"}, [
   ("answers undefined -> ?? 0 -> fail (optional chaining works)", "r.pass === false", "r.pass")]),
 ("filter-score-missing", "filter", {"answers": {"reports_new_development": {"noul": 1}, "about_topic": {"noul": 1}, "materiality": {}}}, [
   ("materiality.score missing -> fail", "r.pass === false", "r.pass")]),
 ("fmt-basic", "format", {"output": {"content": "**Lab X releases Y** [[1,2]]\n## Why it matters\nTeams can build [[2]]", "sources": [{"url": "https://a/1"}, {"url": "https://b/2"}]}, "g": {"topic": "AI model releases", "appended_url": ["https://a/1", "https://b/2"]}}, [
   ("bold **x** -> *x*", "r.text.indexOf('**') === -1 && r.text.indexOf('*Lab X releases Y*') >= 0", "r.text"),
   ("heading ## -> *...*", "r.text.indexOf('##') === -1 && r.text.indexOf('*Why it matters*') >= 0", None),
   ("citation [[1,2]] -> two links", "r.text.indexOf('<https://a/1|[1]>') >= 0 && r.text.indexOf('<https://b/2|[2]>') >= 0", "r.text"),
   ("no [[ ]] left", "!/\\[\\[/.test(r.text)", None),
   ("meta plural '2 new articles'", "r.text.indexOf('_2 new articles since yesterday_') >= 0", None),
   ("header line", "r.text.split('\\n')[0] === '*AI model releases: morning brief*'", "r.text.split('\\n')[0]")]),
 ("fmt-singular", "format", {"output": {"content": "One thing happened [[1]]", "sources": [{"url": "https://a/1"}]}, "g": {"topic": "AI regulation", "appended_url": ["https://a/1"]}}, [
   ("meta singular '1 new article'", "r.text.indexOf('_1 new article since yesterday_') >= 0", "r.text")]),
 ("fmt-cite-oob", "format", {"output": {"content": "News [[9]] happened", "sources": [{"url": "https://a/1"}]}, "g": {"topic": "t", "appended_url": ["https://a/1"]}}, [
   ("out-of-range citation dropped", "r.text.indexOf('[[9]]') === -1 && r.text.indexOf('[9]') === -1", "r.text")]),
 ("fmt-no-sources", "format", {"output": {"content": "Brief with no sources [[1]]", }, "g": {"topic": "t", "appended_url": ["https://a/1"]}}, [
   ("missing sources array -> citations dropped, body kept", "r.text.indexOf('Brief with no sources') >= 0 && !/\\[\\[/.test(r.text)", "r.text")]),
]

nodes = [node("t1", "When Executed by Another Workflow", "n8n-nodes-base.executeWorkflowTrigger", [-1600, 800], {}, 1, {"settings": {}}),
         node("cfg", "CFG20558", "n8n-nodes-base.set", [-1400, 800], {"mode": "manual", "options": {}, "assignments": {"assignments": [
             {"id": "c1", "name": "materialityThreshold", "type": "number", "value": 1.3}]}}, 3.5)]
connections = {}
def add(src, dst):
    c = connections.setdefault(src, {"main": [[]]})
    c["main"][0].append({"node": dst, "type": "main", "index": 0})

add("When Executed by Another Workflow", "CFG20558")

for i, (cname, unit, inp, checks) in enumerate(CASES):
    y = i * 170
    feed, unitn, asn = "Feed " + cname, "Unit " + cname, "Assert " + cname
    nodes.append(feed_code("f%02d" % i, feed, [-1200, y], inp))
    if unit == "prepare":
        nodes.append(prepare_set("u%02d" % i, unitn, [-950, y]))
    elif unit == "filter":
        nodes.append(filter_set("u%02d" % i, unitn, [-950, y]))
    else:
        nodes.append(format_set("u%02d" % i, unitn, [-950, y]))
    chk = []
    for an, expr, got in checks:
        line = "checks.push({ name: %s, pass: !!(%s)" % (json.dumps(an, ensure_ascii=False), expr)
        if got: line += ", got: String(%s)" % got
        chk.append(line + " });")
    ajs = ("const r = $input.first().json; const checks = [];\n" + "\n".join(chk) +
           "\nconst passed = checks.filter(c => c.pass).length;" +
           "\nreturn [{ json: { suite: %s, passed, total: checks.length, checks } }];" % json.dumps(cname))
    nodes.append(code("a%02d" % i, asn, [-700, y], ajs))
    add("CFG20558", feed); add(feed, unitn); add(unitn, asn)

SUMMARY_JS = """
const suites = $input.all().map(i => i.json);
let passed = 0, total = 0;
for (const s of suites) { passed += s.passed; total += s.total; }
const failed = [];
for (const s of suites) for (const c of (s.checks || [])) if (!c.pass) failed.push(s.suite + ': ' + c.name + ' got=' + c.got);
return [{ json: { verdict: passed === total ? 'ALL_PASS' : 'FAIL', passed, total, failed, suites: suites.map(s => ({ suite: s.suite, passed: s.passed, total: s.total })) } }];
"""
nodes.append(code("sum", "Summary", [0, 1500], SUMMARY_JS))
for i, (cname, _, _, _) in enumerate(CASES):
    add("Assert " + cname, "Summary")

wf = {"id": "L2Test205580001", "name": "L2Test205580001", "nodes": nodes,
      "connections": connections, "settings": {}, "pinData": {}}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(wf, f, ensure_ascii=False, indent=1)
print("written", OUT, len(nodes), "nodes,", len(CASES), "cases,", sum(len(c[3]) for c in CASES), "asserts")