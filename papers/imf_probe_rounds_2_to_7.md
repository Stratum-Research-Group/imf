# Probe Series (Rounds 2–7): MQAR, State Tracking, and Needle Retrieval

**Status:** Empirical Artifact Report (Derived Strictly from Committed JSON Traces)  
**Source Artifacts:** `benchmark_results/probe_round2_*.json` through `benchmark_results/probe_round7_*.json` (17 files)  
**Baseline Chance:** `0.0625` (`1 / 16`) for `mqar_pair` & `needle`; `0.0167` (`1 / 60`) for `cyct`; `0.0083` (`1 / 120`) for `s5t`  

---

## Scope & Provenance

Every number in this report is extracted directly from `results[<arm/task>]["agg"]` and `config` in the 17 committed `benchmark_results/probe_round*.json` files. For length- and distance-sweep arms, each length/distance metric is emitted on its own row with its own JSON path so the full decay curve is verified.

## `probe_round2_mqar_pair_easy.json`

- **Config:** `steps=2000`, `seeds=3`, `bs=64`, `var_hi=16`, `mqar_writes=6`, `mqar_keys=3`

| Arm / Task | Metric | Accuracy (mean ± sd) | `chance` | `state_floats` | `n_params` | `sec` | JSON Path |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `none/mqar_pair` | `acc_all` | 0.0636 ± 0.0031 | 0.0625 | 0 | 27024 | 38.92 | `probe_round2_mqar_pair_easy.json:results["none/mqar_pair"]["agg"]["acc_all"]` |
| `gdn/mqar_pair` | `acc_all` | 0.9934 ± 0.0008 | 0.0625 | 484 | 28626 | 180.23 | `probe_round2_mqar_pair_easy.json:results["gdn/mqar_pair"]["agg"]["acc_all"]` |
| `gdn2/mqar_pair` | `acc_all` | 0.9934 ± 0.0011 | 0.0625 | 484 | 31421 | 179.14 | `probe_round2_mqar_pair_easy.json:results["gdn2/mqar_pair"]["agg"]["acc_all"]` |
| `savg/mqar_pair` | `acc_all` | 0.5943 ± 0.0131 | 0.0625 | 512 | 27025 | 229.82 | `probe_round2_mqar_pair_easy.json:results["savg/mqar_pair"]["agg"]["acc_all"]` |
| `lie/mqar_pair` | `acc_all` | 0.7633 ± 0.0072 | 0.0625 | 512 | 39768 | 189.79 | `probe_round2_mqar_pair_easy.json:results["lie/mqar_pair"]["agg"]["acc_all"]` |
| `hrr/mqar_pair` | `acc_all` | 0.5636 ± 0.0219 | 0.0625 | 512 | 1399121 | 90.59 | `probe_round2_mqar_pair_easy.json:results["hrr/mqar_pair"]["agg"]["acc_all"]` |

## `probe_round2_mqar_pair_hard.json`

- **Config:** `steps=2000`, `seeds=3`, `bs=64`, `var_hi=16`, `mqar_writes=12`, `mqar_keys=6`

| Arm / Task | Metric | Accuracy (mean ± sd) | `chance` | `state_floats` | `n_params` | `sec` | JSON Path |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `none/mqar_pair` | `acc_all` | 0.0649 ± 0.0050 | 0.0625 | 0 | 27024 | 31.51 | `probe_round2_mqar_pair_hard.json:results["none/mqar_pair"]["agg"]["acc_all"]` |
| `gdn/mqar_pair` | `acc_all` | 0.9840 ± 0.0078 | 0.0625 | 484 | 28626 | 219.39 | `probe_round2_mqar_pair_hard.json:results["gdn/mqar_pair"]["agg"]["acc_all"]` |
| `gdn2/mqar_pair` | `acc_all` | 0.9937 ± 0.0011 | 0.0625 | 484 | 31421 | 272.52 | `probe_round2_mqar_pair_hard.json:results["gdn2/mqar_pair"]["agg"]["acc_all"]` |
| `savg/mqar_pair` | `acc_all` | 0.5918 ± 0.0077 | 0.0625 | 512 | 27025 | 254.00 | `probe_round2_mqar_pair_hard.json:results["savg/mqar_pair"]["agg"]["acc_all"]` |
| `lie/mqar_pair` | `acc_all` | 0.6524 ± 0.0039 | 0.0625 | 512 | 39768 | 242.70 | `probe_round2_mqar_pair_hard.json:results["lie/mqar_pair"]["agg"]["acc_all"]` |
| `hrr/mqar_pair` | `acc_all` | 0.3171 ± 0.0321 | 0.0625 | 512 | 1399121 | 85.82 | `probe_round2_mqar_pair_hard.json:results["hrr/mqar_pair"]["agg"]["acc_all"]` |

