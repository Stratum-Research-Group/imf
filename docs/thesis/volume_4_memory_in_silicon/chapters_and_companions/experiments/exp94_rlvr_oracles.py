# Vol IV exp94: run verify_python and verify_lean4 from scripts/run_rlvr_curriculum_step.py (d35ba31) in a scratch cwd (no Lean installed, no model).
import ast, os, json, shutil
os.makedirs("lean/IMF",exist_ok=True)
src=open("/downloads/imf/scripts/run_rlvr_curriculum_step.py").read()
code="import os, subprocess\n"+"\n".join(ast.get_source_segment(src,n) for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name in("verify_python","verify_lean4"))
g={}; exec(code,g)
P=[("def square_even(arr):\n    return [x*x for x in arr if x % 2 == 0]\nassert square_even([1, 2, 3, 4]) == [4, 16]\n","py"),
("def is_sorted(l):\n    return all(l[i] <= l[i+1] for i in range(len(l)-1))\nassert is_sorted([1, 2, 2, 5])\n","py"),
("theorem nat_zero_add (n : Nat) : 0 + n = n := by\n  exact Nat.zero_add n\n","lean"),
("theorem nat_succ_ne_zero (n : Nat) : Nat.succ n ≠ 0 := by\n  exact Nat.succ_ne_zero n\n","lean")]
r=[(g["verify_python"] if d=="py" else g["verify_lean4"])(c) for c,d in P]
out={"lake_on_path":shutil.which("lake") is not None,"rewards_step1":r,"rewards_step2":[(g["verify_python"] if d=="py" else g["verify_lean4"])(c) for c,d in P],
 "avg_reward_printed_each_step":round(sum(r)/4,2),"loss_weights":[1+0.5*x for x in r],
 "failing_assert_python":g["verify_python"]("def f(x):\n    return x+1\nassert f(1) == 3\n"),
 "syntax_error_python":g["verify_python"]("def f(:\n"),
 "runtime_error_python":g["verify_python"]("1/0\n"),
 "garbage_lean":g["verify_lean4"]("not lean")}
print(json.dumps(out,indent=1))
