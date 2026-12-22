import json, os, re, sys, hashlib, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lean_parse import parse_file, strip_comments
from curated import CLAIMS

TEMPLATE = {'commutator_trace_zero','convex_interval_preservation','lyapunov_energy_dissipation',
            'matrix_transposition_involution','skew_symmetric_anticomm'}
NEUTRAL = ('DecidableEq','Decidable','Nonempty','Inhabited','Unique','BEq','Repr','Fintype',
           'Fact','NeZero','Subsingleton','Countable','Encodable')
NUMERIC = ('ℕ','ℤ','ℝ','Nat','Int','Real','Type*','Type u','Prop','Bool','String','Unit')

def norm(s):
    s = re.sub(r'\s+',' ',s).strip()
    return s

def compute_signature_hash(v):
    """Deterministic SHA-256 (16-hex prefix) over every theorem/lemma/def/structure signature in a parsed file.
    Any edit to file-level `variable`s, project `structure`/`inductive` definitions, theorem names, binders,
    or conclusions changes this digest and invalidates the curated adjudication until re-read."""
    clean, _ = strip_comments(v['src'])
    parts = []
    for var in v.get('variables', []):
        parts.append('VAR:' + norm(var))
    # Capture custom structure / inductive blocks up to the next top-level declaration
    for m in re.finditer(r'^\s*(structure|inductive)\s+([^\n]+(?:\n(?!\s*(?:theorem|lemma|def|abbrev|structure|inductive|namespace|end|#print)\b)[^\n]*)*)', clean, re.M):
        parts.append('TYPE:' + norm(m.group(0)))
    for d in v.get('decls', []):
        if d['kind'] in ('theorem', 'lemma', 'def', 'abbrev'):
            b_str = ' '.join(norm(b['raw']) for b in d['binders'])
            body_part = (' := ' + norm(d['body'])) if d['kind'] in ('def', 'abbrev') else ''
            parts.append(f"{d['kind']} {d['name']} {b_str} : {norm(d['concl'])}{body_part}")
    payload = '\n'.join(parts).encode('utf-8')
    return hashlib.sha256(payload).hexdigest()[:16]

GREEK = {'ℝ':'real','ℕ':'nat','ℤ':'int','ℚ':'rat','ℂ':'complex','ℂ':'complex'}
def toks(s):
    for k,v in GREEK.items(): s = s.replace(k, ' '+v+' ')
    out = set()
    for m in re.finditer(r"[A-Za-z_\u03b1-\u03c9][\w'.\u2080-\u209f]*", s):
        w = m.group(0)
        for part in re.split(r"[._']", w):
            for sub in re.findall(r"[A-Z]?[a-z0-9]+|[A-Z]+(?![a-z])", part):
                out.add(sub.lower())
        out.add(w.lower())
    return out

def proof_kind(body, repo_names):
    b = body.strip()
    if b == 'rfl': return ('definitional', 'rfl')
    b2 = re.sub(r'^by\s+', '', b)
    one_line = '\n' not in b.strip()
    if one_line and len(b) < 160:
        head = re.match(r"(?:exact\s+)?([A-Za-z_@][\w'.]*)", b2)
        if head:
            nm = head.group(1)
            if nm in ('rfl','trivial','decide','simp','omega','linarith','nlinarith','ring','norm_num','positivity','gcongr','abel'):
                return ('evaluation', nm)
            if nm == 'inferInstance':
                return ('mathlib', 'inferInstance')
            if re.search(r'\.h_', nm) or re.fullmatch(r'\w+\.h_\w+', nm):
                return ('assumed-field', nm)
            if nm.split('.')[-1] not in repo_names:
                return ('mathlib', nm)
            return ('repo-lemma', nm)
    if re.search(r'\b\w+\.h_\w+\b', b) and len(b) < 200:
        return ('assumed-field', re.search(r'\b\w+\.h_\w+\b', b).group(0))
    if one_line and re.fullmatch(r"[A-Za-z_][\w']*(\s+[A-Za-z_][\w']*)*", b2):
        return ('hypothesis-application', b2.strip())
    tactics = set(re.findall(r'\b(omega|decide|linarith|nlinarith|ring|norm_num|rfl|simp|positivity|gcongr|abel)\b', b2))
    if tactics and len(b2) < 220:
        return ('evaluation', ','.join(sorted(tactics)))
    return ('proof', 'multi-step tactic proof')


