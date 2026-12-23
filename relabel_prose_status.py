#!/usr/bin/env python3
"""
relabel_prose_status.py

Rewrite the retired parquet-lake status string SEALED_LOGGED to LOGGED_UNVERIFIED in
prose only: tracked Markdown, text and reStructuredText files outside dist/, scripts/
and data/.

Commit 8e07b80 changed the status column of every file in dist/parquet_lake/ and
updated the writers and verifiers that read it. This script brings the prose in line
with that change and does nothing else. It never edits code, never edits dist/ or
scripts/, never adds or removes a line, and never touches a number: each rewritten
line is checked to differ from the original by the status token alone.

Lines that describe the old state, or the legacy string itself, are left alone (see
SKIP below). A straight swap on those would make the sentence false or nonsensical.

Modes
  --dry-run  print every line that would change, per file, with before and after.
             This is the default when neither --dry-run nor --apply is given.
  --apply    rewrite the files in place.
  --check    exit 1 if any prose line outside the skip list still carries the token.

The working tree must be clean, so a patch produced from this script applies to the
commit it was run against. --allow-dirty lifts that check for --dry-run only.

Exit codes
  0  dry run finished, or --apply finished, or --check found nothing
  1  --check found remaining occurrences
  2  refused: dirty tree, or run outside a git repository
"""

import argparse
import os
import subprocess
import sys

OLD = "SEALED_LOGGED"
NEW = "LOGGED_UNVERIFIED"

PROSE_SUFFIXES = (".md", ".txt", ".rst", ".markdown")

# Never scanned: generated output, code, the verifiers' own history, and the
# external corpus that is an input to the pipeline rather than prose about it.
EXCLUDED_PREFIXES = ("dist/", "scripts/", "data/", "node_modules/", ".lake/")

# Lines that must not be swapped. Each entry is matched by path (exact, or a glob
# with a single *) and a substring of the line. If an anchor stops matching, the
# script says so, so a drifting file cannot silently lose a skip.
SKIP = [
    {
        "path": "docs/specs/megagym_expansion_protocol.md",
        "anchor": "block_id, step_count 1,000,000, thematic_focus, status SEALED_LOGGED",
        "reason": "describes the lake as it was found (1.4d); the same sentence also "
                  "carries stale counts, so it is a record of the defect, not a schema",
    },
    {
        "path": "docs/specs/megagym_expansion_protocol.md",
        "anchor": "5.3 The parquet lake (75 files, 3,750 rows, status SEALED_LOGGED)",
        "reason": "section heading for the diagnosis of the old state; swapping it would "
                  "leave the heading contradicting the paragraph under it",
    },
    {
        "path": "docs/specs/megagym_expansion_protocol.md",
        "anchor": "no row may keep the string SEALED_LOGGED unless",
        "reason": "a rule about the legacy string; swapping it would invert the meaning",
    },
    {
        "path": "docs/thesis/volume_4_memory_in_silicon/*",
        "anchor": "sets step_count to 1,000,000",
        "reason": "K-210 audit text pinned to commit d35ba31; it records what the repair "
                  "script wrote and what the audit then checked, at that commit",
    },
]


def run_git(args, cwd):
    return subprocess.run(
        ["git"] + args, cwd=cwd, capture_output=True, text=True, check=False
    )


def repo_root(start):
    p = run_git(["rev-parse", "--show-toplevel"], start)
    if p.returncode != 0:
        return None
    return p.stdout.strip()


def tree_state(root):
    """(clean, detail) for the working tree, ignoring untracked files."""
    p = run_git(["status", "--porcelain", "--untracked-files=no"], root)
    if p.returncode != 0:
        return False, p.stderr.strip() or "git status failed"
    detail = p.stdout.strip()
    return (detail == ""), detail


def head_line(root):
    p = run_git(["log", "-1", "--format=%h %s"], root)
    return p.stdout.strip() if p.returncode == 0 else "(unknown)"


def tracked_prose(root):
    p = run_git(["ls-files", "-z"], root)
    if p.returncode != 0:
        return []
    out = []
    for path in p.stdout.split("\0"):
        if not path or not path.endswith(PROSE_SUFFIXES):
            continue
        if path.startswith(EXCLUDED_PREFIXES):
            continue
        out.append(path)
    return sorted(out)


def skip_for(path, line):
    """The matching SKIP entry for this path and line, or None."""
    for entry in SKIP:
        pat = entry["path"]
        if "*" in pat:
            head, _, tail = pat.partition("*")
            if not (path.startswith(head) and path.endswith(tail)):
                continue
        elif path != pat:
            continue
        if entry["anchor"] in line:
            return entry
    return None