## `probe_round2_noerase_easy.json`

- **Config:** `steps=2000`, `seeds=3`, `bs=64`, `var_hi=16`, `mqar_writes=6`, `mqar_keys=3`

| Arm / Task | Metric | Accuracy (mean ± sd) | `chance` | `state_floats` | `n_params` | `sec` | JSON Path |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `gdn_noerase/mqar_pair` | `acc_all` | 0.8936 ± 0.0017 | 0.0625 | 484 | 28626 | 124.45 | `probe_round2_noerase_easy.json:results["gdn_noerase/mqar_pair"]["agg"]["acc_all"]` |

## `probe_round2_noerase_hard.json`

- **Config:** `steps=2000`, `seeds=3`, `bs=64`, `var_hi=16`, `mqar_writes=12`, `mqar_keys=6`

| Arm / Task | Metric | Accuracy (mean ± sd) | `chance` | `state_floats` | `n_params` | `sec` | JSON Path |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `gdn_noerase/mqar_pair` | `acc_all` | 0.8246 ± 0.0099 | 0.0625 | 484 | 28626 | 108.70 | `probe_round2_noerase_hard.json:results["gdn_noerase/mqar_pair"]["agg"]["acc_all"]` |

## `probe_round2_savgfast_easy.json`

- **Config:** `steps=2000`, `seeds=3`, `bs=64`, `var_hi=16`, `mqar_writes=6`, `mqar_keys=3`

| Arm / Task | Metric | Accuracy (mean ± sd) | `chance` | `state_floats` | `n_params` | `sec` | JSON Path |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `savg_fast/mqar_pair` | `acc_all` | 0.7978 ± 0.0039 | 0.0625 | 512 | 27025 | 104.06 | `probe_round2_savgfast_easy.json:results["savg_fast/mqar_pair"]["agg"]["acc_all"]` |

## `probe_round2_savgfast_hard.json`

- **Config:** `steps=2000`, `seeds=3`, `bs=64`, `var_hi=16`, `mqar_writes=12`, `mqar_keys=6`

| Arm / Task | Metric | Accuracy (mean ± sd) | `chance` | `state_floats` | `n_params` | `sec` | JSON Path |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `savg_fast/mqar_pair` | `acc_all` | 0.8156 ± 0.0081 | 0.0625 | 512 | 27025 | 157.80 | `probe_round2_savgfast_hard.json:results["savg_fast/mqar_pair"]["agg"]["acc_all"]` |

## `probe_round2_track.json`

- **Config:** `steps=1200`, `seeds=3`, `bs=64`, `var_hi=16`, `mqar_writes=12`, `mqar_keys=6`

