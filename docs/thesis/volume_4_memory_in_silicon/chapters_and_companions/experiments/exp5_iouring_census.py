#!/usr/bin/env python3
"""Vol IV - run record IVX-5: token census over csrc/fused_iouring_*.cpp.
Static text search only; nothing is compiled or run. Usage: exp5_iouring_census.py <csrc dir>"""
import glob, json, os, re, sys
d = sys.argv[1] if len(sys.argv) > 1 else "/downloads/imf/csrc"
files = sorted(glob.glob(os.path.join(d, "fused_iouring_*.cpp")))
T = {f: open(f, errors="replace").read() for f in files}
has = lambda f, pat: re.search(pat, T[f]) is not None
head = lambda f: "\n".join(T[f].splitlines()[:12])
Q = [f for f in files if has(f, r"io_uring_queue_init|io_uring_setup")]
NOTOK = [f for f in files if not has(f, r"io_uring_queue_init|io_uring_setup|IORING")]
SIM = [f for f in files if re.search("simulat", T[f], re.I)]
VER = [f for f in files if "verified = 1" in T[f]]
ENTER = r"io_uring_enter|io_uring_submit|IORING_OP_"
TEST = r"if.*verified|verified ==|verified &&"
r = {
 "files": len(files),
 "total_lines": sum(len(T[f].splitlines()) for f in files),
 "queue_init_or_setup": len(Q),
 "mention_liburing": sum(has(f, "liburing") for f in files),
 "no_ring_token": len(NOTOK),
 "simulat": len(SIM),
 "simulat_and_no_ring_token": len(set(SIM) & set(NOTOK)),
 "simulat_without_queue_init": sum(f not in Q for f in SIM),
 "simulat_with_Production_header": sum(bool(re.search("production", head(f), re.I)) for f in SIM),
 "Production_header_all": sum(bool(re.search("production", head(f), re.I)) for f in files),
 "ring_files_without_enter_submit_op": sum(not has(f, ENTER) for f in Q),
 "verified_eq_1_files": len(VER),
 "verified_eq_1_without_enter_submit_op": sum(not has(f, ENTER) for f in VER),
 "verified_eq_1_never_tested": sum(not has(f, TEST) for f in VER),
 "motivic_in_filename": sum("motivic" in os.path.basename(f) for f in files),
 "cohomology_or_motivic_in_text": sum(has(f, r"[Cc]ohomology|[Mm]otivic|Elliptic") for f in files),
}
print(json.dumps(r, indent=1))
