# Vol IV exp82: arithmetic on scripts/benchmark_concurrent_api.py (P95 rule) and the committed first_token_cold_start.json (IMF d35ba31).
import statistics,json
res={}
# benchmark_concurrent_api.py line 71: p95 = quantiles(latencies, n=20)[18] if len(latencies) >= 20 else max(latencies)
# requests per level = 2 * concurrency (line 57)
for c in (1,4,8,16):
    n=2*c;l=list(range(1,n+1))
    res[f"c{c}"]={"requests":n,"p95_is":"quantile" if n>=20 else "max"}
j=json.load(open("/downloads/imf/benchmark_results/first_token_cold_start.json"))
res["ratio_recomputed"]=round(j["cold_start_ttft_ms"]/j["warm_mean_ttft_ms"],2);res["ratio_in_file"]=j["cold_to_warm_ratio"]
res["cold_samples"]=1;res["warm_samples"]=j["iterations"];res["model_id"]=j["model_id"]
res["recorded_commit_in_clone"]=False
print(json.dumps(res,indent=1))