| Arm / Task | Metric | Accuracy (mean ± sd) | `chance` | `state_floats` | `n_params` | `sec` | JSON Path |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `none/cyct` | `len16_all` | 0.0711 ± 0.0009 | 0.0167 | 0 | 12732 | 19.64 | `probe_round2_track.json:results["none/cyct"]["agg"]["len16_all"]` |
| `none/cyct` | `len32_all` | 0.0445 ± 0.0010 | 0.0167 | 0 | 12732 | 19.64 | `probe_round2_track.json:results["none/cyct"]["agg"]["len32_all"]` |
| `none/cyct` | `len64_all` | 0.0307 ± 0.0005 | 0.0167 | 0 | 12732 | 19.64 | `probe_round2_track.json:results["none/cyct"]["agg"]["len64_all"]` |
| `none/s5t` | `len16_all` | 0.0877 ± 0.0021 | 0.0083 | 0 | 16632 | 13.51 | `probe_round2_track.json:results["none/s5t"]["agg"]["len16_all"]` |
| `none/s5t` | `len32_all` | 0.0466 ± 0.0004 | 0.0083 | 0 | 16632 | 13.51 | `probe_round2_track.json:results["none/s5t"]["agg"]["len32_all"]` |
| `none/s5t` | `len64_all` | 0.0288 ± 0.0009 | 0.0083 | 0 | 16632 | 13.51 | `probe_round2_track.json:results["none/s5t"]["agg"]["len64_all"]` |
| `gdn/cyct` | `len16_all` | 0.4927 ± 0.0596 | 0.0167 | 484 | 14334 | 257.29 | `probe_round2_track.json:results["gdn/cyct"]["agg"]["len16_all"]` |
| `gdn/cyct` | `len32_all` | 0.2571 ± 0.0274 | 0.0167 | 484 | 14334 | 257.29 | `probe_round2_track.json:results["gdn/cyct"]["agg"]["len32_all"]` |
| `gdn/cyct` | `len64_all` | 0.1384 ± 0.0147 | 0.0167 | 484 | 14334 | 257.29 | `probe_round2_track.json:results["gdn/cyct"]["agg"]["len64_all"]` |
| `gdn/s5t` | `len16_all` | 0.2239 ± 0.0043 | 0.0083 | 484 | 18234 | 168.57 | `probe_round2_track.json:results["gdn/s5t"]["agg"]["len16_all"]` |
| `gdn/s5t` | `len32_all` | 0.1151 ± 0.0034 | 0.0083 | 484 | 18234 | 168.57 | `probe_round2_track.json:results["gdn/s5t"]["agg"]["len32_all"]` |
| `gdn/s5t` | `len64_all` | 0.0616 ± 0.0004 | 0.0083 | 484 | 18234 | 168.57 | `probe_round2_track.json:results["gdn/s5t"]["agg"]["len64_all"]` |
| `gdn2/cyct` | `len16_all` | 0.6836 ± 0.0963 | 0.0167 | 484 | 17129 | 154.90 | `probe_round2_track.json:results["gdn2/cyct"]["agg"]["len16_all"]` |
| `gdn2/cyct` | `len32_all` | 0.3552 ± 0.0497 | 0.0167 | 484 | 17129 | 154.90 | `probe_round2_track.json:results["gdn2/cyct"]["agg"]["len32_all"]` |
| `gdn2/cyct` | `len64_all` | 0.1855 ± 0.0267 | 0.0167 | 484 | 17129 | 154.90 | `probe_round2_track.json:results["gdn2/cyct"]["agg"]["len64_all"]` |
| `gdn2/s5t` | `len16_all` | 0.2303 ± 0.0096 | 0.0083 | 484 | 21029 | 152.07 | `probe_round2_track.json:results["gdn2/s5t"]["agg"]["len16_all"]` |
| `gdn2/s5t` | `len32_all` | 0.1203 ± 0.0066 | 0.0083 | 484 | 21029 | 152.07 | `probe_round2_track.json:results["gdn2/s5t"]["agg"]["len32_all"]` |
| `gdn2/s5t` | `len64_all` | 0.0646 ± 0.0023 | 0.0083 | 484 | 21029 | 152.07 | `probe_round2_track.json:results["gdn2/s5t"]["agg"]["len64_all"]` |
| `savg/cyct` | `len16_all` | 0.5730 ± 0.0444 | 0.0167 | 512 | 12733 | 230.91 | `probe_round2_track.json:results["savg/cyct"]["agg"]["len16_all"]` |
| `savg/cyct` | `len32_all` | 0.3015 ± 0.0272 | 0.0167 | 512 | 12733 | 230.91 | `probe_round2_track.json:results["savg/cyct"]["agg"]["len32_all"]` |
| `savg/cyct` | `len64_all` | 0.1598 ± 0.0158 | 0.0167 | 512 | 12733 | 230.91 | `probe_round2_track.json:results["savg/cyct"]["agg"]["len64_all"]` |
| `savg/s5t` | `len16_all` | 0.2236 ± 0.0072 | 0.0083 | 512 | 16633 | 180.00 | `probe_round2_track.json:results["savg/s5t"]["agg"]["len16_all"]` |
| `savg/s5t` | `len32_all` | 0.1166 ± 0.0045 | 0.0083 | 512 | 16633 | 180.00 | `probe_round2_track.json:results["savg/s5t"]["agg"]["len32_all"]` |
| `savg/s5t` | `len64_all` | 0.0630 ± 0.0021 | 0.0083 | 512 | 16633 | 180.00 | `probe_round2_track.json:results["savg/s5t"]["agg"]["len64_all"]` |
| `lie/cyct` | `len16_all` | 0.7602 ± 0.0535 | 0.0167 | 512 | 25476 | 160.07 | `probe_round2_track.json:results["lie/cyct"]["agg"]["len16_all"]` |
| `lie/cyct` | `len32_all` | 0.3859 ± 0.0278 | 0.0167 | 512 | 25476 | 160.07 | `probe_round2_track.json:results["lie/cyct"]["agg"]["len32_all"]` |
| `lie/cyct` | `len64_all` | 0.2009 ± 0.0130 | 0.0167 | 512 | 25476 | 160.07 | `probe_round2_track.json:results["lie/cyct"]["agg"]["len64_all"]` |
| `lie/s5t` | `len16_all` | 0.3438 ± 0.0035 | 0.0083 | 512 | 29376 | 166.78 | `probe_round2_track.json:results["lie/s5t"]["agg"]["len16_all"]` |
| `lie/s5t` | `len32_all` | 0.1764 ± 0.0026 | 0.0083 | 512 | 29376 | 166.78 | `probe_round2_track.json:results["lie/s5t"]["agg"]["len32_all"]` |
| `lie/s5t` | `len64_all` | 0.0927 ± 0.0020 | 0.0083 | 512 | 29376 | 166.78 | `probe_round2_track.json:results["lie/s5t"]["agg"]["len64_all"]` |
| `hrr/cyct` | `len16_all` | 0.9017 ± 0.0100 | 0.0167 | 512 | 1384829 | 48.67 | `probe_round2_track.json:results["hrr/cyct"]["agg"]["len16_all"]` |
| `hrr/cyct` | `len32_all` | 0.4694 ± 0.0038 | 0.0167 | 512 | 1384829 | 48.67 | `probe_round2_track.json:results["hrr/cyct"]["agg"]["len32_all"]` |
| `hrr/cyct` | `len64_all` | 0.2430 ± 0.0023 | 0.0167 | 512 | 1384829 | 48.67 | `probe_round2_track.json:results["hrr/cyct"]["agg"]["len64_all"]` |
| `hrr/s5t` | `len16_all` | 0.4742 ± 0.0142 | 0.0083 | 512 | 1388729 | 47.23 | `probe_round2_track.json:results["hrr/s5t"]["agg"]["len16_all"]` |
| `hrr/s5t` | `len32_all` | 0.2478 ± 0.0059 | 0.0083 | 512 | 1388729 | 47.23 | `probe_round2_track.json:results["hrr/s5t"]["agg"]["len32_all"]` |
| `hrr/s5t` | `len64_all` | 0.1272 ± 0.0014 | 0.0083 | 512 | 1388729 | 47.23 | `probe_round2_track.json:results["hrr/s5t"]["agg"]["len64_all"]` |

