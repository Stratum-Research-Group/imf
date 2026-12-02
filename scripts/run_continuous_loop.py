"""Continuous MegaGym + IMF Stream-Mix Training Loop."""
import argparse
import signal
import subprocess
import sys

_STOP = False


def _handle_sigint(signum, frame):
    global _STOP
    _STOP = True
    print("\n[!] Graceful stop requested; finishing current step...")


def main() -> None:
    signal.signal(signal.SIGINT, _handle_sigint)
    ap = argparse.ArgumentParser(description="Continuous MegaGym + IMF Training Loop")
    ap.add_argument("--start-block", type=int, default=19)
    ap.add_argument("--max-cycles", type=int, default=0, help="0 = run until Ctrl-C")
    ap.add_argument("--train-steps", type=int, default=500)
    ap.add_argument("--workers", type=int, default=12)
    args = ap.parse_args()

    py = sys.executable
    cycle = 0
    block_id = args.start_block
    while not _STOP and (args.max_cycles == 0 or cycle < args.max_cycles):
        cycle += 1
        print(f"=== Cycle {cycle} | Block {block_id} + {args.train_steps}-step Stream-Mix ===")
        subprocess.run(
            [py, "-m", "imf.run_megagym_32b", "--blocks", "1", "--block-id", str(block_id), "--workers", str(args.workers), "--resume"],
            check=True,
        )
        if _STOP:
            break
        subprocess.run(
            [py, "train_nextgen_polytope_lm.py", "--resume-ckpt", "checkpoints/imf_nextgen_polytope_lm.imf", "--stream-mix", "--steps", str(args.train_steps)],
            check=True,
        )
        block_id += 1


if __name__ == "__main__":
    main()