SYM = [
 (('ᵀ = -','= -'), ('skew','antisymmetric','alternating')),
 (('<','≤','>','≥'), ('bound','bounded','positive','nonneg','nonnegative','monotone','inequality','less','greater','at most','at least','smaller','larger')),
 (('≠',), ('nonzero','non-zero','distinct','injective','different')),
 (('Injective','Function.Injective'), ('injective','one-to-one')),
 (('Surjective',), ('surjective','onto')),
 (('Bijective',), ('bijective','isomorphism')),
 (('Continuous',), ('continuous',)),
 (('Differentiable',), ('differentiable','smooth')),
 (('IsPrime','Prime'), ('prime',)),
 (('Fintype','Finite'), ('finite',)),
 (('IsAlgClosed',), ('algebraically closed',)),
 (('CharP',), ('characteristic',)),
 (('Noetherian',), ('noetherian',)),
 (('Artinian',), ('artinian',)),
 (('CommRing','CommGroup','CommMonoid'), ('commutative',)),
 (('Field',), ('field',)),
 (('Module',), ('module','vector space')),
 (('Subgroup',), ('subgroup',)),
 (('Ideal',), ('ideal',)),
 (('Normal',), ('normal',)),
 (('FG',), ('finitely generated',)),
 (('Convex',), ('convex',)),
 (('IsUnit',), ('unit','invertible')),
 (('QuasiFiniteAt',), ('quasi-finite','quasifinite')),
 (('Algebra',), ('algebra',)),
 (('Equiv',), ('isomorphism','equivalent','equivalence')),
]
def sym_match(typ, claim_text):
    for pats, words in SYM:
        if any(p in typ for p in pats):
            if any(w in claim_text.lower() for w in words):
                return words[0]
    return None

def binder_status(b, concl, claim_toks, struct_names, body, claim_text=''):
    typ = b['type']; raw = b['raw']; br = b['bracket']
    if norm(typ) and norm(typ) == concl:
        return 'CIRCULAR', 'the hypothesis is the conclusion, verbatim'
    names = b['names']
    for n in names:
        if re.search(r'\b'+re.escape(n)+r'\.h_\w+', body):
            return 'ASSUMED', 'the proof reads the field %s.h_* of this input structure' % n
    head = re.match(r"[A-Za-z_][\w'.]*", typ)
    h = head.group(0) if head else ''
    if any(s in typ for s in struct_names):
        return 'ASSUMED', 'carries a project-defined structure as an assumption'
    if br == '[' and any(h.startswith(x) or x in typ for x in NEUTRAL):
        return 'LEAN-ONLY', 'typeclass instance with no mathematical content'
    if br == '[':
        return 'LEAN-ONLY' if h in ('Group','Ring','CommRing','Field','AddCommGroup','Module','Semiring','Monoid','Algebra','AddMonoid','CommGroup','Fintype') else 'FAITHFUL', 'typeclass instance the claim presupposes'
    if typ.strip() in NUMERIC or typ.strip().startswith('Type') or typ.strip() == 'Prop':
        return 'LEAN-ONLY', 'a typed variable with no condition attached'
    common = set(t for t in (toks(typ) & claim_toks) if len(t) >= 4)
    if common:
        return 'FAITHFUL', 'the claim states this condition (%s)' % ', '.join(sorted(common)[:3])
    w = sym_match(typ, claim_text)
    if w:
        return 'FAITHFUL', "the claim states this condition ('%s')" % w
    if not claim_text.strip():
        return 'UNRESOLVED', 'the file states no claim in words; only the declaration name'
    return 'UNRESOLVED', 'the claim as written does not state this condition'