## `probe_round3_savg_hard.json`

- **Config:** `steps=2000`, `seeds=3`, `bs=64`, `var_hi=16`, `mqar_writes=12`, `mqar_keys=6`

| Arm / Task | Metric | Accuracy (mean ± sd) | `chance` | `state_floats` | `n_params` | `sec` | JSON Path |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `savg@0.95:0.9/mqar_pair` | `acc_all` | 0.7487 ± 0.0128 | 0.0625 | 512 | 27025 | 163.67 | `probe_round3_savg_hard.json:results["savg@0.95:0.9/mqar_pair"]["agg"]["acc_all"]` |
| `savg@0.8:0.6/mqar_pair` | `acc_all` | 0.7630 ± 0.0067 | 0.0625 | 512 | 27025 | 162.84 | `probe_round3_savg_hard.json:results["savg@0.8:0.6/mqar_pair"]["agg"]["acc_all"]` |
| `savg@0.7:0.5/mqar_pair` | `acc_all` | 0.6769 ± 0.0117 | 0.0625 | 512 | 27025 | 139.94 | `probe_round3_savg_hard.json:results["savg@0.7:0.5/mqar_pair"]["agg"]["acc_all"]` |
| `savg_learn/mqar_pair` | `acc_all` | 0.8258 ± 0.0039 | 0.0625 | 512 | 27155 | 106.76 | `probe_round3_savg_hard.json:results["savg_learn/mqar_pair"]["agg"]["acc_all"]` |

## `probe_round3_savg_ret.json`

- **Config:** `steps=2000`, `seeds=3`, `bs=64`, `var_hi=16`, `mqar_writes=12`, `mqar_keys=12`

| Arm / Task | Metric | Accuracy (mean ± sd) | `chance` | `state_floats` | `n_params` | `sec` | JSON Path |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `savg/mqar_pair` | `acc_all` | 0.7706 ± 0.0064 | 0.0625 | 512 | 27025 | 153.12 | `probe_round3_savg_ret.json:results["savg/mqar_pair"]["agg"]["acc_all"]` |
| `savg@0.95:0.9/mqar_pair` | `acc_all` | 0.8618 ± 0.0122 | 0.0625 | 512 | 27025 | 142.01 | `probe_round3_savg_ret.json:results["savg@0.95:0.9/mqar_pair"]["agg"]["acc_all"]` |
| `savg_fast/mqar_pair` | `acc_all` | 0.8476 ± 0.0067 | 0.0625 | 512 | 27025 | 159.27 | `probe_round3_savg_ret.json:results["savg_fast/mqar_pair"]["agg"]["acc_all"]` |
| `savg@0.8:0.6/mqar_pair` | `acc_all` | 0.6847 ± 0.0098 | 0.0625 | 512 | 27025 | 147.10 | `probe_round3_savg_ret.json:results["savg@0.8:0.6/mqar_pair"]["agg"]["acc_all"]` |
| `savg@0.7:0.5/mqar_pair` | `acc_all` | 0.5412 ± 0.0244 | 0.0625 | 512 | 27025 | 192.08 | `probe_round3_savg_ret.json:results["savg@0.7:0.5/mqar_pair"]["agg"]["acc_all"]` |
| `savg_learn/mqar_pair` | `acc_all` | 0.8761 ± 0.0069 | 0.0625 | 512 | 27155 | 141.63 | `probe_round3_savg_ret.json:results["savg_learn/mqar_pair"]["agg"]["acc_all"]` |
| `gdn/mqar_pair` | `acc_all` | 0.9784 ± 0.0077 | 0.0625 | 484 | 28626 | 181.46 | `probe_round3_savg_ret.json:results["gdn/mqar_pair"]["agg"]["acc_all"]` |
| `gdn_noerase/mqar_pair` | `acc_all` | 0.8742 ± 0.0035 | 0.0625 | 484 | 28626 | 111.38 | `probe_round3_savg_ret.json:results["gdn_noerase/mqar_pair"]["agg"]["acc_all"]` |

