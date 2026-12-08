"""Synthetic probe tasks for memory-layer structure (see docs/roadmaps/IMF_ARXIV_INTEGRATION_PLAN_2026-12.md §6).

All tasks are final-answer classification: a token sequence in, one class out at the last position.

- cyclic_batch  : sum of generator tokens mod N (commutative control; any memory that counts should solve it).
- s5_batch      : composition of generator permutations of S5 (non-commutative; order matters).
- overwrite_mqar_batch : key/value writes where keys can be rewritten; query returns the LATEST value.
"""
import itertools
import torch

# ---- S5 -------------------------------------------------------------------
S5_PERMS = list(itertools.permutations(range(5)))               # 120 elements
S5_INDEX = {p: i for i, p in enumerate(S5_PERMS)}
# Three generators of S5: transposition (0 1), 5-cycle, and (0 2)(1 3)
S5_GENS = [(1, 0, 2, 3, 4), (1, 2, 3, 4, 0), (2, 3, 0, 1, 4), (0, 1, 2, 3, 4)]  # last = identity (padding token)
N_REAL_GENS = 3
PAD = 3


def _compose(p, q):
    """(p then q): apply p, then q."""
    return tuple(q[p[i]] for i in range(5))


def s5_compose_index(tokens):
    """tokens: sequence of generator ids -> index in S5_PERMS of their ordered product."""
    cur = tuple(range(5))
    for t in tokens:
        cur = _compose(cur, S5_GENS[int(t)])
    return S5_INDEX[cur]


def s5_batch(batch, length, gen=None):
    x = torch.randint(0, N_REAL_GENS, (batch, length), generator=gen)
    y = torch.tensor([s5_compose_index(row) for row in x.tolist()])
    return x, y


# ---- cyclic (abelian control) --------------------------------------------
CYC_N = 60
CYC_GENS = [1, 7, 11, 0]  # step sizes; last = 0 (padding token, identity)


def cyclic_batch(batch, length, gen=None):
    x = torch.randint(0, N_REAL_GENS, (batch, length), generator=gen)
    steps = torch.tensor(CYC_GENS)[x]
    y = steps.sum(dim=1) % CYC_N
    return x, y


# ---- variable-length variants (identity left-padding) -------------------------
def _pad_left(x_rows, width):
    out = torch.full((len(x_rows), width), PAD, dtype=torch.long)
    for i, r in enumerate(x_rows):
        if len(r):
            out[i, width - len(r):] = torch.tensor(r)
    return out


def var_len_batch(task, batch, lo, hi, gen=None):
    """Mixed real lengths in [lo, hi], identity-padded on the left to width hi. Labels ignore the padding."""
    lens = torch.randint(lo, hi + 1, (batch,), generator=gen).tolist()
    rows = [torch.randint(0, N_REAL_GENS, (L,), generator=gen).tolist() for L in lens]
    x = _pad_left(rows, hi)
    if task == "s5":
        y = torch.tensor([s5_compose_index(r) for r in rows])
    else:
        y = torch.tensor([sum(CYC_GENS[t] for t in r) % CYC_N for r in rows])
    return x, y


# ---- overwrite MQAR --------------------------------------------------------
KEYS, VALS = 16, 16
SEP = KEYS + VALS         # token id of the separator; vocabulary = KEYS + VALS + 1 (+ query keys reuse key ids)
MQAR_VOCAB = KEYS + VALS + 1


def overwrite_mqar_batch(batch, n_writes=12, n_distinct_keys=6, gen=None):
    """Layout: k1 v1 k2 v2 ... kW vW SEP q  -> predict latest value written to q.

    Returns x [B, 2W+2], y [B] (value index 0..15), overwritten [B] bool (queried key was written >= 2 times).
    Every batch row has the queried key written at least once.
    """
    keys_pool = torch.stack([torch.randperm(KEYS, generator=gen)[:n_distinct_keys] for _ in range(batch)])
    pick = torch.randint(0, n_distinct_keys, (batch, n_writes), generator=gen)
    wk = torch.gather(keys_pool, 1, pick)                                  # [B, W] keys written
    wv = torch.randint(0, VALS, (batch, n_writes), generator=gen)           # [B, W] values
    # query: uniform over the DISTINCT keys that were actually written (not frequency-weighted)
    appears = (wk[:, :, None] == keys_pool[:, None, :]).any(dim=1).float()      # [B, n_distinct]
    qj = torch.multinomial(appears, 1, generator=gen).squeeze(1)
    q = keys_pool[torch.arange(batch), qj]
    match = (wk == q[:, None])
    last_idx = (match * torch.arange(1, n_writes + 1)).argmax(dim=1)        # index of latest write of q
    y = wv[torch.arange(batch), last_idx]
    overwritten = match.sum(dim=1) >= 2
    x = torch.empty(batch, 2 * n_writes + 2, dtype=torch.long)
    x[:, 0:2 * n_writes:2] = wk
    x[:, 1:2 * n_writes:2] = wv + KEYS
    x[:, -2] = SEP
    x[:, -1] = q
    return x, y, overwritten


