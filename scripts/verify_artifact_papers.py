#!/usr/bin/env python3
"""Trace every number in the artifact papers under papers/ to committed JSON.

A paper counts as an artifact paper when at least one table row cites a
``<file>.json:<json path>`` path. Papers that cite no JSON are reported as
untraced and do not fail the run.

Failures:
  1. a cited JSON path does not resolve in the file it names;
  2. a numeric cell does not match the value at that path under the paper's
     rounding (the number of decimals the cell prints);
  3. a table has a header and a separator but no body rows;
  4. the paper's stated baseline chance line does not cover the chance values
     its own tables print (or states a value no table prints).

Standard library only. Run from the repository root:

    python3 scripts/verify_artifact_papers.py

``--root DIR`` checks another checkout or a scratch copy of papers/ (used to
re-run the check against an older commit without touching the working tree).
"""
import json
import os
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", ".lake", "node_modules", "__pycache__", "build"}

PATH_CELL_RE = re.compile(r"^(?P<file>[A-Za-z0-9_./-]+\.json):(?P<expr>\S.*)$")
TOKEN_RE = re.compile(
    r"""\s*(?:
        (?P<bare>[A-Za-z_][A-Za-z0-9_]*)
      | \[\s*(?P<key>"[^"]*"|'[^']*')\s*\]
      | \[\s*(?P<idx>-?\d+)\s*\]
      | \.(?P<dot>[A-Za-z_][A-Za-z0-9_]*)
    )""",
    re.VERBOSE,
)
NUMBER_RE = re.compile(r"^-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?$")
CELL_KEY_RE = re.compile(r"^`([A-Za-z0-9_]+)`\s*:\s*(.+)$")
HEADER_KEY_RE = re.compile(r"`([A-Za-z0-9_]+)`")
SEPARATOR_RE = re.compile(r"^\|(?:\s*:?-{2,}:?\s*\|)+$")


class Finding(object):
    def __init__(self, paper, line, kind, detail):
        self.paper = paper
        self.line = line
        self.kind = kind
        self.detail = detail

    def render(self):
        return "[FAIL] %s:%d: %s: %s" % (self.paper, self.line, self.kind, self.detail)


def build_json_index(root):
    index = {}
    for dirpath, dirnames, filenames in os.walk(str(root), followlinks=True):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for filename in filenames:
            if filename.endswith(".json"):
                index.setdefault(filename, Path(dirpath) / filename)
    return index


def parse_expr(expr):
    tokens = []
    pos = 0
    expr = expr.strip()
    while pos < len(expr):
        m = TOKEN_RE.match(expr, pos)
        if not m or m.end() == pos:
            return None
        pos = m.end()
        if m.group("bare") is not None:
            tokens.append(("key", m.group("bare")))
        elif m.group("dot") is not None:
            tokens.append(("key", m.group("dot")))
        elif m.group("key") is not None:
            tokens.append(("key", m.group("key")[1:-1]))
        else:
            tokens.append(("idx", int(m.group("idx"))))
    return tokens or None


def resolve(data, tokens):
    cur = data
    for kind, tok in tokens:
        if kind == "key":
            if not isinstance(cur, dict):
                return None, "the value before %r is not an object" % tok
            if tok not in cur:
                return None, "no key %r" % tok
            cur = cur[tok]
        else:
            if not isinstance(cur, list):
                return None, "the value before [%d] is not a list" % tok
            if tok < -len(cur) or tok >= len(cur):
                return None, "index %d out of range (%d items)" % (tok, len(cur))
            cur = cur[tok]
    return cur, None


def decimals(text):
    if "e" in text.lower():
        return None
    if "." in text:
        return len(text.split(".")[1])
    return 0


def close(a, b):
    return abs(a - b) <= 1e-9 * max(1.0, abs(b))


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def table_blocks(lines):
    i = 0
    in_fence = False
    while i < len(lines):
        stripped = lines[i].lstrip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            i += 1
            continue
        if not in_fence and stripped.startswith("|"):
            start = i
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                i += 1
            yield start, lines[start:i]
        else:
            i += 1


