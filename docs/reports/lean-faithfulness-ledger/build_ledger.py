#!/usr/bin/env python3
"""Build the IMF Lean faithfulness ledger across lean/ and docs/thesis/.

    python3 build_ledger.py /path/to/imf --out .
    python3 build_ledger.py /path/to/imf/lean /path/to/imf/docs/thesis --out .

Writes IMF-LEAN-FAITHFULNESS-LEDGER.md and index.html beside this script (or --out).
Nothing is compiled: the ledger reads source text. See README.md for the rules.
"""
import argparse, subprocess, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import emit_md, emit_html

REPO_DEFAULT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))


def _git_rev(cwd, spec):
    r = subprocess.run(['git', '-C', cwd, 'rev-parse', spec], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else 'unknown'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('roots', nargs='*', default=[
        os.path.join(REPO_DEFAULT, 'lean'),
        os.path.join(REPO_DEFAULT, 'docs', 'thesis'),
        os.path.join(REPO_DEFAULT, 'proofs', 'lean', 'IMF'),
    ])
    ap.add_argument('--out', default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument('--commit', default=None)
    ap.add_argument('--tree', default=None)
    ap.add_argument('--thesis-tree', default=None)
    ap.add_argument('--proofs-tree', default=None)
    a = ap.parse_args()
    roots = a.roots
    # Backwards-compatibility: if invoked with just `lean` inside the repo, also include `docs/thesis` and `proofs/lean/IMF`
    if len(roots) == 1:
        r0 = os.path.abspath(roots[0])
        if os.path.basename(r0) == 'lean':
            repo_parent = os.path.dirname(r0)
            cand_thesis = os.path.join(repo_parent, 'docs', 'thesis')
            cand_proofs = os.path.join(repo_parent, 'proofs', 'lean', 'IMF')
            if os.path.isdir(cand_thesis):
                roots = [r0, cand_thesis] + ([cand_proofs] if os.path.isdir(cand_proofs) else [])
    git_dir = os.path.abspath(roots[0])
    commit = a.commit or _git_rev(git_dir, 'HEAD')
    lean_tree = a.tree or _git_rev(git_dir, 'HEAD:lean')
    thesis_tree = a.thesis_tree or (_git_rev(git_dir, 'HEAD:docs/thesis') if len(roots) > 1 or os.path.isdir(os.path.join(git_dir, 'docs', 'thesis')) else None)
    proofs_tree = a.proofs_tree or (_git_rev(git_dir, 'HEAD:proofs/lean/IMF') if len(roots) > 2 or os.path.isdir(os.path.join(git_dir, 'proofs', 'lean', 'IMF')) else None)
    parts = [f"lean={lean_tree}"]
    if thesis_tree and thesis_tree != 'unknown':
        parts.append(f"docs/thesis={thesis_tree}")
    if proofs_tree and proofs_tree != 'unknown':
        parts.append(f"proofs/lean/IMF={proofs_tree}")
    tree_label = ', '.join(parts) if len(parts) > 1 else lean_tree
    os.makedirs(a.out, exist_ok=True)
    emit_md.main(roots, commit, tree_label, a.out)
    emit_html.main(roots, commit, tree_label, a.out)
    print('wrote', os.path.join(a.out, 'IMF-LEAN-FAITHFULNESS-LEDGER.md'), 'and', os.path.join(a.out, 'index.html'))


if __name__ == '__main__':
    main()
