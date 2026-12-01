# Vol IV exp78: read-only audit of dist/parquet_lake and the grand corpus manifest at IMF d35ba31.
# Reads only. Writes nothing to the repository. Run from the repository root; output printed.
import glob,hashlib,re,json,os,collections
import pyarrow.parquet as pq
fs=sorted(glob.glob('dist/parquet_lake/*.parquet'),key=lambda f:int(re.findall(r'\d+',f)[0]))
rows=0;match=0;ids=[];steps=set();focus=set()
runs=[]
for f in fs:
    d=pq.read_table(f).to_pydict();rows+=len(d['block_id'])
    m=0
    for i,s,fo,h in zip(d['block_id'],d['step_count'],d['thematic_focus'],d['sha256_digest']):
        ids.append(i);steps.add(s);focus.add(fo)
        m+= h==hashlib.sha256(f"imf_deductive_block_{i}".encode()).hexdigest()
    match+=m
    runs.append((os.path.basename(f),"all" if m==len(d['block_id']) else "none" if m==0 else "part"))
res={"files_on_disk":len(fs),"rows":rows,"digest_equals_repair_formula":match,"step_count_values":sorted(steps),"distinct_thematic_focus":len(focus)}
cov=set(ids);res["missing_ids_in_1401_5600"]=len([i for i in range(1401,5601) if i not in cov])
cur=None;g=[]
for n,s in runs:
    if cur and cur[2]==s: cur[1]=n
    else:
        if cur:g.append(cur)
        cur=[n,n,s]
g.append(cur);res["digest_formula_by_file_run"]=g
man=json.load(open('dist/IMF_32B_GRAND_CORPUS_MANIFEST.json'))
res["manifest_block_status_counts"]=dict(collections.Counter(b['status'] for b in man['blocks']))
res["manifest_archive_files_present_in_clone"]=sum(os.path.exists(b['archive_file']) for b in man['blocks'])
res["manifest_lake_files_listed"]=len(man['parquet_lake_files'])
res["manifest_fields"]={k:man[k] for k in("sealed_blocks","total_logged_steps","measured_blocks_completed","measured_steps","completion_percentage")}
print(json.dumps(res,indent=1))