# ---- overwrite MQAR with pair tokens (no cross-position binding needed) ------------------
MQAR_PAIR_VOCAB = KEYS * VALS + KEYS      # token = key*VALS + value for writes; KEYS*VALS + key for the query


def overwrite_mqar_pair_batch(batch, n_writes=6, n_distinct_keys=3, gen=None):
    """Each write is ONE token encoding (key, value), so a single memory layer can bind them without a
    short convolution (the two-token layout of overwrite_mqar_batch cannot, see docs plan §7/§8).

    Layout: w1 w2 ... wW q   with w = key*VALS+value and q = KEYS*VALS + key. Label = latest value written to q.
    Returns x [B, W+1], y [B], overwritten [B] (queried key written >= 2 times). Query is uniform over distinct
    written keys.
    """
    pool = torch.stack([torch.randperm(KEYS, generator=gen)[:n_distinct_keys] for _ in range(batch)])
    pick = torch.randint(0, n_distinct_keys, (batch, n_writes), generator=gen)
    wk = torch.gather(pool, 1, pick)
    wv = torch.randint(0, VALS, (batch, n_writes), generator=gen)
    appears = (wk[:, :, None] == pool[:, None, :]).any(dim=1).float()
    q = pool[torch.arange(batch), torch.multinomial(appears, 1, generator=gen).squeeze(1)]
    match = wk == q[:, None]
    last = (match * torch.arange(1, n_writes + 1)).argmax(dim=1)
    y = wv[torch.arange(batch), last]
    x = torch.empty(batch, n_writes + 1, dtype=torch.long)
    x[:, :n_writes] = wk * VALS + wv
    x[:, -1] = KEYS * VALS + q
    return x, y, match.sum(dim=1) >= 2


# ---- running-state tracking (per-position supervision) --------------------------------------
def _s5_table():
    n = len(S5_PERMS)
    tab = torch.empty(n, N_REAL_GENS, dtype=torch.long)
    for i, p in enumerate(S5_PERMS):
        for g in range(N_REAL_GENS):
            tab[i, g] = S5_INDEX[_compose(p, S5_GENS[g])]
    return tab


_S5_TABLE = _s5_table()
_S5_IDENT = S5_INDEX[tuple(range(5))]


def track_batch(task, batch, length, gen=None):
    """x [B,T] generator tokens; y [B,T] = running state AFTER each token (S5 element index or sum mod 60)."""
    x = torch.randint(0, N_REAL_GENS, (batch, length), generator=gen)
    if task == "cyc":
        return x, torch.cumsum(torch.tensor(CYC_GENS)[x], dim=1) % CYC_N
    idx = torch.full((batch,), _S5_IDENT, dtype=torch.long)
    ys = []
    for t in range(length):
        idx = _S5_TABLE[idx, x[:, t]]
        ys.append(idx)
    return x, torch.stack(ys, dim=1)


# ---- long-distance retention ("needle") with pair tokens ------------------------------------------
NEEDLE_PAD = KEYS * VALS + KEYS            # neutral left-padding token
NEEDLE_VOCAB = NEEDLE_PAD + 1


def needle_batch(batch, dist_lo, dist_hi, gen=None, width=None):
    """Layout: [PAD ... PAD] needle f_1 ... f_D q   (all pair tokens; fillers use OTHER keys than the needle).

    D (number of fillers) ~ uniform in [dist_lo, dist_hi] per row; rows are left-padded to the width of the
    longest row (width = dist_hi + 2 unless given). Label = value of the needle key. No key is ever rewritten, so
    this isolates retention over distance D (complements the overwrite probes).
    Returns x [B, width], y [B], D [B].
    """
    width = width or dist_hi + 2
    D = torch.randint(dist_lo, dist_hi + 1, (batch,), generator=gen)
    nk = torch.randint(0, KEYS, (batch,), generator=gen)
    nv = torch.randint(0, VALS, (batch,), generator=gen)
    x = torch.full((batch, width), NEEDLE_PAD, dtype=torch.long)
    for i in range(batch):
        d = int(D[i])
        others = torch.cat([torch.arange(0, int(nk[i])), torch.arange(int(nk[i]) + 1, KEYS)])
        fk = others[torch.randint(0, KEYS - 1, (d,), generator=gen)]
        fv = torch.randint(0, VALS, (d,), generator=gen)
        row = torch.cat([torch.tensor([int(nk[i]) * VALS + int(nv[i])]), fk * VALS + fv,
                         torch.tensor([KEYS * VALS + int(nk[i])])])
        x[i, width - len(row):] = row
    return x, nv, D


