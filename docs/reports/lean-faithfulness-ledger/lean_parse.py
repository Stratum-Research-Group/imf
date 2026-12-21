import re, json, os, sys, hashlib

DECL_RE = re.compile(r'^(?P<indent>\s*)(?:(?:private|protected|noncomputable|partial|unsafe|@\[[^\]]*\])\s+)*(?P<kind>theorem|lemma|def|abbrev|instance|structure|class|axiom|example)\s+(?P<name>[^\s({:⦃]+)', re.M)

def strip_comments(src):
    """Return (clean_src, docstrings) where docstrings is list of (pos_in_clean, text)."""
    out = []
    docs = []
    i = 0
    n = len(src)
    while i < n:
        if src.startswith('/-', i):
            # nested block comment
            depth = 0
            start = i
            j = i
            while j < n:
                if src.startswith('/-', j):
                    depth += 1; j += 2
                elif src.startswith('-/', j):
                    depth -= 1; j += 2
                    if depth == 0: break
                else:
                    j += 1
            text = src[start:j]
            is_doc = text.startswith('/--') and not text.startswith('/-!')
            # keep newlines so line numbers stay valid
            nl = '\n' * text.count('\n')
            if is_doc:
                docs.append((len(''.join(out)), text))
            out.append(nl)
            i = j
        elif src.startswith('--', i):
            j = src.find('\n', i)
            if j == -1: j = n
            out.append(' ' * (j - i))
            i = j
        elif src[i] == '"':
            j = i + 1
            while j < n:
                if src[j] == '\\': j += 2; continue
                if src[j] == '"': j += 1; break
                j += 1
            out.append(src[i:j]); i = j
        else:
            out.append(src[i]); i += 1
    return ''.join(out), docs

def split_binders(sig):
    """sig: text after decl name up to proof body. Return (binders, conclusion)."""
    binders = []
    i = 0
    n = len(sig)
    while i < n:
        c = sig[i]
        if c in ' \t\n':
            i += 1; continue
        if c in '({[⦃':
            close = {'(': ')', '{': '}', '[': ']', '⦃': '⦄'}[c]
            depth = 0
            j = i
            while j < n:
                ch = sig[j]
                if ch in '({[⦃': depth += 1
                elif ch in ')}]⦄':
                    depth -= 1
                    if depth == 0:
                        j += 1; break
                j += 1
            binders.append(sig[i:j].strip())
            i = j; continue
        break
    rest = sig[i:].lstrip()
    if rest.startswith(':'):
        rest = rest[1:].lstrip()
    return binders, rest

def binder_parts(b):
    """Split a binder group into individual names+type."""
    br = b[0]
    inner = b[1:-1]
    parts = []
    # split on top-level commas
    depth = 0; cur = ''
    for ch in inner:
        if ch in '({[⦃': depth += 1
        if ch in ')}]⦄': depth -= 1
        if ch == ',' and depth == 0:
            parts.append(cur); cur = ''
        else:
            cur += ch
    if cur.strip(): parts.append(cur)
    # a comma only starts a new binder when the following segment is `names :`
    merged = []
    for seg in parts:
        if merged and not re.match(r"^\s*[\w\s'′]+\s*:", seg):
            merged[-1] = merged[-1] + ',' + seg
        else:
            merged.append(seg)
    out = []
    for p in merged:
        p = p.strip()
        if not p: continue
        if ':' in p and not p.startswith(':'):
            names, typ = p.split(':', 1)
            out.append({'bracket': br, 'names': names.split(), 'type': typ.strip(), 'raw': (br + p + {'(': ')', '{': '}', '[': ']', '⦃': '⦄'}[br])})
        else:
            out.append({'bracket': br, 'names': [p], 'type': '', 'raw': (br + p + {'(': ')', '{': '}', '[': ']', '⦃': '⦄'}[br])})
    return out