## `probe_round4_needle_a.json`

- **Config:** `steps=3000`, `seeds=3`, `bs=32`, `var_hi=16`, `mqar_writes=12`, `mqar_keys=6`

| Arm / Task | Metric | Accuracy (mean ± sd) | `chance` | `state_floats` | `n_params` | `sec` | JSON Path |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `savg/needle` | `dist8` | 0.8724 ± 0.0645 | 0.0625 | 512 | 27089 | 1582.92 | `probe_round4_needle_a.json:results["savg/needle"]["agg"]["dist8"]` |
| `savg/needle` | `dist32` | 0.8249 ± 0.0581 | 0.0625 | 512 | 27089 | 1582.92 | `probe_round4_needle_a.json:results["savg/needle"]["agg"]["dist32"]` |
| `savg/needle` | `dist64` | 0.7135 ± 0.0166 | 0.0625 | 512 | 27089 | 1582.92 | `probe_round4_needle_a.json:results["savg/needle"]["agg"]["dist64"]` |
| `savg/needle` | `dist128` | 0.3607 ± 0.0164 | 0.0625 | 512 | 27089 | 1582.92 | `probe_round4_needle_a.json:results["savg/needle"]["agg"]["dist128"]` |
| `savg@0.95:0.9/needle` | `dist8` | 0.4870 ± 0.0686 | 0.0625 | 512 | 27089 | 1706.97 | `probe_round4_needle_a.json:results["savg@0.95:0.9/needle"]["agg"]["dist8"]` |
| `savg@0.95:0.9/needle` | `dist32` | 0.3646 ± 0.0207 | 0.0625 | 512 | 27089 | 1706.97 | `probe_round4_needle_a.json:results["savg@0.95:0.9/needle"]["agg"]["dist32"]` |
| `savg@0.95:0.9/needle` | `dist64` | 0.1061 ± 0.0244 | 0.0625 | 512 | 27089 | 1706.97 | `probe_round4_needle_a.json:results["savg@0.95:0.9/needle"]["agg"]["dist64"]` |
| `savg@0.95:0.9/needle` | `dist128` | 0.0566 ± 0.0068 | 0.0625 | 512 | 27089 | 1706.97 | `probe_round4_needle_a.json:results["savg@0.95:0.9/needle"]["agg"]["dist128"]` |
| `savg_fast/needle` | `dist8` | 0.2969 ± 0.0365 | 0.0625 | 512 | 27089 | 1529.97 | `probe_round4_needle_a.json:results["savg_fast/needle"]["agg"]["dist8"]` |
| `savg_fast/needle` | `dist32` | 0.1185 ± 0.0185 | 0.0625 | 512 | 27089 | 1529.97 | `probe_round4_needle_a.json:results["savg_fast/needle"]["agg"]["dist32"]` |
| `savg_fast/needle` | `dist64` | 0.0651 ± 0.0079 | 0.0625 | 512 | 27089 | 1529.97 | `probe_round4_needle_a.json:results["savg_fast/needle"]["agg"]["dist64"]` |
| `savg_fast/needle` | `dist128` | 0.0664 ± 0.0085 | 0.0625 | 512 | 27089 | 1529.97 | `probe_round4_needle_a.json:results["savg_fast/needle"]["agg"]["dist128"]` |

## `probe_round4_needle_b.json`

- **Config:** `steps=3000`, `seeds=3`, `bs=32`, `var_hi=16`, `mqar_writes=12`, `mqar_keys=6`