def _discover_lean_files(roots):
    """Discover .lean files across one or more root directories or repo root.
    Returns dict mapping stable display path -> parsed file dict."""
    if isinstance(roots, (str, os.PathLike)):
        roots = [str(roots)]
    else:
        roots = [str(r) for r in roots]
    # If a single root is the repo root (contains both lean/ and docs/thesis/), expand automatically
    if len(roots) == 1 and os.path.isdir(os.path.join(roots[0], 'lean')) and os.path.isdir(os.path.join(roots[0], 'docs', 'thesis')):
        repo_root = os.path.abspath(roots[0])
        scan_Specs = [
            (os.path.join(repo_root, 'lean'), 'lean'),
            (os.path.join(repo_root, 'docs', 'thesis'), 'docs/thesis'),
        ]
        cand_proofs = os.path.join(repo_root, 'proofs', 'lean', 'IMF')
        if os.path.isdir(cand_proofs):
            scan_Specs.append((cand_proofs, 'proofs/lean/IMF'))
    elif len(roots) == 1:
        r0 = os.path.abspath(roots[0])
        base = os.path.basename(r0.rstrip(os.sep))
        prefix = '' if base == 'lean' else base
        scan_Specs = [(r0, prefix)]
    else:
        common = os.path.commonpath([os.path.abspath(r) for r in roots])
        scan_Specs = []
        for r in roots:
            ra = os.path.abspath(r)
            rel_prefix = os.path.relpath(ra, common).replace(os.sep, '/')
            scan_Specs.append((ra, rel_prefix))
    data = {}
    for dir_abs, prefix in scan_Specs:
        if not os.path.isdir(dir_abs):
            continue
        for dp, _, fns in os.walk(dir_abs):
            if '/.lake/' in (dp.replace(os.sep, '/') + '/'):
                continue
            for fn in sorted(fns):
                if not fn.endswith('.lean'):
                    continue
                full = os.path.join(dp, fn)
                rel = os.path.relpath(full, dir_abs).replace(os.sep, '/')
                key = f"{prefix}/{rel}" if prefix else rel
                data[key] = parse_file(full)
    return data

def _lookup_claim(f, sig_hash):
    rec = None
    if f in CLAIMS:
        rec = CLAIMS[f]
    elif f.startswith('lean/') and f[len('lean/'):] in CLAIMS:
        rec = CLAIMS[f[len('lean/'):]]
    if rec is None:
        return ('U', '', 'no adjudication recorded', None)
    if len(rec) == 4:
        status, claimed, reason, expected_hash = rec
    else:
        status, claimed, reason = rec
        expected_hash = None
    if not expected_hash:
        return ('U', claimed, 'missing statement signature hash in curated.py; re-read signature and stamp hash', expected_hash)
    if expected_hash != sig_hash:
        return (
            'U',
            claimed,
            f'STALE_SIGNATURE: statement signature hash moved ({expected_hash} -> {sig_hash}); re-read modified declaration(s) before restoring {status}',
            expected_hash,
        )
    return (status, claimed, reason, expected_hash)