def find_decls(clean, docs):
    res = []
    for m in DECL_RE.finditer(clean):
        start = m.start()
        kind = m.group('kind'); name = m.group('name')
        # find end: next decl at same indent or EOF
        nm = DECL_RE.search(clean, m.end())
        end = nm.start() if nm else len(clean)
        chunk = clean[m.end():end]
        res.append({'kind': kind, 'name': name, 'line': clean[:start].count('\n') + 1,
                    'chunk': chunk, 'start': start, 'end': end, 'indent': len(m.group('indent'))})
    # attach docstrings: nearest preceding doc whose end is before decl start
    for d in res:
        best = None
        for pos, text in docs:
            if pos < d['start'] and (best is None or pos > best[0]):
                best = (pos, text)
        d['doc'] = best[1] if best else ''
    return res

def parse_file(path):
    src = open(path, encoding='utf-8', errors='replace').read()
    clean, docs = strip_comments(src)
    decls = find_decls(clean, docs)
    out = []
    for d in decls:
        if d['kind'] not in ('theorem', 'lemma', 'def', 'abbrev', 'instance'):
            continue
        chunk = d['chunk']
        # split signature from body at top-level ':=' (skipping `let ... :=` inside return types) or 'where'
        depth = 0; pending_lets = 0; cut = None; mode = None
        i = 0
        while i < len(chunk):
            ch = chunk[i]
            if ch in '({[⦃': depth += 1
            elif ch in ')}]⦄': depth -= 1
            elif depth == 0:
                if chunk.startswith('let', i) and (i == 0 or not (chunk[i-1].isalnum() or chunk[i-1] == '_')) and (i + 3 < len(chunk) and chunk[i+3] in ' \n\t'):
                    pending_lets += 1
                    i += 3
                    continue
                if chunk.startswith(':=', i):
                    if pending_lets > 0:
                        pending_lets -= 1
                        i += 2
                        continue
                    cut = i; mode = ':='; break
                if chunk.startswith('where', i) and (i == 0 or chunk[i-1] in ' \n\t') and (i + 5 == len(chunk) or chunk[i+5] in ' \n\t'):
                    cut = i; mode = 'where'; break
            i += 1
        sig = chunk[:cut] if cut is not None else chunk
        body = chunk[cut+2:] if (cut is not None and mode == ':=') else (chunk[cut:] if cut is not None else '')
        # drop trailing commands and namespace closers that follow the declaration
        blines = []
        for ln in body.split('\n'):
            if re.match(r'^\s*(#print|#check|#eval|end\b|namespace\b|section\b|set_option\b)', ln):
                break
            blines.append(ln)
        body = '\n'.join(blines).strip()
        binders, concl = split_binders(sig)
        out.append({'kind': d['kind'], 'name': d['name'], 'line': d['line'], 'doc': d['doc'].strip(),
                    'binders': [x for b in binders for x in binder_parts(b)],
                    'concl': ' '.join(concl.split()),
                    'body': body.strip()})
    # file-level variables
    variables = []
    for m in re.finditer(r'^\s*variable\s+(.*)$', clean, re.M):
        variables.append(m.group(1).strip())
    # print axioms targets
    targets = re.findall(r'^#print axioms\s+(\S+)', clean, re.M)
    return {'path': path, 'decls': out, 'variables': variables, 'print_axioms': targets,
            'headline': (docs[0][1] if docs else ''), 'src': src}

if __name__ == '__main__':
    root = sys.argv[1]
    files = []
    for dirpath, _, fns in os.walk(root):
        for fn in sorted(fns):
            if fn.endswith('.lean'):
                files.append(os.path.join(dirpath, fn))
    data = {}
    for f in sorted(files):
        rel = os.path.relpath(f, root)
        data[rel] = parse_file(f)
    json.dump(data, open('/tmp/work/parsed.json', 'w'), indent=1)
    print('files', len(data), 'decls', sum(len(v['decls']) for v in data.values()))
    print('theorems', sum(1 for v in data.values() for d in v['decls'] if d['kind'] in ('theorem','lemma')))