| Arm / Task | Metric | Accuracy (mean ± sd) | `chance` | `state_floats` | `n_params` | `sec` | JSON Path |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `savg_learn/needle` | `dist8` | 0.8926 ± 0.0325 | 0.0625 | 512 | 27219 | 1148.06 | `probe_round4_needle_b.json:results["savg_learn/needle"]["agg"]["dist8"]` |
| `savg_learn/needle` | `dist32` | 0.8385 ± 0.0144 | 0.0625 | 512 | 27219 | 1148.06 | `probe_round4_needle_b.json:results["savg_learn/needle"]["agg"]["dist32"]` |
| `savg_learn/needle` | `dist64` | 0.7650 ± 0.0354 | 0.0625 | 512 | 27219 | 1148.06 | `probe_round4_needle_b.json:results["savg_learn/needle"]["agg"]["dist64"]` |
| `savg_learn/needle` | `dist128` | 0.5339 ± 0.0260 | 0.0625 | 512 | 27219 | 1148.06 | `probe_round4_needle_b.json:results["savg_learn/needle"]["agg"]["dist128"]` |
| `gdn/needle` | `dist8` | 0.9108 ± 0.0556 | 0.0625 | 484 | 28690 | 1278.36 | `probe_round4_needle_b.json:results["gdn/needle"]["agg"]["dist8"]` |
| `gdn/needle` | `dist32` | 0.8783 ± 0.0591 | 0.0625 | 484 | 28690 | 1278.36 | `probe_round4_needle_b.json:results["gdn/needle"]["agg"]["dist32"]` |
| `gdn/needle` | `dist64` | 0.8190 ± 0.0760 | 0.0625 | 484 | 28690 | 1278.36 | `probe_round4_needle_b.json:results["gdn/needle"]["agg"]["dist64"]` |
| `gdn/needle` | `dist128` | 0.7194 ± 0.1031 | 0.0625 | 484 | 28690 | 1278.36 | `probe_round4_needle_b.json:results["gdn/needle"]["agg"]["dist128"]` |
| `gdn_noerase/needle` | `dist8` | 0.9355 ± 0.0198 | 0.0625 | 484 | 28690 | 883.10 | `probe_round4_needle_b.json:results["gdn_noerase/needle"]["agg"]["dist8"]` |
| `gdn_noerase/needle` | `dist32` | 0.9271 ± 0.0352 | 0.0625 | 484 | 28690 | 883.10 | `probe_round4_needle_b.json:results["gdn_noerase/needle"]["agg"]["dist32"]` |
| `gdn_noerase/needle` | `dist64` | 0.8776 ± 0.0444 | 0.0625 | 484 | 28690 | 883.10 | `probe_round4_needle_b.json:results["gdn_noerase/needle"]["agg"]["dist64"]` |
| `gdn_noerase/needle` | `dist128` | 0.6699 ± 0.0326 | 0.0625 | 484 | 28690 | 883.10 | `probe_round4_needle_b.json:results["gdn_noerase/needle"]["agg"]["dist128"]` |

## `probe_round5_needle_long.json`

- **Config:** `steps=20000`, `seeds=3`, `bs=32`, `var_hi=16`, `mqar_writes=12`, `mqar_keys=6`
- **Needle Config:** `needle_train_hi=256`, `needle_eval=32,128,256,512`

| Arm / Task | Metric | Accuracy (mean ± sd) | `chance` | `state_floats` | `n_params` | `sec` | JSON Path |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `savg/needle` | `dist32` | 0.9648 ± 0.0404 | 0.0625 | 512 | 27089 | 415.13 | `probe_round5_needle_long.json:results["savg/needle"]["agg"]["dist32"]` |
| `savg/needle` | `dist128` | 0.9082 ± 0.0479 | 0.0625 | 512 | 27089 | 415.13 | `probe_round5_needle_long.json:results["savg/needle"]["agg"]["dist128"]` |
| `savg/needle` | `dist256` | 0.5801 ± 0.0542 | 0.0625 | 512 | 27089 | 415.13 | `probe_round5_needle_long.json:results["savg/needle"]["agg"]["dist256"]` |
| `savg/needle` | `dist512` | 0.2461 ± 0.0238 | 0.0625 | 512 | 27089 | 415.13 | `probe_round5_needle_long.json:results["savg/needle"]["agg"]["dist512"]` |
| `savg_learn_k/needle` | `dist32` | 1.0000 ± 0.0000 | 0.0625 | 512 | 27219 | 343.47 | `probe_round5_needle_long.json:results["savg_learn_k/needle"]["agg"]["dist32"]` |
| `savg_learn_k/needle` | `dist128` | 0.9915 ± 0.0060 | 0.0625 | 512 | 27219 | 343.47 | `probe_round5_needle_long.json:results["savg_learn_k/needle"]["agg"]["dist128"]` |
| `savg_learn_k/needle` | `dist256` | 0.9427 ± 0.0226 | 0.0625 | 512 | 27219 | 343.47 | `probe_round5_needle_long.json:results["savg_learn_k/needle"]["agg"]["dist256"]` |
| `savg_learn_k/needle` | `dist512` | 0.6868 ± 0.0587 | 0.0625 | 512 | 27219 | 343.47 | `probe_round5_needle_long.json:results["savg_learn_k/needle"]["agg"]["dist512"]` |

