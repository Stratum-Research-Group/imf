# Vol IV exp89: run the two oracle functions of scripts/autonomous_rsi_engine.py (d35ba31) in a scratch cwd.
# Functions are extracted by ast from the repo file (the script's heavy imports are not needed). No model is run.
import ast, os, subprocess, json, shutil
src=open("/downloads/imf/scripts/autonomous_rsi_engine.py").read()
tree=ast.parse(src)
code="import os, subprocess\n"+"\n".join(ast.get_source_segment(src,n) for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in("verify_lean4","verify_python"))
g={}; exec(code,g)
cur=[("theorem nat_add_zero (n : Nat) : n + 0 = n := by\n  exact Nat.add_zero n\n","lean4"),
("theorem nat_mul_one (n : Nat) : n * 1 = n := by\n  exact Nat.mul_one n\n","lean4"),
("def gcd(a, b):\n    while b:\n        a, b = b, a % b\n    return a\nassert gcd(48, 18) == 6\n","python"),
("def power(base, exp):\n    res = 1\n    for _ in range(exp):\n        res *= base\n    return res\nassert power(2, 5) == 32\n","python")]
def score():
    return [ (g["verify_lean4"] if d=="lean4" else g["verify_python"])(c) for c,d in cur]
r={"lake_on_path":shutil.which("lake") is not None}
r["per_prompt_valid_cycle1"]=score(); r["per_prompt_valid_cycle2"]=score()
r["verified_count"]=sum(r["per_prompt_valid_cycle1"]); r["printed_percent"]=round(r["verified_count"]/4*100)
r["wrong_python_snippet_valid"]=g["verify_python"]("def f(x):\n    return x+1\nassert f(1) == 3\n")
r["garbage_lean_valid"]=g["verify_lean4"]("this is not lean")
r["same_each_cycle"]=r["per_prompt_valid_cycle1"]==r["per_prompt_valid_cycle2"]
r["reward_loss_weights"]=[1.0+0.5*(1.0 if v else 0.0) for v in r["per_prompt_valid_cycle1"]]
print(json.dumps(r,indent=1))
