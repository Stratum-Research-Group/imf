#!/usr/bin/env python3
"""Vol IV - run record IVX-20: static census over csrc/fused_iouring_*.cpp (IMF d35ba310).
Counts files that obtain SQEs / submit / reap CQEs, and groups files by a normalized-text fingerprint.
Static text search only; nothing is compiled or run."""
import glob, hashlib, json, os, re, sys, collections
d = sys.argv[1] if len(sys.argv) > 1 else "/downloads/imf/csrc"
files = sorted(glob.glob(os.path.join(d, "fused_iouring_*.cpp")))
T = {f: open(f, errors="replace").read() for f in files}
has = lambda f, p: re.search(p, T[f]) is not None
def strip(s):
    s = re.sub(r"//[^\n]*|/\*.*?\*/", "", s, flags=re.S)       # comments
    s = re.sub(r"\b[A-Za-z_]*[A-Za-z_]\w*\b", lambda m: m.group(0), s)
    s = re.sub(r"\d+(\.\d+)?f?", "N", s)                        # numbers
    s = re.sub(r"\s+", " ", s)
    return s
r = {"files": len(files)}
r["get_sqe"] = sum(has(f, r"io_uring_get_sqe") for f in files)
r["submit_or_enter"] = sum(has(f, r"io_uring_submit|io_uring_enter") for f in files)
r["reap_cqe"] = sum(has(f, r"io_uring_wait_cqe|io_uring_peek_cqe|io_uring_cqe_seen|io_uring_for_each_cqe") for f in files)
r["get_sqe_without_submit"] = sum(has(f, r"io_uring_get_sqe") and not has(f, r"io_uring_submit|io_uring_enter") for f in files)
r["submit_without_reap"] = sum(has(f, r"io_uring_submit|io_uring_enter") and not has(f, r"io_uring_wait_cqe|io_uring_peek_cqe|io_uring_cqe_seen|io_uring_for_each_cqe") for f in files)
Q = [f for f in files if has(f, r"io_uring_queue_init|io_uring_setup")]
r["queue_init_or_setup"] = len(Q)
r["queue_init_without_get_sqe"] = sum(not has(f, r"io_uring_get_sqe") for f in Q)
r["queue_init_without_get_sqe_nor_IORING_OP"] = sum(not has(f, r"io_uring_get_sqe|IORING_OP_") for f in Q)
r["submit_without_reap_files"] = [os.path.basename(f) for f in files if has(f, r"io_uring_submit|io_uring_enter") and not has(f, r"io_uring_wait_cqe|io_uring_peek_cqe|io_uring_cqe_seen|io_uring_for_each_cqe")]
groups = collections.defaultdict(list)
for f in files:
    groups[hashlib.sha1(strip(T[f]).encode()).hexdigest()].append(os.path.basename(f))
r["distinct_fingerprints_comment_and_number_stripped"] = len(groups)
r["largest_fingerprint_groups_sizes"] = sorted((len(v) for v in groups.values()), reverse=True)[:10]
r["files_in_groups_of_2_or_more"] = sum(len(v) for v in groups.values() if len(v) > 1)
r["example_largest_group"] = max(groups.values(), key=len)[:6]
print(json.dumps(r, indent=1))
json.dump(r, open("exp20_iouring_templates_and_reaping.result.json", "w"), indent=1)