## `probe_round6_erase_hard.json`

- **Config:** `steps=2000`, `seeds=3`, `bs=64`, `var_hi=16`, `mqar_writes=12`, `mqar_keys=6`
- **Needle Config:** `needle_train_hi=64`, `needle_eval=8,32,64,128`

| Arm / Task | Metric | Accuracy (mean ± sd) | `chance` | `state_floats` | `n_params` | `sec` | JSON Path |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `savg_learn_k/mqar_pair` | `acc_all` | 0.8258 ± 0.0039 | 0.0625 | 512 | 27155 | 15.33 | `probe_round6_erase_hard.json:results["savg_learn_k/mqar_pair"]["agg"]["acc_all"]` |
| `savg_learn_erase/mqar_pair` | `acc_all` | 0.9862 ± 0.0033 | 0.0625 | 512 | 27220 | 120.57 | `probe_round6_erase_hard.json:results["savg_learn_erase/mqar_pair"]["agg"]["acc_all"]` |
| `gdn/mqar_pair` | `acc_all` | 0.9840 ± 0.0078 | 0.0625 | 484 | 28626 | 81.01 | `probe_round6_erase_hard.json:results["gdn/mqar_pair"]["agg"]["acc_all"]` |

## `probe_round6_erase_ret.json`

- **Config:** `steps=2000`, `seeds=3`, `bs=64`, `var_hi=16`, `mqar_writes=12`, `mqar_keys=12`
- **Needle Config:** `needle_train_hi=64`, `needle_eval=8,32,64,128`

| Arm / Task | Metric | Accuracy (mean ± sd) | `chance` | `state_floats` | `n_params` | `sec` | JSON Path |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `savg_learn_k/mqar_pair` | `acc_all` | 0.8761 ± 0.0069 | 0.0625 | 512 | 27155 | 15.25 | `probe_round6_erase_ret.json:results["savg_learn_k/mqar_pair"]["agg"]["acc_all"]` |
| `savg_learn_erase/mqar_pair` | `acc_all` | 0.9810 ± 0.0052 | 0.0625 | 512 | 27220 | 125.23 | `probe_round6_erase_ret.json:results["savg_learn_erase/mqar_pair"]["agg"]["acc_all"]` |
| `gdn/mqar_pair` | `acc_all` | 0.9784 ± 0.0077 | 0.0625 | 484 | 28626 | 82.77 | `probe_round6_erase_ret.json:results["gdn/mqar_pair"]["agg"]["acc_all"]` |

## `probe_round7_real_mqar_hard.json`

- **Config:** `steps=2000`, `seeds=3`, `bs=64`, `var_hi=16`, `mqar_writes=12`, `mqar_keys=6`
- **Needle Config:** `needle_train_hi=64`, `needle_eval=8,32,64,128`

| Arm / Task | Metric | Accuracy (mean ± sd) | `chance` | `state_floats` | `n_params` | `sec` | JSON Path |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `mh_const/mqar_pair` | `acc_all` | 0.6221 ± 0.0123 | 0.0625 | 2048 | 44448 | 24.24 | `probe_round7_real_mqar_hard.json:results["mh_const/mqar_pair"]["agg"]["acc_all"]` |
| `mh_pt/mqar_pair` | `acc_all` | 0.8548 ± 0.0053 | 0.0625 | 2048 | 44968 | 22.19 | `probe_round7_real_mqar_hard.json:results["mh_pt/mqar_pair"]["agg"]["acc_all"]` |
| `mh_pt_erase/mqar_pair` | `acc_all` | 0.9823 ± 0.0040 | 0.0625 | 2048 | 45228 | 24.08 | `probe_round7_real_mqar_hard.json:results["mh_pt_erase/mqar_pair"]["agg"]["acc_all"]` |
| `gdn/mqar_pair` | `acc_all` | 0.9840 ± 0.0078 | 0.0625 | 484 | 28626 | 80.30 | `probe_round7_real_mqar_hard.json:results["gdn/mqar_pair"]["agg"]["acc_all"]` |

## `probe_round7_real_mqar_ret.json`

- **Config:** `steps=2000`, `seeds=3`, `bs=64`, `var_hi=16`, `mqar_writes=12`, `mqar_keys=12`
- **Needle Config:** `needle_train_hi=64`, `needle_eval=8,32,64,128`

