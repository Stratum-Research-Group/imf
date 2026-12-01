# Vol IV exp84: arithmetic on committed docs/VRAM_SWAPPER_LATENCY_REPORT.json (IMF d35ba31).
import json
j=json.load(open("/downloads/imf/docs/VRAM_SWAPPER_LATENCY_REPORT.json"))
r={}
for b in j["benchmarks"]:
    mb=b["layer_size_mb"]
    n=b["model"]
    r[n]={
     "gib_per_s_prealloc":round(mb/1024/(b["prealloc_pinned_mean_ms"]/1000),2),
     "file_payload_mb":min(mb,16.0),
     "file_gib_per_s_if_16mb":round(min(mb,16.0)/1024/(b["file_to_dev_mean_ms"]/1000),2),
     "file_ms_vs_prealloc_ms":round(b["file_to_dev_mean_ms"]/b["prealloc_pinned_mean_ms"],2),
     "payload_ratio_file_to_layer":round(min(mb,16.0)/mb,3),
     "active_window_mb_if_4_layers":4*mb,
     "peak_equals_one_layer":b["peak_vram_used_mb"]==mb}
print(json.dumps(r,indent=1))