def build(root):
    data = _discover_lean_files(root)
    struct_names = set()
    repo_names = set()
    for v in data.values():
        clean, _ = strip_comments(v['src'])
        for m in re.finditer(r'\bstructure\s+(\w+)', clean): struct_names.add(m.group(1))
        for m in re.finditer(r'\binductive\s+(\w+)', clean): struct_names.add(m.group(1))
        for x in v['decls']: repo_names.add(x['name'].split('.')[-1])
    entries = []
    for i, (f, v) in enumerate(sorted(data.items()), start=1):
        ths = [x for x in v['decls'] if x['kind'] in ('theorem','lemma')]
        if not ths: continue
        names = {x['name'] for x in ths}
        is_tmpl = (names == TEMPLATE) and (os.path.basename(f) != 'BasicMatrixLemmas.lean')
        targets = [t.split('.')[-1] for t in v['print_axioms']]
        tset = [x for x in ths if x['name'].split('.')[-1] in targets]
        reg = tset if (tset and len(ths) > 8) else ths
        head = re.sub(r'\s+',' ', re.sub(r'[/*!`#>-]','', v['headline'])).strip()
        sig_hash = compute_signature_hash(v)
        status, claimed, reason, expected_sig_hash = _lookup_claim(f, sig_hash)
        if is_tmpl:
            status = 'T'
            claimed = claimed or 'the named result in the file title'
            reason = 'the file carries the shared five-lemma template (commutator trace, transposition, skew symmetry, interval convexity, energy dissipation); the named result appears nowhere'
        principal = reg[0]
        claim_toks = toks(claimed + ' ' + (principal['doc'] or '') + ' ' + head)
        rows = []
        if is_tmpl:
            rows.append({'claim': '— (no signature for the named result) —',
                         'lean': '—',
                         'status': 'TEMPLATE',
                         'reason': 'the file carries the shared template; no declaration in it mentions %s' % claimed})
        for b in ([] if is_tmpl else principal['binders']):
            st, rs = binder_status(b, norm(principal['concl']), claim_toks, struct_names, principal['body'], claimed + ' ' + (principal['doc'] or ''))
            rows.append({'claim': ('—' if st in ('LEAN-ONLY','ASSUMED','CIRCULAR') else 'stated in the claim'),
                         'lean': b['raw'], 'status': st, 'reason': rs})
        if not is_tmpl:
            stmt_text = norm(principal['concl']) + ' ' + ' '.join(x['raw'] for x in principal['binders'])
            for var in v['variables']:
                bs, _ = __import__('lean_parse').split_binders(var + ' : ')
                for grp in bs:
                    for part in __import__('lean_parse').binder_parts(grp):
                        if not any(n in stmt_text for n in part['names']):
                            continue
                        rows.append({'claim': 'file-level variable', 'lean': part['raw'], 'status': 'LEAN-ONLY',
                                     'reason': 'declared in a file-level `variable`, inherited into this signature'})
        decls = []
        for x in reg:
            kind, ev = proof_kind(x['body'], repo_names)
            if kind == 'mathlib': st = 'WRAPPER'
            elif kind == 'assumed-field': st = 'OVERCLAIM (assumed)'
            elif kind == 'proof': st = 'PROVED'
            elif kind == 'repo-lemma': st = 'PROVED'
            elif kind == 'definitional': st = 'COMPUTED'
            elif kind == 'evaluation': st = 'COMPUTED'
            elif kind == 'hypothesis-application': st = 'PROVED'
            else: st = 'UNRESOLVED'
            decls.append({'name': x['name'], 'line': x['line'], 'kind': kind, 'evidence': ev,
                          'concl': norm(x['concl']), 'n_hyp': len(x['binders']), 'status': st})
        # principal theorem takes the adjudicated status
        mapped_status = {'F':'FAITHFUL','W':'WRAPPER','O':'OVERCLAIM','T':'TEMPLATE','U':'UNRESOLVED'}[status]
        for d in decls:
            if d['name'] == principal['name']:
                if not d['status'].startswith('OVERCLAIM'):
                    d['status'] = mapped_status
        # Red-line guard: if ANY registered declaration in the file is an OVERCLAIM (e.g. `OVERCLAIM (assumed)`
        # from reading a `.h_*` input field), the file entry itself cannot be stamped FAITHFUL or WRAPPER.
        overclaim_decls = [d for d in decls if d['status'].startswith('OVERCLAIM')]
        if overclaim_decls and mapped_status in ('FAITHFUL', 'WRAPPER'):
            mapped_status = 'OVERCLAIM'
            oc_names = ', '.join(f"{d['name']} ({d['status']})" for d in overclaim_decls)
            reason = f"escalated from {status} to OVERCLAIM because subordinate declaration(s) overclaim: {oc_names}; {reason}"
        entries.append({'id': 'IMF-L%03d' % i, 'file': f, 'headline': head,
                        'claimed': claimed, 'status': mapped_status,
                        'reason': reason, 'sig_hash': sig_hash, 'expected_sig_hash': expected_sig_hash,
                        'principal': principal['name'], 'principal_line': principal['line'],
                        'conclusion': norm(principal['concl']), 'hyps': rows,
                        'decls': decls, 'n_reg': len(reg), 'template': is_tmpl,
                        'proof_kind': next((d['kind'] for d in decls if d['name']==principal['name']), ''),
                        'proof_evidence': next((d['evidence'] for d in decls if d['name']==principal['name']), ''),
                        'namespace': (re.search(r'namespace\s+(\S+)', v['src']).group(1) if re.search(r'namespace\s+(\S+)', v['src']) else '')})
    return entries, data
