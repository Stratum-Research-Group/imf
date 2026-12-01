# Vol IV exp83: arithmetic on the committed benchmark_results/multimodal_streaming_throughput.json (IMF d35ba31).
import json
j=json.load(open("/downloads/imf/benchmark_results/multimodal_streaming_throughput.json"))
r={}
r["tps_over_fps"]=round(j["throughput_tokens_per_sec"]/j["throughput_fps"],3)   # expect tokens_per_frame = 64
r["total_tokens_check"]=j["num_frames"]*j["tokens_per_frame"]==j["total_tokens"]
r["ms_per_frame_from_fps"]=round(1000/j["throughput_fps"],2)
r["mean_latency_ms"]=j["mean_latency_ms"]
r["gap_ms_wall_minus_timed"]=round(1000/j["throughput_fps"]-j["mean_latency_ms"],2)
r["p95_index_of_150"]=int(0.95*j["num_frames"])
r["fps_over_30_target"]=round(j["throughput_fps"]/30,2)
r["realtime_flag"]=j["realtime_satisfied"]
print(json.dumps(r,indent=1))
