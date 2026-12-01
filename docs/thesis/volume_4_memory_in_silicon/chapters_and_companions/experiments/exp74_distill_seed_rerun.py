# NOTE: this wrapper was not executed as written; the result file was assembled by hand from the printed output of the three runs.
# Re-run of scripts/run_distillation_heldout_benchmark.py (d35ba31) on CPU from cwd=/downloads/imf.
# The repository script was copied to /tmp with only (a) the output path and (b) for two extra runs the student seed (42 -> 1337, 2026) changed.
# Nothing was written into the repository. Teacher seed (100) is unchanged.
import json,re,subprocess
cmds=[("42","/tmp/e74/run.py"),("1337","/tmp/e74/run1337.py"),("2026","/tmp/e74/run2026.py")]
out={}
for s,p in cmds:
    o=subprocess.run(["python3",p],cwd="/downloads/imf",capture_output=True,text=True).stdout
    g=lambda k:float(re.search(k+r":\s+(-?[0-9.]+)",o).group(1))
    out["student_seed_"+s]=dict(teacher=g("Teacher Loss"),ce=g("Student CE-Only Control"),kd=g("Student Distilled \(KD\)"),kd_vs_ce_pct=float(re.search(r"Delta:\s+([+-][0-9.]+)%",o).group(1)))
print(json.dumps(out,indent=1))
