# Vol IV exp91: for each gate command in scripts/run_all_benchmarks.py (d35ba31), check whether the script path it names exists
# under the repository root in the pinned clone, and show the exit code Python gives for a missing script. Nothing is executed from the repo.
import ast, os, subprocess, sys, json
ROOT="/downloads/imf"
src=open(ROOT+"/scripts/run_all_benchmarks.py").read()
gates=None
for n in ast.walk(ast.parse(src)):
    if isinstance(n,ast.Assign) and getattr(n.targets[0],"id","")=="gates": gates=n.value
rows=[]
for e in gates.elts:
    name=e.elts[0].value; cmd=e.elts[1].elts
    args=[ast.unparse(a) for a in cmd]
    tgt=next((a.strip("'") for a in args if a.strip("'").endswith(".py")),None)
    rows.append({"gate":name,"target":tgt,"exists_at_root":os.path.exists(os.path.join(ROOT,tgt)) if tgt else "pytest tests/ (dir)"})
rc=subprocess.run([sys.executable,"benchmark_reversal_curse_nonexistent.py"],capture_output=True,text=True,cwd="/tmp/mat").returncode
out={"gates_listed":len(rows),"plus_lake_build":1,"rows":rows,
 "py_targets":sum(1 for r in rows if r["target"]),
 "py_targets_missing":sum(1 for r in rows if r["target"] and not r["exists_at_root"]),
 "exit_code_for_missing_script":rc,
 "venv_python_exists":os.path.exists(ROOT+"/.venv/bin/python"),
 "docstring_gate_count":7,"committed_report_gate_rows":8}
print(json.dumps(out,indent=1))
