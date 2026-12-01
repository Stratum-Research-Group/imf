# Vol IV exp92: re-run Phase 2 (the file scan) of scripts/verify_lean4_axioms.py (d35ba31) on the pinned clone, read-only (no lake, no writes),
# and add counts of constructs the script does not look for. Run with cwd = repository root.
import re, glob, json, sys, os, hashlib
sys.dont_write_bytecode=True
src=open("scripts/verify_lean4_axioms.py").read()
lines=src.split("\n")
ns={"re":re,"glob":glob,"os":os,"hashlib":hashlib}
# extract glob list expression (lines 39-45) and remove_comments_nested (49-80)
exec("\n".join(lines[38:45]),ns)
exec("\n".join(lines[48:80]),ns)
files=ns["lean_files"]; rc=ns["remove_comments_nested"]
decl=th=de=le=0; sorry=0; ax=0; nd=0; opq=0; unsafe=0; impl=0; ext=0; sorryfiles=[]; axfiles=[]; ndfiles=0
for f in files:
    t=open(f,"rb").read().decode("utf-8","ignore")
    m=re.findall(r"^(theorem|def|lemma)\s+([a-zA-Z0-9_\']+)",t,re.M)
    decl+=len(m); th+=sum(1 for k,_ in m if k=="theorem"); de+=sum(1 for k,_ in m if k=="def"); le+=sum(1 for k,_ in m if k=="lemma")
    c=rc(t)
    if re.search(r"\bsorry\b",c) or re.search(r"\badmit\b",c): sorry+=1; sorryfiles.append(f)
    a=len(re.findall(r"^\s*(?:@\[[^\]]*\]\s*)?axiom\s",c,re.M)); ax+=a
    if a: axfiles.append(f)
    n=len(re.findall(r"\bnative_decide\b",c)); nd+=n; ndfiles+=1 if n else 0
    opq+=len(re.findall(r"^\s*opaque\s",c,re.M)); unsafe+=len(re.findall(r"\bunsafe\b",c)); impl+=len(re.findall(r"implemented_by",c)); ext+=len(re.findall(r"@\[extern",c))
# also theorem-like keywords the regex does not see
other=0
for f in files:
    c=rc(open(f,"rb").read().decode("utf-8","ignore"))
    other+=len(re.findall(r"^(?:private\s+|protected\s+|noncomputable\s+)+(?:theorem|def|lemma)\s",c,re.M))+len(re.findall(r"^(?:instance|structure|inductive|abbrev|example)\s",c,re.M))
print(json.dumps({"files":len(files),"declarations_regex":decl,"theorem":th,"def":de,"lemma":le,
 "files_with_sorry_or_admit_outside_comments":sorry,"axiom_declarations_outside_comments":ax,"files_with_axiom_decl":axfiles[:10],
 "native_decide_uses":nd,"files_with_native_decide":ndfiles,"opaque":opq,"unsafe_tokens":unsafe,"implemented_by":impl,"extern_attrs":ext,
 "other_keyword_lines_not_counted_by_regex":other,
 "committed_report":{"files":444,"declarations":2210,"sorry":0}},indent=1))
