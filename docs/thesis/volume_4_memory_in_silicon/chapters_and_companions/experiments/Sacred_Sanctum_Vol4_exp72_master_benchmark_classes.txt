import json,collections
m=json.load(open("/downloads/imf/benchmark_results/forensic_master_benchmark.json"))
tax=list(m["measurement_taxonomy"])
sections={k:v.get("measurement_class") for k,v in m.items() if isinstance(v,dict) and "measurement_class" in v}
epoch={k:v["measurement_class"] for k,v in m["epoch_microchecks"].items()}
used=collections.Counter(list(sections.values())+list(epoch.values()))
o=dict(taxonomy=tax,section_classes=sections,epoch_classes=epoch,class_counts=dict(used),
  taxonomy_classes_never_assigned=[t for t in tax if not any(t==u for u in used)],
  labels_not_in_taxonomy=[u for u in used if u not in tax],
  fast_mode=m["fast_mode"],reused=[k for k,v in m["execution_status"].items() if v.get("mode")=="reused_cached"])
ck=m["cuda_headline_kernels"]["data"].get("transpose_plq_kernel",[])
o["transpose_rows_mismatch_pct_in_section_labelled_MEASURED_HARDWARE"]=[r["exact_transpose_mismatch_pct"] for r in ck]
lk=m["cuda_headline_kernels"]["data"].get("lie_rolling_kv",[])
o["lie_rolling_kv_chunk_diff_max"]=max(r["chunk_vs_full_1step_max_diff"] for r in lk) if lk else None
print(json.dumps(o,indent=1));json.dump(o,open("exp72_master_benchmark_classes.result.json","w"),indent=1)
