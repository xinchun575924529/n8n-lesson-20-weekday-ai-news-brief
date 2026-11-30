# -*- coding: utf-8 -*-
# L2-C runner 20558: import free-tier real flow, execute once (real DeepSeek + RSS + Feishu).
# Success = execution success + >=1 DeepSeek judge returned valid answers + Feishu pushes (may be 0 if no material news).
import json, os, shutil, io, sys, subprocess, re
BASE = os.path.dirname(os.path.abspath(__file__))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
N8N = shutil.which("n8n") or "n8n"
WF = os.path.join(BASE, "workflow-l2c-free.json")
WID = "L2Cstm20558001"
env = dict(os.environ, NODE_FUNCTION_ALLOW_BUILTIN="crypto,fs,path,querystring", N8N_RUNNERS_BROKER_PORT="5695")

# Step 0: clear dedupe history (polluted by earlier runs)
w = json.load(open(WF, encoding="utf-8"))
for n in w["nodes"]:
    if n["id"] == "dd":
        n["parameters"]["operation"] = "clearDeduplicationHistory"
CLR = WF.replace(".json", "-clear.json")
json.dump(w, open(CLR, "w", encoding="utf-8"), ensure_ascii=False)
subprocess.run([N8N, "import:workflow", "--input=" + CLR], env=env, capture_output=True, timeout=180)
subprocess.run([N8N, "execute", "--id", WID], env=env, capture_output=True, timeout=900)
print("dedupe history cleared")

r = subprocess.run([N8N, "import:workflow", "--input=" + WF], env=env, capture_output=True, timeout=180)
print("import:", (r.stdout + r.stderr).decode("utf-8", "replace").strip()[-150:])

r = subprocess.run([N8N, "execute", "--id", WID], env=env, capture_output=True, timeout=1800)
out = (r.stdout + r.stderr).decode("utf-8", "replace")
open(os.path.join(os.path.dirname(WF), "..", "state", "_20558-c-run.txt"), "w", encoding="utf-8").write(out)

status = re.search(r'"status": "(\w+)"', out)
sent = len(re.findall(r'"sent": true', out))
feishu_codes = re.findall(r'"feishuCode": (\d+)', out)
judged = len(re.findall(r'"reports_new_development"', out))
print("execution status:", status.group(1) if status else "?")
print("articles judged by DeepSeek:", judged)
print("feishu pushes sent:", sent, "codes:", feishu_codes)
verdict = "ALL_PASS" if (status and status.group(1) in ("success",) and judged > 0 and all(c == "0" for c in feishu_codes)) else "CHECK"
res = {"verdict": verdict, "status": status.group(1) if status else None, "judged": judged, "feishuSent": sent}
rep = os.path.join(os.path.dirname(WF), "l2c-20558-result.json")
json.dump(res, open(rep, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("VERDICT:", verdict, "| saved", rep)
if verdict != "ALL_PASS":
    print(out[-2500:])