def anchors_seen(paths_with_text):
    """Which SKIP anchors matched at least one line, for the drift warning."""
    seen = set()
    for path, text in paths_with_text:
        for entry in SKIP:
            if entry["anchor"] in text:
                seen.add(id(entry))
    return seen


def main():
    ap = argparse.ArgumentParser(
        description=f"Relabel the parquet-lake status string {OLD} -> {NEW} in prose only."
    )
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="print the changes, write nothing (default)")
    mode.add_argument("--apply", action="store_true", help="rewrite the files in place")
    mode.add_argument("--check", action="store_true", help=f"exit 1 if {OLD} remains outside the skip list")
    ap.add_argument("--root", default=".", help="repository root (default: current directory)")
    ap.add_argument("--allow-dirty", action="store_true",
                    help="lift the clean-tree check for --dry-run only")
    args = ap.parse_args()

    root = repo_root(os.path.abspath(args.root))
    if root is None:
        print("refused: not a git repository", file=sys.stderr)
        return 2

    clean, detail = tree_state(root)
    if not clean:
        if args.apply or args.check or not args.allow_dirty:
            print("refused: the working tree has uncommitted changes to tracked files.", file=sys.stderr)
            print("Commit or stash them first so this run matches the commit it reports on.", file=sys.stderr)
            print(detail, file=sys.stderr)
            return 2

    files = tracked_prose(root)
    changes = []      # (path, lineno, before, after)
    skipped = []      # (path, lineno, line, reason)
    scanned = []      # (path, text) for the anchor drift check

    for path in files:
        full = os.path.join(root, path)
        try:
            with open(full, "r", encoding="utf-8", newline="") as fh:
                text = fh.read()
        except (UnicodeDecodeError, OSError):
            continue
        scanned.append((path, text))
        if OLD not in text:
            continue
        for i, line in enumerate(text.splitlines(), start=1):
            if OLD not in line:
                continue
            entry = skip_for(path, line)
            if entry is not None:
                skipped.append((path, i, line, entry["reason"]))
                continue
            after = line.replace(OLD, NEW)
            if after.replace(NEW, OLD) != line:
                print(f"refused: line {i} of {path} would change more than the status token",
                      file=sys.stderr)
                return 2
            changes.append((path, i, line, after))

    if args.check:
        if changes:
            print(f"{len(changes)} prose line(s) still say {OLD}:", file=sys.stderr)
            for path, lineno, _, _ in changes:
                print(f"  {path}:{lineno}", file=sys.stderr)
            return 1
        print(f"clean: no prose line outside the skip list says {OLD}")
        return 0

    if args.apply:
        by_file = {}
        for path, lineno, _, after in changes:
            by_file.setdefault(path, {})[lineno] = after
        for path, edits in by_file.items():
            full = os.path.join(root, path)
            with open(full, "r", encoding="utf-8", newline="") as fh:
                lines = fh.read().splitlines(keepends=True)
            for lineno, after in edits.items():
                original = lines[lineno - 1]
                ending = original[len(original.rstrip("\r\n")):]
                lines[lineno - 1] = after + ending
            with open(full, "w", encoding="utf-8", newline="") as fh:
                fh.write("".join(lines))
        print(f"applied: {len(changes)} line(s) in {len(by_file)} file(s) rewritten")
        return 0

    # Dry run.
    print(f"relabel_prose_status: {OLD} -> {NEW}")
    print(f"repo:  {root}")
    print(f"head:  {head_line(root)}")
    print(f"tree:  {'clean' if clean else 'DIRTY (--allow-dirty)'}")
    print(f"scope: {len(files)} tracked prose files (.md, .txt, .rst, .markdown) "
          f"outside dist/, scripts/, data/")
    print()

    by_file = {}
    for path, lineno, before, after in changes:
        by_file.setdefault(path, []).append((lineno, before, after))
    for path in sorted(by_file):
        print(path)
        for lineno, before, after in by_file[path]:
            print(f"  {lineno}  before: {before}")
            print(f"  {lineno}  after:  {after}")
        print()

    if skipped:
        print("left alone (would become false or nonsensical):")
        for path, lineno, line, reason in skipped:
            print(f"  {path}:{lineno}")
            print(f"    line:   {line}")
            print(f"    reason: {reason}")
        print()

    missing = [e for e in SKIP if id(e) not in anchors_seen(scanned)]
    if missing:
        print("warning: these skip anchors matched no line any more; check them by hand:")
        for e in missing:
            print(f"  {e['path']} :: {e['anchor'][:60]}")
        print()

    files_changed = len(by_file)
    print("-" * 78)
    print(f"total: {len(changes)} line(s) in {files_changed} file(s) would change")
    print(f"       {len(skipped)} line(s) left alone in "
          f"{len({s[0] for s in skipped})} file(s)")
    print("dry run: nothing written. Use --apply to rewrite the files.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