# ---- directional / reversal recall (H1a) --------------------------------------------------------
DIR_NODES = 16
DIR_PAIR_VOCAB = DIR_NODES * DIR_NODES + 2 * DIR_NODES  # edge=(a*16+b), fwd_query=(256+a), rev_query=(272+b)


def directional_mqar_pair_batch(batch, n_edges=6, gen=None):
    """
    H1a Directional / Reversal Recall with pair tokens (zero conv confound).
    Samples a directed cycle/permutation subset of `n_edges` edges (a_i -> b_i) where nodes appear as BOTH
    sources and targets across different edges (e.g. a -> b and b -> c), so symmetric co-occurrence {a, b}
    is ambiguous with {b, c} unless direction (source vs target) is preserved.
    Half of queries ask FWD(a) -> b; half ask REV(b) -> a.
    Returns x [B, n_edges + 1], y [B] (0..15), is_rev [B] bool.
    """
    assert 2 <= n_edges <= DIR_NODES
    x = torch.empty(batch, n_edges + 1, dtype=torch.long)
    y = torch.empty(batch, dtype=torch.long)
    is_rev = torch.randint(0, 2, (batch,), generator=gen).bool()

    for i in range(batch):
        nodes = torch.randperm(DIR_NODES, generator=gen)[:n_edges]
        # Directed cycle over the selected nodes: nodes[0]->nodes[1]->...->nodes[-1]->nodes[0]
        # Every node in the episode has in-degree 1 AND out-degree 1!
        dsts = torch.roll(nodes, shifts=-1, dims=0)
        order = torch.randperm(n_edges, generator=gen)
        srcs_shuf = nodes[order]
        dsts_shuf = dsts[order]
        x[i, :n_edges] = srcs_shuf * DIR_NODES + dsts_shuf

        q_idx = int(torch.randint(0, n_edges, (1,), generator=gen).item())
        a_q, b_q = int(srcs_shuf[q_idx].item()), int(dsts_shuf[q_idx].item())
        if bool(is_rev[i].item()):
            x[i, -1] = DIR_NODES * DIR_NODES + DIR_NODES + b_q  # REV(b) -> a
            y[i] = a_q
        else:
            x[i, -1] = DIR_NODES * DIR_NODES + a_q              # FWD(a) -> b
            y[i] = b_q
    return x, y, is_rev


DIR_TOK_SEP = DIR_NODES
DIR_TOK_QFWD = DIR_NODES + 1
DIR_TOK_QREV = DIR_NODES + 2
DIR_CHAIN_VOCAB = DIR_NODES + 3  # 0..15 entities, 16=SEP, 17=QFWD, 18=QREV


def directional_chain_batch(batch, n_edges=6, gen=None):
    """
    Two-token Entity-Level Directional / Reversal Recall (H1a, zero pair-embedding shortcut):
    Each directed edge (a -> b) is presented as individual entity tokens `a, b, SEP` in a shuffled
    directed cycle (so every entity `v` appears ONCE as a source `v -> next` and ONCE as a target `prev -> v`).
    Final two tokens are `[QFWD, v]` (predict `next`) or `[QREV, v]` (predict `prev`).
    Because `a` and `b` use the SAME atomic entity token IDs regardless of direction, symmetric co-occurrence
    around `v` activates `{prev, next}` equally (50% ceiling without directional asymmetry).
    Returns x [B, 3 * n_edges + 2], y [B] (0..15), is_rev [B] bool.
    """
    assert 3 <= n_edges <= DIR_NODES
    x = torch.full((batch, 3 * n_edges + 2), DIR_TOK_SEP, dtype=torch.long)
    y = torch.empty(batch, dtype=torch.long)
    is_rev = torch.randint(0, 2, (batch,), generator=gen).bool()

    for i in range(batch):
        nodes = torch.randperm(DIR_NODES, generator=gen)[:n_edges]
        dsts = torch.roll(nodes, shifts=-1, dims=0)
        order = torch.randperm(n_edges, generator=gen)
        srcs_s = nodes[order]
        dsts_s = dsts[order]
        x[i, 0 : 3 * n_edges : 3] = srcs_s
        x[i, 1 : 3 * n_edges : 3] = dsts_s

        q_idx = int(torch.randint(0, n_edges, (1,), generator=gen).item())
        a_q, b_q = int(srcs_s[q_idx].item()), int(dsts_s[q_idx].item())
        if bool(is_rev[i].item()):
            x[i, -2] = DIR_TOK_QREV
            x[i, -1] = b_q
            y[i] = a_q
        else:
            x[i, -2] = DIR_TOK_QFWD
            x[i, -1] = a_q
            y[i] = b_q
    return x, y, is_rev
