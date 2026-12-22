# Annotation (22 December 2026): the lean_pilot/Pilot/ tree referenced here was retired at commit c9679598
# on 21 December 2026. This script and its outputs are historical records, not current repository state.
# Vol IV exp93: apply classify_lean_file from scripts/verify_mathlib_proof_integrity.py (d35ba31) to the repository's Lean files,
# with subprocess.run replaced by a stub that reports "lean exited 0" (so keep-core files count as UPPER-BOUND passes; no Lean is run),
# then test the comment stripper on constructed inputs. Read-only; cwd = repository root.
import sys, importlib.util, json, types, glob, collections, re
sys.dont_write_bytecode=True
from pathlib import Path
spec=importlib.util.spec_from_file_location("vm","scripts/verify_mathlib_proof_integrity.py"); vm=importlib.util.module_from_spec(spec); spec.loader.exec_module(vm)
vm.subprocess.run=lambda *a,**k: types.SimpleNamespace(returncode=0,stdout="",stderr="")
def tally(files):
    c=collections.Counter()
    for f in files:
        ok,kind=vm.classify_lean_file(Path(f),verbose=False); c[kind]+=1
    return dict(c)
out={}
out["lean_top_level_*.lean (what --all audits)"]=tally(sorted(glob.glob("lean/*.lean")))
out["lean_subdirs (not audited by default)"]=tally(sorted(set(glob.glob("lean/**/*.lean",recursive=True))-set(glob.glob("lean/*.lean"))))
out["lean_pilot/Pilot recursive"]=tally(sorted(glob.glob("lean_pilot/Pilot/**/*.lean",recursive=True)))
# trivial-theorem file passes?
import tempfile,os
d=tempfile.mkdtemp()
def t(name,body):
    p=Path(d)/name; p.write_text(body); return vm.classify_lean_file(p,verbose=False)
out["tests"]={
 "import_Mathlib_then_True_trivial": t("a.lean","import Mathlib\ntheorem t : True := trivial\n"),
 "import_MathlibNonsense_prefix": t("b.lean","import MathlibNonsense\ntheorem t : True := trivial\n"),
 "sorry_plain": t("c.lean","import Mathlib\ntheorem t : 1 = 2 := sorry\n"),
 "sorry_after_line_comment_with_block_opener": t("d.lean","import Mathlib\n-- note: see /- below\ntheorem t : 1 = 2 := sorry\n-- end -/\n"),
 "sorry_inside_nested_block_comment_tail": t("e.lean","import Mathlib\n/- outer /- inner -/ theorem t : 1 = 2 := sorry -/\n"),
 "axiom_decl": t("f.lean","import Mathlib\naxiom foo : 1 = 2\n"),
 "opaque_decl_no_flag": t("g.lean","import Mathlib\nopaque foo : Nat\n"),
 "native_decide_use": t("h.lean","import Mathlib\ntheorem t : 2+2=4 := by native_decide\n"),
 "indicator_wrapper_nat": t("i.lean","import Mathlib\ndef IsGroup (n : Nat) : Nat := 1\ntheorem t : IsGroup 3 = 1 := rfl\n"),
}
out["tests"]={k:list(v) for k,v in out["tests"].items()}
print(json.dumps(out,indent=1))
