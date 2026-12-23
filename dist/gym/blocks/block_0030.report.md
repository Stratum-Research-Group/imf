# Calibration block 0030 (calib-20261223-1)

| field | value |
|---|---|
| status | `FAILED_GATE` |
| failure_stage | `G3` |
| kernel_invocation | `batch:20` |
| host | `AMD Ryzen 5 7600X 6-Core Processor, 12C, 62.0GB, Linux 7.3.6-17-omarchy, NVIDIA GeForce RTX 5060 Ti` |
| commit | `25573e9b96633c9a8ebeac566c2a48532586b1b6` |
| toolchain | `leanprover/lean4:v4.33.1` |
| mathlib_rev | `ed9fbcda657f5b5e8138ad33d23362a8eeec28bbcc6db70bd06d5df896887ff1` |
| gate_version | `gym-gate/1+axioms=Classical.choice|Quot.sound|propext` |
| statement_set | `/home/akarta/Projects/0.WiP/IMF/dist/gym/statements/mathlib-rederivation-calib-20261223.jsonl` |
| statement_set_sha256 | `ed3fb24c55a46769682317a8537f5d5979ffdd820ca998072acb0e3beaa6bbcf` |
| started_at | `2026-12-23T19:39:48+0200` |
| finished_at | `2026-12-23T19:45:41+0200` |
| elapsed_seconds | `344.3` |

## Records

| | |
|---|---|
| attempted | 200 |
| passed (G1-G7, sealed) | 8 |
| failed | 192 |
| needs review (G6) | 0 |
| controls rejected (G8) | 3 of 3 |

Failures by stage (the failing stage is kept, not dropped):

| stage | records |
|---|---|
| G2 | 6 |
| G3 | 186 |

First failing records:

- rec 000, G3: (lean.synthInstanceFailed): failed to synthesize instance of type class
- rec 001, G3: unsolved goals
- rec 002, G3: unsolved goals
- rec 003, G3: unsolved goals
- rec 004, G3: typeclass instance problem is stuck
- rec 005, G3: unsolved goals
- rec 006, G3: don't know how to synthesize implicit argument `α`
- rec 007, G3: unsolved goals
- rec 008, G3: unsolved goals
- rec 009, G3: unsolved goals
- rec 010, G3: `gym_calib_014_battery` has already been declared
- rec 011, G3: `gym_calib_016_battery` has already been declared
- rec 012, G3: unsolved goals
- rec 013, G3: unsolved goals
- rec 014, G3: unsolved goals

## Calibration verdicts (protocol 6.3)

| | | |
|---|---|---|
| C1, statements already closed by decide/norm_num/rfl | 6 of 200 | FAIL: the statement source is wrong, not the prover |
| C3, controls rejected | 3 of 3 | pass |
| C2, throughput | see below | measured, no pass/fail |

C1's bar in the protocol is fewer than 5 trivial statements in 200. A block smaller than 200
reports the count and no verdict, because the same fraction of a small block is not the same test.

## Rate

| | |
|---|---|
| wall clock | 344.3 s |
| pass rate | 4.0% (8 of 200) |
| measured declarations per hour | 83.65 |
| passed per hour of gate time (sum of per-record elapsed_ms) | 0.00 |
| projected per 24 h | 2007.6 |
| projected per 8 h working day | 669.2 |
| 32,000,000,000 at that rate | 15939430.2 days (43669.7 years) |

Arithmetic: per_day = rate_per_hour x 24; days_to_32b = 32,000,000,000 / per_day; years = days / 365. One machine, one process at a time, no parallelism assumed.

## Cost of one record

| | |
|---|---|
| per-record mean | 0 ms |
| per-record median | 0 ms |
| per-record min / max | 0 / 0 ms |
| imports alone (median of 3 runs) | 4229 ms |
| peak RSS of one kernel invocation | 4628 MB |
| record timeout | 120.0 s |

## One process instead of one process per record

| | |
|---|---|
| statements in the probe | 20 |
| one-process wall clock | 9309 ms |
| the same statements one process each (mean x n) | 0 ms |
| saving | 0.0x |

The probe is not a sealed block: per-statement status comes from error attribution, and a
block needs a per-record exit code (protocol 3.4). `lean` accepts one file per process,
which is why the gate runs one process per record.

## What this number is, and is not

- It is the **Mathlib re-derivation rate** on this host: statements lifted from Mathlib at
  the pinned revision with the proof removed, closed by a fixed tactic battery.
- It is not a rate for architectural claims authored from IMF or WEFT (protocol 7.1 c);
  those are search-limited, not gate-limited, and no measurement here covers them.
- Proofs here are battery closures, so every sealed record is `proof_class: tactic`. The
  sample's difficulty is not graded beyond G2 rejecting what `decide`/`norm_num`/`rfl` close.
- Nothing in this report is authored: every rate comes from the per-record `elapsed_ms`.

## Reproduce

```
python3 scripts/gym_freeze.py --count 200        # writes the statement set and its digest
python3 scripts/gym_calibration.py --count 200   # runs the gate over the frozen set
```

