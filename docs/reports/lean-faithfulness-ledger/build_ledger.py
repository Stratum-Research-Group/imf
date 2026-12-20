#!/usr/bin/env python3
"""Build the IMF Lean faithfulness ledger from the lean/ directory.

    python3 build_ledger.py /path/to/imf/lean --out .

Writes IMF-LEAN-FAITHFULNESS-LEDGER.md and index.html beside this script (or --out).
Nothing is compiled: the ledger reads source text. See README.md for the rules.
"""
import argparse, subprocess, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import emit_md, emit_html

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('lean_dir')
    ap.add_argument('--out', default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument('--commit', default=None)
    ap.add_argument('--tree', default=None)
    a = ap.parse_args()
    commit = a.commit or subprocess.run(['git','-C',a.lean_dir,'rev-parse','HEAD'],capture_output=True,text=True).stdout.strip() or 'unknown'
    tree = a.tree or subprocess.run(['git','-C',a.lean_dir,'rev-parse','HEAD:lean'],capture_output=True,text=True).stdout.strip() or 'unknown'
    os.makedirs(a.out, exist_ok=True)
    emit_md.main(a.lean_dir, commit, tree, a.out)
    emit_html.main(a.lean_dir, commit, tree, a.out)
    print('wrote', os.path.join(a.out,'IMF-LEAN-FAITHFULNESS-LEDGER.md'), 'and', os.path.join(a.out,'index.html'))

if __name__ == '__main__':
    main()
