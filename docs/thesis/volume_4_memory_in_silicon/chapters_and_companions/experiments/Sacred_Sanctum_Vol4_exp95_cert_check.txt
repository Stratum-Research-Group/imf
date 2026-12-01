# Vol IV exp95: check the LEAN4_PROOF_CERTIFICATES dictionary in scripts/upgrade_imf_checkpoints.py (d35ba31) against the repository's Lean files. Read-only; cwd = repo root.
import ast, glob, hashlib, json, re, os
src=open("scripts/upgrade_imf_checkpoints.py").read()
d=None
for n in ast.parse(src).body:
    if isinstance(n,ast.Assign) and getattr(n.targets[0],"id","")=="LEAN4_PROOF_CERTIFICATES": d=ast.literal_eval(n.value)
files=glob.glob("**/*.lean",recursive=True)
text={f:open(f,encoding="utf-8",errors="ignore").read() for f in files}
res={}
for key,c in d.items():
    mod=c["module"].split(".")[-1]
    mfiles=[f for f in files if os.path.basename(f)==mod+".lean"]
    thm={t:[f for f in files if re.search(r"\b"+re.escape(t)+r"\b",text[f])] for t in c["theorems"]}
    h=c.get("sha256"); hs={f:hashlib.sha256(open(f,"rb").read()).hexdigest() for f in mfiles}
    tail=h[-24:] if h else ""
    res[key]={"module":c["module"],"module_files_found":mfiles,"theorems_found_in_any_lean_file":{t:len(v) for t,v in thm.items()},
      "claimed_sha256":h,"sha_matches_a_module_file":any(v==h for v in hs.values()),"module_file_hashes":hs,
      "last24_hex_period6_repeat": bool(tail) and all(tail[i]==tail[i+6] for i in range(len(tail)-6)),
      "kernel_verified":c["kernel_verified"],"axioms_used":c["axioms_used"]}
core=[("checkpoints/imf_foundation_7b_gosset.imf","imf_foundation_7b_gosset_v2"),("checkpoints/imf_foundation_100b_leech_mope.imf","imf_70b_plq_v2"),("checkpoints/imf_drafter_distilled_15m.imf","imf_foundation_1b_v2")]
res["all_core_mapping_checkpoint_to_certificate_key"]=dict(core)
res["default_certificate_theorems_found"]={t:sum(1 for f in files if re.search(r"\b"+t+r"\b",text[f])) for t in ["dual_path_littlebit_bounded","polytope_lattice_invariants"]}
print(json.dumps(res,indent=1))