def lookup(key, value, agg, scope):
    if isinstance(value, dict) and key in value:
        return value[key], True
    if isinstance(agg, dict) and key in agg:
        return agg[key], True
    if isinstance(scope, dict) and key in scope:
        return scope[key], True
    return None, False


def check_row(paper, lineno, header, cells, index, cache, findings, counters):
    path_col = None
    for i, h in enumerate(header):
        if "path" in h.lower():
            path_col = i
            break
    if path_col is None or path_col >= len(cells):
        return False
    raw = cells[path_col].strip().strip("`").strip()
    m = PATH_CELL_RE.match(raw)
    if not m:
        findings.append(Finding(paper, lineno, "cited JSON path does not resolve",
                                "cannot parse path cell %r" % raw))
        return True
    name = Path(m.group("file")).name
    expr = m.group("expr").strip()
    counters["paths"] += 1
    target = index.get(name)
    if target is None:
        findings.append(Finding(paper, lineno, "cited JSON path does not resolve",
                                "%s is not committed in this repository" % name))
        return True
    if target not in cache:
        try:
            cache[target] = json.loads(target.read_text(encoding="utf-8"))
        except Exception as exc:  # any parse failure is a finding
            findings.append(Finding(paper, lineno, "cited JSON path does not resolve",
                                    "%s does not parse as JSON (%s)" % (name, exc)))
            cache[target] = None
    data = cache[target]
    if data is None:
        return True
    tokens = parse_expr(expr)
    if tokens is None:
        findings.append(Finding(paper, lineno, "cited JSON path does not resolve",
                                "cannot parse path %r" % expr))
        return True
    value, err = resolve(data, tokens)
    if err:
        findings.append(Finding(paper, lineno, "cited JSON path does not resolve",
                                "%s:%s (%s)" % (name, expr, err)))
    scope = agg = None
    if len(tokens) >= 2 and tokens[0] == ("key", "results") and tokens[1][0] == "key":
        results = data.get("results") if isinstance(data, dict) else None
        arm = tokens[1][1]
        if isinstance(results, dict) and arm in results:
            scope = results[arm]
            agg = scope.get("agg") if isinstance(scope, dict) else None
    for i, h in enumerate(header):
        if i == path_col or i >= len(cells):
            continue
        cell = cells[i]
        if not cell:
            continue
        key = None
        m = CELL_KEY_RE.match(cell)
        if m:
            key = m.group(1)
            cell = m.group(2).strip()
        else:
            m = HEADER_KEY_RE.search(h)
            if m:
                key = m.group(1)
        if key is None:
            continue
        found, ok = lookup(key, value, agg, scope)
        if not ok:
            if not re.search(r"[0-9]", cell):
                continue
            findings.append(Finding(paper, lineno, "cell has no value at the cited path",
                                    "column %r: no key %r under %s" % (h, key, expr)))
            continue
        counters["cells"] += 1
        if found is None:
            if cell not in ("None", "null"):
                findings.append(Finding(paper, lineno, "cell does not match the cited path",
                                        "column %r: cell %r but %s is null" % (h, cell, key)))
            continue
        if isinstance(found, dict) and "mean" in found and "sd" in found:
            parts = [p.strip() for p in cell.split("\u00b1")]
            if len(parts) not in (1, 2):
                findings.append(Finding(paper, lineno, "cell does not match the cited path",
                                        "column %r: cell %r is not 'mean \u00b1 sd'" % (h, cell)))
                continue
            for part, sub in zip(parts, ("mean", "sd")):
                if not NUMBER_RE.match(part):
                    findings.append(Finding(paper, lineno, "cell does not match the cited path",
                                            "column %r: %r is not a number" % (h, part)))
                    continue
                d = decimals(part)
                raw_value = float(found[sub])
                got = raw_value if d is None else round(raw_value, d)
                if not close(got, float(part)):
                    findings.append(Finding(paper, lineno, "cell does not match the cited path",
                                            "column %r %s: cell %s but %s.%s = %r (%s)" % (
                                                h, sub, part, key, sub, found[sub],
                                                "exact" if d is None else "%d dp" % d)))
            continue
        if isinstance(found, bool) or not isinstance(found, (int, float)):
            continue
        if not NUMBER_RE.match(cell):
            findings.append(Finding(paper, lineno, "cell does not match the cited path",
                                    "column %r: cell %r is not a number" % (h, cell)))
            continue
        d = decimals(cell)
        got = float(found) if d is None else round(float(found), d)
        if not close(got, float(cell)):
            findings.append(Finding(paper, lineno, "cell does not match the cited path",
                                    "column %r: cell %s but %s = %r (%s)" % (
                                        h, cell, key, found, "exact" if d is None else "%d dp" % d)))
    return True


