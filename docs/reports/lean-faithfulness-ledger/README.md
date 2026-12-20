# IMF Lean faithfulness ledger

Two files are the deliverable and the rest is how they are made:

- `index.html` — the page. Static, self-contained, no build step and no network: open it from disk or serve it. Sortable and filterable status table, one entry per theorem with its hypothesis table, colour-coded statuses, phone-first layout.
- `IMF-LEAN-FAITHFULNESS-LEDGER.md` — the same record as a Markdown file, in the entry format of the `formal-economics` faithfulness ledger (`ledger/book-reference/_format.md`): one entry per main theorem, every hypothesis its Lean signature declares in a row with a status, one status table as the index.
- `build_ledger.py` — regenerates both from a `lean/` directory. The rest of the `.py` files are its modules; `curated.py` holds the per-file adjudications and is meant to be edited when a claim is re-read.

```
python3 build_ledger.py /path/to/imf/lean --out .
```

## What it records

Per file, one entry: the named result the file asserts, the Lean statement, every binder and typeclass instance in that signature with a status, the conclusion as its own row, and a table of every registered declaration in the file with its own status. Files whose declarations are the shared five-lemma template share one entry (`IMF-LT`) and are listed there by name.

## The rules

The status is computed, never asserted. Rules fire in order and the first that fires decides.

| Rule | Test | Status |
|---|---|---|
| R1 | the file's declarations are the shared five-lemma template | TEMPLATE |
| R2 | a hypothesis's type is the conclusion, or the proof returns that hypothesis | OVERCLAIM (circular) |
| R3 | the proof reads a `h_*` field of a structure parameter, or the signature assumes a project-defined structure | OVERCLAIM (assumed) |
| R4 | the statement is an identity in numerals or in the file's own definitions | OVERCLAIM (definitional) or COMPUTED |
| R5 | the statement carries the named result; the proof is one existing Mathlib theorem | WRAPPER, naming the theorem |
| R6 | the statement carries the named result; the proof does the work | FAITHFUL |
| R7 | the statement does not carry the named result | OVERCLAIM, naming what is missing |
| R8 | none of the above is established from the source | UNRESOLVED |

R7 is the only rule that needs the named result read from the literature rather than from the file. Each such reading is written out in `curated.py` beside the file it applies to, and the evidence for it is in the same entry: the statement, the hypotheses and the proof term. A hypothesis carrying a condition the file's own words never state is left UNRESOLVED rather than passed.

## What it does not do

It reads source text; it does not build. No `lake build` and no `#print axioms` output was produced. The source carries 0 `sorry`, 0 `axiom` and 0 `native_decide` on comment-stripped text, and 186 of the 192 top-level files end with `#print axioms` lines naming their targets, but those lines are requests to the kernel, not results. A build with Mathlib is the check that closes it.