| Arm / Task | Metric | Accuracy (mean ± sd) | `chance` | `state_floats` | `n_params` | `sec` | JSON Path |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `mh_const/mqar_pair` | `acc_all` | 0.7864 ± 0.0077 | 0.0625 | 2048 | 44448 | 23.87 | `probe_round7_real_mqar_ret.json:results["mh_const/mqar_pair"]["agg"]["acc_all"]` |
| `mh_pt/mqar_pair` | `acc_all` | 0.9035 ± 0.0027 | 0.0625 | 2048 | 44968 | 18.77 | `probe_round7_real_mqar_ret.json:results["mh_pt/mqar_pair"]["agg"]["acc_all"]` |
| `mh_pt_erase/mqar_pair` | `acc_all` | 0.9749 ± 0.0051 | 0.0625 | 2048 | 45228 | 24.91 | `probe_round7_real_mqar_ret.json:results["mh_pt_erase/mqar_pair"]["agg"]["acc_all"]` |
| `gdn/mqar_pair` | `acc_all` | 0.9784 ± 0.0077 | 0.0625 | 484 | 28626 | 75.46 | `probe_round7_real_mqar_ret.json:results["gdn/mqar_pair"]["agg"]["acc_all"]` |

## `probe_round7_real_needle.json`

- **Config:** `steps=20000`, `seeds=3`, `bs=32`, `var_hi=16`, `mqar_writes=12`, `mqar_keys=6`
- **Needle Config:** `needle_train_hi=256`, `needle_eval=32,128,256,512`

| Arm / Task | Metric | Accuracy (mean ± sd) | `chance` | `state_floats` | `n_params` | `sec` | JSON Path |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `mh_const/needle` | `dist32` | 0.0547 ± 0.0052 | 0.0625 | 2048 | 44512 | 226.12 | `probe_round7_real_needle.json:results["mh_const/needle"]["agg"]["dist32"]` |
| `mh_const/needle` | `dist128` | 0.0534 ± 0.0049 | 0.0625 | 2048 | 44512 | 226.12 | `probe_round7_real_needle.json:results["mh_const/needle"]["agg"]["dist128"]` |
| `mh_const/needle` | `dist256` | 0.0677 ± 0.0158 | 0.0625 | 2048 | 44512 | 226.12 | `probe_round7_real_needle.json:results["mh_const/needle"]["agg"]["dist256"]` |
| `mh_const/needle` | `dist512` | 0.0658 ± 0.0088 | 0.0625 | 2048 | 44512 | 226.12 | `probe_round7_real_needle.json:results["mh_const/needle"]["agg"]["dist512"]` |
| `mh_pt/needle` | `dist32` | 0.3561 ± 0.5086 | 0.0625 | 2048 | 45032 | 279.45 | `probe_round7_real_needle.json:results["mh_pt/needle"]["agg"]["dist32"]` |
| `mh_pt/needle` | `dist128` | 0.3561 ± 0.5019 | 0.0625 | 2048 | 45032 | 279.45 | `probe_round7_real_needle.json:results["mh_pt/needle"]["agg"]["dist128"]` |
| `mh_pt/needle` | `dist256` | 0.3346 ± 0.4731 | 0.0625 | 2048 | 45032 | 279.45 | `probe_round7_real_needle.json:results["mh_pt/needle"]["agg"]["dist256"]` |
| `mh_pt/needle` | `dist512` | 0.2663 ± 0.3631 | 0.0625 | 2048 | 45032 | 279.45 | `probe_round7_real_needle.json:results["mh_pt/needle"]["agg"]["dist512"]` |
| `mh_pt_erase/needle` | `dist32` | 1.0000 ± 0.0000 | 0.0625 | 2048 | 45292 | 269.31 | `probe_round7_real_needle.json:results["mh_pt_erase/needle"]["agg"]["dist32"]` |
| `mh_pt_erase/needle` | `dist128` | 0.9987 ± 0.0023 | 0.0625 | 2048 | 45292 | 269.31 | `probe_round7_real_needle.json:results["mh_pt_erase/needle"]["agg"]["dist128"]` |
| `mh_pt_erase/needle` | `dist256` | 0.9531 ± 0.0085 | 0.0625 | 2048 | 45292 | 269.31 | `probe_round7_real_needle.json:results["mh_pt_erase/needle"]["agg"]["dist256"]` |
| `mh_pt_erase/needle` | `dist512` | 0.7129 ± 0.0493 | 0.0625 | 2048 | 45292 | 269.31 | `probe_round7_real_needle.json:results["mh_pt_erase/needle"]["agg"]["dist512"]` |