def scan_paper(path, root, index, cache, findings, counters):
    rel = str(path.relative_to(root))
    lines = path.read_text(encoding="utf-8", errors="replace").split("\n")
    blocks = list(table_blocks(lines))
    traced = []
    for start, block in blocks:
        if len(block) < 2 or not SEPARATOR_RE.match(block[1].strip()):
            continue
        header = split_row(block[0])
        for offset, line in enumerate(block[2:]):
            cells = split_row(line)
            if any(PATH_CELL_RE.match(c.strip().strip("`")) for c in cells):
                traced.append((start, offset, header, cells))
    if not traced:
        counters["untraced"] += 1
        return
    counters["artifact"] += 1
    for start, block in blocks:
        if len(block) < 2 or not SEPARATOR_RE.match(block[1].strip()):
            continue
        header = split_row(block[0])
        if len(block) == 2 and any("path" in h.lower() for h in header):
            findings.append(Finding(rel, start + 1, "table has no body rows",
                                    "%r table has a header and a separator but no data rows"
                                    % header[0]))
    chance_cells = set()
    chance_line = None
    for i, line in enumerate(lines):
        if chance_line is None and "Baseline Chance" in line:
            chance_line = i
    for start, offset, header, cells in traced:
        for i, h in enumerate(header):
            if "chance" in h.lower() and i < len(cells) and NUMBER_RE.match(cells[i]):
                chance_cells.add(round(float(cells[i]), 4))
    if chance_line is not None and chance_cells:
        stated = set(round(float(x), 4) for x in re.findall(r"`(\d+\.\d+)`", lines[chance_line]))
        if stated != chance_cells:
            findings.append(Finding(rel, chance_line + 1,
                                    "stated baseline chance does not match the tables",
                                    "line states %s but the tables print %s"
                                    % (sorted(stated), sorted(chance_cells))))
    for start, offset, header, cells in traced:
        counters["rows"] += 1
        check_row(rel, start + 3 + offset, header, cells, index, cache, findings, counters)


def main(argv):
    root = REPO_ROOT
    if len(argv) == 2 and argv[0] == "--root":
        root = Path(argv[1]).resolve()
    elif argv:
        print("usage: verify_artifact_papers.py [--root DIR]")
        return 2
    papers_dir = root / "papers"
    if not papers_dir.is_dir():
        print("[FAIL] no papers/ directory under %s" % root)
        return 1
    findings = []
    counters = {"artifact": 0, "untraced": 0, "rows": 0, "paths": 0, "cells": 0}
    index = build_json_index(root)
    cache = {}
    for path in sorted(papers_dir.rglob("*.md")):
        scan_paper(path, root, index, cache, findings, counters)
    for f in sorted(findings, key=lambda x: (x.paper, x.line, x.kind)):
        print(f.render())
    if findings:
        print("[FAIL] Artifact paper trace check: %d finding(s) in %d artifact paper(s) "
              "(%d cited JSON path(s), %d numeric cell(s) checked against %d committed JSON file(s)); "
              "%d paper(s) cite no JSON (untraced)."
              % (len(findings), counters["artifact"], counters["paths"], counters["cells"],
                 len(cache), counters["untraced"]))
        return 1
    print("[PASS] Artifact paper trace check: %d artifact paper(s), %d table row(s), "
          "%d cited JSON path(s) and %d numeric cell(s) verified against %d committed JSON file(s); "
          "%d paper(s) cite no JSON (untraced)."
          % (counters["artifact"], counters["rows"], counters["paths"], counters["cells"],
             len(cache), counters["untraced"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
