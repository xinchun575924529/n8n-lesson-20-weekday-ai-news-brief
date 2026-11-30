# -*- coding: utf-8 -*-
# L2-B runner 20558: import mock flow, execute TWICE.
# Run1 = S1 normal chain (expect ALL_PASS 10/10, 2 briefs).
# Run2 = S2 dedupe: removeDuplicates memory must filter everything -> Assert never runs.
import json, os, shutil, os, io, sys, subprocess, re
BASE = os.path.dirname(os.path.abspath(__file__))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
N8N = shutil.which("n8n") or "n8n"
WF = os.path.join(BASE, "workflow-l2b-mock.json")
WID = "L2Mock205580001"
env = dict(os.environ, NODE_FUNCTION_ALLOW_BUILTIN="crypto,fs,path,querystring", N8N_RUNNERS_BROKER_PORT="5694")

def run():
    r = subprocess.run([N8N, "execute", "--id", WID], env=env, capture_output=True, timeout=600)
    out = (r.stdout + r.stderr).decode("utf-8", errors="replace")
    m = re.search(r'"json": (\{\s*"verdict".*?\})\s*,\s*"pairedItem"', out, re.S)
    return (json.loads(m.group(1)) if m else None), out

# Step 0: clear dedupe history (variant with operation=clearDeduplicationHistory, same wf/node ids)
w = json.load(open(WF, encoding="utf-8"))
for n in w["nodes"]:
    if n["id"] == "dd":
        n["parameters"]["operation"] = "clearDeduplicationHistory"
CLR = WF.replace(".json", "-clear.json")
json.dump(w, open(CLR, "w", encoding="utf-8"), ensure_ascii=False)
r = subprocess.run([N8N, "import:workflow", "--input=" + CLR], env=env, capture_output=True, timeout=180)
subprocess.run([N8N, "execute", "--id", WID], env=env, capture_output=True, timeout=600)
print("dedupe history cleared")

r = subprocess.run([N8N, "import:workflow", "--input=" + WF], env=env, capture_output=True, timeout=180)
print("import:", (r.stdout + r.stderr).decode("utf-8", "replace").strip()[-150:])

s1, out1 = run()
print("S1 verdict:", s1["verdict"] if s1 else "ASSERT DID NOT RUN (unexpected)")
if s1:
    print("S1 %(passed)s/%(total)s" % s1)
    for c in s1["checks"]:
        if not c["pass"]: print("  FAIL:", c["name"], "got=", c.get("got", "")[:200])
else:
    print(out1[-2000:]); sys.exit(1)

s2, out2 = run()
dedupe_ok = s2 is None
print("S2 dedupe (expect Assert skipped):", "PASS" if dedupe_ok else "FAIL (Assert ran: %s)" % s2.get("verdict"))

overall = "ALL_PASS" if (s1 and s1["verdict"] == "ALL_PASS" and dedupe_ok) else "FAIL"
res = {"verdict": overall, "S1": s1, "S2_dedupe_pass": dedupe_ok}
rep = os.path.join(os.path.dirname(WF), "l2b-20558-result.json")
json.dump(res, open(rep, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("OVERALL:", overall, "| saved", rep)