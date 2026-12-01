# Vol IV exp88: re-derive benchmark_results/blackwell_sm120_telemetry_complete.json from the two committed source JSONs
# using the selection rules in scripts/benchmark_blackwell_suite.py (d35ba31), and diff it against the committed file. Read-only.
import json,os
R="/downloads/imf/benchmark_results/"
c=json.load(open(R+"forensic_cuda_kernels.json")); d=json.load(open(R+"forensic_dma_storage.json")); t=json.load(open(R+"blackwell_sm120_telemetry_complete.json"))
lie=next((x for x in c["lie_rolling_kv"] if x["B"]==1),c["lie_rolling_kv"][0])
m1=next((x for x in c["leech_mope_64x24_kernel"] if x["batch"]==1),c["leech_mope_64x24_kernel"][0])
m4=next((x for x in c["leech_mope_64x24_kernel"] if x["batch"]==4096),c["leech_mope_64x24_kernel"][-1])
plq=c["plq_gemm_vs_cublas_fp16"][-1]; fp4=c["fp4_plq_kernel"][-1]
p=d["pcie_and_gddr7_ceilings"]; e=d["end_to_end_nvme_and_tmpfs_to_vram"]
exp={"lie":{"gpu_us":lie["full_gpu_us"],"host_us":lie["full_host_us"],"drift":lie["drift_1000steps_pct"]},
 "mope":{"b1":m1["gpu_us"],"b4096":m4["gpu_us"],"mismatch":m1["argmin_mismatches_in_256"]},
 "plq":{"gflops":plq["plq_gflops"],"cublas":plq["cublas_fp16_tflops"],"slow":plq["slowdown_vs_cublas"],"fp4":fp4["gflops"]},
 "dma":{"iour":e["tierD_nvme_odirect_iouring_reg_qd8"]["gbps"],"pread":e["tierC_cold_nvme_odirect_pread_2xbuf_h2d_256mib"]["gbps"],"warm":e["tierB_warm_cache_pread_pinned_h2d_256mib"]["gbps"],"cufile":e["tierE_libcufile_nvme_256mib"]["gbps"],"nvfs":e["tierE_libcufile_nvme_256mib"]["nvidia_fs_loaded"],"compat":e["tierE_libcufile_nvme_256mib"]["compat_mode_flag"]}}
b=t["benchmarks"]
got={"lie":{"gpu_us":b["lie_rolling_kv_cache"]["gpu_execution_us"],"host_us":b["lie_rolling_kv_cache"]["host_wall_us"],"drift":b["lie_rolling_kv_cache"]["frobenius_drift_1000_steps_pct"]},
 "mope":{"b1":b["leech_lattice_mope_routing"]["b1_gpu_latency_us"],"b4096":b["leech_lattice_mope_routing"]["b4096_gpu_latency_us"],"mismatch":b["leech_lattice_mope_routing"]["argmin_mismatches"]},
 "plq":{"gflops":b["plq_and_fp4_simt_gemm"]["plq_gemm_2048x4096x2048_gflops"],"cublas":b["plq_and_fp4_simt_gemm"]["cublas_fp16_2048x4096x2048_tflops"],"slow":b["plq_and_fp4_simt_gemm"]["plq_slowdown_vs_cublas"],"fp4":b["plq_and_fp4_simt_gemm"]["fp4_plq_2048x4096x2048_gflops"]},
 "dma":{"iour":b["iouring_and_nvme_dma_streamer"]["cold_nvme_odirect_iouring_reg_qd8_to_vram_gb_s"],"pread":b["iouring_and_nvme_dma_streamer"]["cold_nvme_odirect_pread_2buf_to_vram_gb_s"],"warm":b["iouring_and_nvme_dma_streamer"]["warm_pagecache_pread_pinned_to_vram_gb_s"],"cufile":b["iouring_and_nvme_dma_streamer"]["libcufile_256mib_gb_s"],"nvfs":b["iouring_and_nvme_dma_streamer"]["libcufile_nvidia_fs_loaded"],"compat":b["iouring_and_nvme_dma_streamer"]["libcufile_compat_mode"]}}
res={"match":exp==got,"derived":exp,"committed":got if exp!=got else "same",
 "tags":sorted({v.get("measurement_class") for v in b.values()}|{t["measurement_class"]}),
 "B1_present":any(x["B"]==1 for x in c["lie_rolling_kv"]),"batch1_present":any(x["batch"]==1 for x in c["leech_mope_64x24_kernel"]),"batch4096_present":any(x["batch"]==4096 for x in c["leech_mope_64x24_kernel"]),
 "plq_last_is_2048x4096x2048":{k:v for k,v in plq.items() if k in("M","N","K","m","n","k","shape")},
 "fp4_last":{k:v for k,v in fp4.items() if k in("M","N","K","m","n","k","shape")}}
print(json.dumps(res,indent=1))
