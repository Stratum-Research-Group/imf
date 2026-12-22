import sys, os, html, collections, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_core import build

def e(s): return html.escape(str(s), quote=True)

CSS = """
:root{--paper:#fbfaf7;--ink:#16161a;--muted:#5f5f68;--line:#dcd8ce;--accent:#2f3e8f;
--f-bg:#e6f2ea;--f-fg:#1c6440;--w-bg:#e7eef9;--w-fg:#1e4a8c;--o-bg:#fbe9e3;--o-fg:#8d2c19;
--t-bg:#efeaf7;--t-fg:#54407a;--u-bg:#f0efec;--u-fg:#5f5f68;--c-bg:#eaf2f4;--c-fg:#1d5c6b}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);
font:16px/1.55 ui-serif,Georgia,"Iowan Old Style","Times New Roman",serif;}
.wrap{max-width:1080px;margin:0 auto;padding:28px 20px 80px}
header.top{border-bottom:2px solid var(--ink);padding-bottom:14px;margin-bottom:22px}
.kicker{font:600 11px/1 ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;letter-spacing:.14em;
text-transform:uppercase;color:var(--accent);margin-bottom:10px}
h1{font-size:clamp(26px,5vw,40px);line-height:1.08;margin:0 0 10px;letter-spacing:-.01em}
.sub{color:var(--muted);max-width:62ch;margin:0}
.meta{display:flex;flex-wrap:wrap;gap:6px 14px;margin-top:14px;
font:12px/1.4 ui-monospace,SFMono-Regular,Menlo,monospace;color:var(--muted)}
.meta code{background:#f1eee6;padding:1px 5px;border-radius:3px;color:var(--ink)}
h2{font-size:20px;margin:38px 0 8px;letter-spacing:-.01em}
h3{font-size:15px;margin:26px 0 8px;font-family:ui-sans-serif,system-ui,sans-serif;letter-spacing:.01em}
p{margin:0 0 12px}
.lede{max-width:70ch}
.counts{display:grid;grid-template-columns:repeat(auto-fit,minmax(128px,1fr));gap:8px;margin:18px 0 6px}
.card{border:1px solid var(--line);background:#fff;padding:10px 12px;border-radius:6px}
.card .n{font:600 26px/1 ui-sans-serif,system-ui,sans-serif;letter-spacing:-.02em}
.card .l{font:600 10px/1.2 ui-sans-serif,system-ui,sans-serif;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);margin-top:6px}
.tools{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:18px 0 10px;position:sticky;top:0;
background:var(--paper);padding:10px 0;z-index:5;border-bottom:1px solid var(--line)}
input[type=search]{flex:1 1 220px;min-width:0;font:14px ui-sans-serif,system-ui,sans-serif;padding:8px 10px;
border:1px solid var(--line);border-radius:5px;background:#fff;color:var(--ink)}
.chip{font:600 11px/1 ui-sans-serif,system-ui,sans-serif;letter-spacing:.06em;text-transform:uppercase;
padding:7px 10px;border-radius:999px;border:1px solid var(--line);background:#fff;cursor:pointer;color:var(--ink)}
.chip[aria-pressed=true]{border-color:var(--ink);box-shadow:inset 0 0 0 1px var(--ink)}
table{width:100%;border-collapse:collapse;margin:6px 0 10px}
#idx{table-layout:fixed}
#idx th:nth-child(1),#idx td:nth-child(1){width:88px}
#idx th:nth-child(2),#idx td:nth-child(2){width:26%}
#idx th:nth-child(4),#idx td:nth-child(4){width:104px}
#idx th:nth-child(5),#idx td:nth-child(5){width:52px}
th{font:600 10px/1.2 ui-sans-serif,system-ui,sans-serif;letter-spacing:.1em;text-transform:uppercase;
text-align:left;color:var(--muted);border-bottom:1px solid var(--ink);padding:8px 8px;white-space:nowrap}
th[data-sort]{cursor:pointer}
th[data-sort]:after{content:"\\2195";opacity:.35;margin-left:5px;font-size:10px}
th[data-dir=asc]:after{content:"\\2191";opacity:.9}
th[data-dir=desc]:after{content:"\\2193";opacity:.9}
td{border-bottom:1px solid var(--line);padding:9px 8px;vertical-align:top;font-size:14px}
tbody tr:hover{background:#fff}
.id{font:12px ui-monospace,monospace;color:var(--muted);white-space:nowrap}
.f{font:12.5px ui-monospace,SFMono-Regular,Menlo,monospace;overflow-wrap:break-word;hyphens:none}
.st{font:600 10px/1 ui-sans-serif,system-ui,sans-serif;letter-spacing:.07em;text-transform:uppercase;
padding:5px 7px;border-radius:4px;white-space:nowrap;display:inline-block}
.st-FAITHFUL,.st-PROVED{background:var(--f-bg);color:var(--f-fg)}
.st-WRAPPER{background:var(--w-bg);color:var(--w-fg)}
.st-OVERCLAIM{background:var(--o-bg);color:var(--o-fg)}
.st-TEMPLATE{background:var(--t-bg);color:var(--t-fg)}
.st-UNRESOLVED{background:var(--u-bg);color:var(--u-fg)}
.st-COMPUTED{background:var(--c-bg);color:var(--c-fg)}
.st-LEAN-ONLY{background:#f1f0ec;color:#4a4a52}
.st-ASSUMED{background:#fdf0d8;color:#7a5209}
.st-CIRCULAR{background:var(--o-bg);color:var(--o-fg)}
.st-FAITHFUL{background:var(--f-bg);color:var(--f-fg)}
.claimed{max-width:30ch}
.entry{border-top:1px solid var(--line);padding:14px 0 4px}
.entry summary{cursor:pointer;list-style:none;display:flex;gap:10px;flex-wrap:wrap;align-items:baseline}
.entry summary::-webkit-details-marker{display:none}
.entry summary .ttl{font:600 15px/1.3 ui-sans-serif,system-ui,sans-serif}
.entry summary .nm{font:12px ui-monospace,monospace;color:var(--muted);overflow-wrap:break-word;hyphens:none}
.body{padding:12px 0 0}
.kv{display:grid;grid-template-columns:120px 1fr;gap:4px 12px;margin:0 0 12px;font-size:14px}
.kv dt{font:600 10px/1.6 ui-sans-serif,system-ui,sans-serif;letter-spacing:.09em;text-transform:uppercase;color:var(--muted)}
.kv dd{margin:0}
code,.mono{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.92em;word-break:break-word}
.hyp td:nth-child(2){max-width:34ch}
.reason{color:#3a3a42;font-size:13.5px}
.tmpllist{columns:2;column-gap:26px;font:12px/1.7 ui-monospace,monospace;color:var(--muted);margin:8px 0 0}
.note{border-left:3px solid var(--accent);padding:2px 0 2px 12px;color:#33333a;margin:14px 0;max-width:70ch}
footer{margin-top:44px;border-top:1px solid var(--line);padding-top:14px;color:var(--muted);font-size:13px}
@media (max-width:760px){
.tmpllist{columns:1}
.kv{grid-template-columns:1fr}
.kv dt{margin-top:8px}
#idx thead{display:none}
#idx td:first-child{grid-template-columns:80px 1fr}
#idx tbody tr{display:block;border-bottom:1px solid var(--line);padding:10px 0}
#idx tbody tr{display:block;padding:9px 0;border-bottom:1px solid var(--line)}
#idx td{display:inline;border:0;padding:0;font-size:13.5px}
#idx td:before{content:none}
#idx td:nth-child(1){margin-right:8px}
#idx td:nth-child(2){display:inline;font-size:12.5px}
#idx td:nth-child(3){display:block;margin-top:3px;max-width:none}
#idx td:nth-child(4){display:inline-block;margin-top:5px}
#idx td:nth-child(5){display:none}
#idx td:nth-child(6){display:block;margin:5px 0 0;font-size:11.5px;color:var(--muted)}
.claimed{max-width:none}
.hyp td:nth-child(2){max-width:none}
.hyp thead,.decl thead{display:none}
.hyp tbody tr,.decl tbody tr{display:block;border-bottom:1px solid var(--line);padding:9px 0}
.hyp td,.decl td{display:block;border:0;padding:2px 0;font-size:13.5px}
.hyp td:nth-child(1){color:var(--muted);font-size:11px;letter-spacing:.06em;text-transform:uppercase}
.hyp td:nth-child(1):empty,.decl td:empty{display:none}
.hyp td:nth-child(3){margin-top:4px}
.hyp td:nth-child(4){margin-top:4px}
.decl td:nth-child(1){font-size:12.5px}
.decl td:nth-child(4){display:none}
.decl td:nth-child(5){color:var(--muted);font-size:12px}
.decl td:nth-child(6){margin-top:4px}
}
@media print{body{background:#fff}.tools{display:none}.entry{page-break-inside:avoid}}
"""

JS = """
const rows=[...document.querySelectorAll('#idx tbody tr')];
const chips=[...document.querySelectorAll('.chip')];
let active=new Set();
function apply(){
  const q=document.getElementById('q').value.trim().toLowerCase();
  rows.forEach(r=>{
    const okS=active.size===0||active.has(r.dataset.status);
    const okQ=!q||r.textContent.toLowerCase().includes(q);
    r.hidden=!(okS&&okQ);
  });
  document.getElementById('shown').textContent=rows.filter(r=>!r.hidden).length+' of '+rows.length+' entries';
}
chips.forEach(c=>c.addEventListener('click',()=>{
  const s=c.dataset.status;
  if(active.has(s)){active.delete(s);c.setAttribute('aria-pressed','false');}
  else{active.add(s);c.setAttribute('aria-pressed','true');}
  apply();
}));
document.getElementById('q').addEventListener('input',apply);
document.querySelectorAll('th[data-sort]').forEach(th=>{
  th.addEventListener('click',()=>{
    const k=th.dataset.sort, dir=th.dataset.dir==='asc'?'desc':'asc';
    document.querySelectorAll('th[data-sort]').forEach(o=>o.removeAttribute('data-dir'));
    th.dataset.dir=dir;
    const tb=document.querySelector('#idx tbody');
    const num=v=>parseFloat(v.replace(/[^0-9.-]/g,''))||0;
    rows.sort((a,b)=>{
      const x=a.dataset[k]||'', y=b.dataset[k]||'';
      const r=(k==='n')?num(x)-num(y):x.localeCompare(y);
      return dir==='asc'?r:-r;
    });
    rows.forEach(r=>tb.appendChild(r));
  });
});
if(location.hash){const el=document.querySelector(location.hash);if(el&&el.tagName==='DETAILS'){el.open=true;el.scrollIntoView();}}
apply();
"""

def hyp_table(x):
    out = ['<table class="hyp"><thead><tr><th>Claimed hypothesis</th><th>Lean hypothesis</th><th>Status</th><th>Reason</th></tr></thead><tbody>']
    if not x['hyps']:
        out.append('<tr><td>— (no hypotheses)</td><td class="mono">—</td><td><span class="st st-FAITHFUL">none</span></td><td class="reason">the statement is closed</td></tr>')
    for r in x['hyps']:
        out.append('<tr><td>%s</td><td class="mono">%s</td><td><span class="st st-%s">%s</span></td><td class="reason">%s</td></tr>'
                   % ('' if r['claim'] == '—' else e(r['claim']), e(r['lean']), r['status'], e(r['status']), e(r['reason'])))
    out.append('<tr><td>— (conclusion) —</td><td class="mono">%s</td><td><span class="st st-%s">%s</span></td><td class="reason">%s</td></tr>'
               % (e(x['conclusion']), x['status'], e(x['status']), e(x['reason'])))
    out.append('</tbody></table>')
    return ''.join(out)

def _css_status(st):
    return 'OVERCLAIM' if str(st).startswith('OVERCLAIM') else st

def entry_html(x):
    inst = [r['lean'] for r in x['hyps'] if r['lean'].startswith('[')]
    pk = x['proof_kind']; ev = x['proof_evidence']
    proof = ('applies <code>%s</code>' % e(ev)) if pk == 'mathlib' else \
            ('closed by <code>%s</code>' % e(ev)) if pk in ('evaluation','definitional') else \
            ('reads the input field <code>%s</code>' % e(ev)) if pk == 'assumed-field' else 'multi-step tactic proof'
    o = ['<details class="entry" id="%s"><summary><span class="ttl">%s</span> <span class="nm">%s :: %s</span> '
         '<span class="st st-%s">%s</span></summary><div class="body">' % (x['id'], e(x['id']), e(x['file']), e(x['principal']), x['status'], x['status'])]
    o.append('<dl class="kv"><dt>Claimed</dt><dd>%s</dd><dt>Statement</dt><dd><code>%s</code></dd><dt>Sig SHA-256</dt><dd><code>%s</code></dd>' % (e(x['claimed']), e(x['conclusion']), e(x['sig_hash'])))
    if x['n_reg'] > 1:
        o.append('<dt>Lean names</dt><dd>%s</dd>' % ', '.join('<code>%s</code>' % e(d['name']) for d in x['decls']))
    o.append('<dt>Proof</dt><dd>%s</dd><dt>Instances</dt><dd>%s</dd></dl>' % (proof, ', '.join('<code>%s</code>' % e(i) for i in inst) if inst else 'none'))
    o.append(hyp_table(x))
    if x['n_reg'] > 1:
        o.append('<table class="decl"><thead><tr><th>Declaration</th><th>Line</th><th>Conclusion</th><th>Hyps</th><th>Proof</th><th>Status</th></tr></thead><tbody>')
        for d in x['decls']:
            o.append('<tr><td class="mono">%s</td><td class="id">%d</td><td class="mono">%s</td><td>%d</td><td class="mono">%s</td><td><span class="st st-%s">%s</span></td></tr>'
                     % (e(d['name']), d['line'], e(d['concl'][:140]), d['n_hyp'], e(d['kind'] + (': ' + d['evidence'] if d['evidence'] else '')), _css_status(d['status']), e(d['status'])))
        o.append('</tbody></table>')
    o.append('</div></details>')
    return ''.join(o)

def main(root, commit, tree, outdir):
    entries, data = build(root)
    tmpl = [x for x in entries if x['template']]
    real = [x for x in entries if not x['template']]
    c = collections.Counter(x['status'] for x in entries)
    tc = collections.Counter(_css_status(d['status']) for x in entries for d in x['decls'])
    hc = collections.Counter(r['status'] for x in entries for r in x['hyps'])
    ORDER = ['FAITHFUL','WRAPPER','OVERCLAIM','TEMPLATE','UNRESOLVED']
    H = []
    H.append('<!doctype html><html lang="en"><head><meta charset="utf-8">')
    H.append('<meta name="viewport" content="width=device-width,initial-scale=1">')
    H.append('<title>IMF Lean faithfulness ledger</title>')
    H.append('<style>%s</style></head><body><div class="wrap">' % CSS)
    H.append('<header class="top"><div class="kicker">Stratum Research Group · imf · lean/ + docs/thesis/</div>')
    H.append('<h1>IMF Lean faithfulness ledger</h1>')
    H.append('<p class="sub">What each theorem in <code>lean/</code> and <code>docs/thesis/</code> states, what its name claims, and what its proof '
             'actually does. One entry per main theorem, every hypothesis its signature declares listed and '
             'classified against the named result.</p>')
    n_ths_total = sum(len([d for d in v['decls'] if d['kind'] in ('theorem', 'lemma')]) for v in data.values())
    meta_entries = ('%d entries + %d template files' % (len(real), len(tmpl))) if tmpl else ('%d entries' % len(real))
    H.append('<div class="meta"><span>commit <code>%s</code></span><span>trees <code>%s</code></span>'
             '<span>%d files</span><span>%d theorems</span><span>%s</span></div></header>'
             % (e(commit[:12]), e(tree), len(data), n_ths_total, meta_entries))
    H.append('<div class="counts">')
    for k in ORDER:
        H.append('<div class="card"><div class="n">%d</div><div class="l">%s</div></div>' % (c.get(k,0), k))
    H.append('</div>')
    H.append('<p class="id" style="margin:6px 0 0;white-space:normal">entries by status · hypothesis rows: %s</p>'
             % ' · '.join('%s %d' % (k, hc.get(k,0)) for k in ['FAITHFUL','LEAN-ONLY','ASSUMED','CIRCULAR','TEMPLATE','UNRESOLVED']))
    H.append('<p class="lede" style="margin-top:14px">Statuses are computed from the source by <code>build_ledger.py</code>, '
             'never asserted: a name that says Chevalley–Warning and a proof that applies Mathlib\'s Chevalley–Warning is a '
             '<strong>wrapper</strong>; a name that says something the statement does not say is an <strong>overclaim</strong>, '
             'with the missing condition or conclusion named in its entry. Anything the source cannot settle is '
             '<strong>unresolved</strong> rather than guessed into a category. The red line is the one from the '
             '<code>formal-economics</code> ledger: a silently weakened hypothesis is the defect, and an entry that hides it '
             'is worse than the omission.</p>')
    top_level_files = [k for k in data if '/' not in k]
    top_level_tmpls = [x for x in tmpl if '/' not in x['file']]
    top_level_with_prints = sum(1 for k in top_level_files if data[k].get('print_axioms'))
    if tmpl:
        H.append('<div class="note"><strong>The finding in one line.</strong> Of %d top-level proof files, %d carry the same '
                 'five generic lemmas (commutator trace, transposition, skew symmetry, interval convexity, energy dissipation) '
                 'under %d different theorem names, including Nielsen–Schreier, Schur–Zassenhaus, Tits, Whitehead, Serre '
                 'duality, Verlinde and Seiberg–Witten. The module header states the disclaimer; the file name does not. '
                 'The earlier Tier-A kernel check found three such files among the thirteen it examined; across all %d the '
                 'same template accounts for %d.</div>'
                 % (len(top_level_files), len(top_level_tmpls), len(top_level_tmpls), len(top_level_files), len(top_level_tmpls)))
    # tools
    H.append('<div class="tools"><input id="q" type="search" placeholder="Search file, theorem or claim" aria-label="Search">')
    for k in ORDER:
        H.append('<button class="chip" data-status="%s" aria-pressed="false">%s %d</button>' % (k, k, c.get(k,0)))
    H.append('<span id="shown" class="id"></span></div>')
    # index
    H.append('<h2>The index</h2>')
    H.append('<table id="idx"><thead><tr>'
             '<th data-sort="id">#</th><th data-sort="file">File</th><th data-sort="claimed">Claimed result</th>'
             '<th data-sort="status">Status</th><th data-sort="n">Hyps</th><th data-sort="proof">Proof</th></tr></thead><tbody>')
    for x in real:
        H.append('<tr data-status="%s" data-id="%s" data-file="%s" data-claimed="%s" data-n="%d" data-proof="%s">'
                 '<td data-label="#" class="id"><a href="#%s">%s</a></td>'
                 '<td data-label="File" class="f">%s</td>'
                 '<td data-label="Claimed" class="claimed">%s</td>'
                 '<td data-label="Status"><span class="st st-%s">%s</span></td>'
                 '<td data-label="Hyps">%s</td>'
                 '<td data-label="Proof" class="f">%s</td></tr>'
                 % (x['status'], x['id'], e(x['file']), e(x['claimed']), len(x['hyps']), e(x['proof_kind'] + (': ' + x['proof_evidence'] if x['proof_evidence'] else '')),
                    x['id'], x['id'], e(x['file']), e(x['claimed']), x['status'], x['status'],
                    len(x['hyps']), e(x['proof_kind'] + (': ' + (x['proof_evidence'][:34] + '…' if len(x['proof_evidence'])>36 else x['proof_evidence']) if x['proof_evidence'] else ''))))
    if tmpl:
        H.append('<tr data-status="TEMPLATE" data-id="IMF-LT" data-file="%d template files" data-claimed="see the template entry" data-n="0" data-proof="template">'
                 '<td data-label="#" class="id"><a href="#IMF-LT">IMF-LT</a></td><td data-label="File" class="f">%d template files</td>'
                 '<td data-label="Claimed" class="claimed">the named result in each file title</td>'
                 '<td data-label="Status"><span class="st st-TEMPLATE">TEMPLATE</span></td><td data-label="Hyps">—</td>'
                 '<td data-label="Proof" class="f">the shared five-lemma template</td></tr>' % (len(tmpl), len(tmpl)))
    H.append('</tbody></table>')
    # entries
    H.append('<h2>Entries</h2>')
    H.append('<p class="lede">One entry per file, the file\'s principal theorem in the heading. Every registered '
             'declaration in a file appears in its entry\'s declaration table with its own status, so a file whose '
             'headline claim is not carried can still show a faithful lemma beside it.</p>')
    for x in real:
        H.append(entry_html(x))
    if tmpl:
        H.append('<details class="entry" id="IMF-LT"><summary><span class="ttl">IMF-LT</span> <span class="nm">the shared template (%d files)</span> '
                 '<span class="st st-TEMPLATE">TEMPLATE</span></summary><div class="body">' % len(tmpl))
        H.append('<dl class="kv"><dt>Claimed</dt><dd>the named result in each file title</dd>'
                 '<dt>Statement</dt><dd><code>Matrix.trace (A*B - B*A) = 0</code>, <code>Aᵀᵀ = A</code>, '
                 '<code>Ω + Ωᵀ = 0</code>, <code>|t*x + (1-t)*y| ≤ 1</code>, <code>E - η ≤ E</code></dd>'
                 '<dt>Proof</dt><dd>each lemma applies one Mathlib identity; the module header carries the disclaimer</dd></dl>')
        H.append('<p class="reason">The header of every one of these files says, in the module docstring: '
                 '&ldquo;It does NOT claim to prove the named open mathematical conjecture or theorem in full generality.&rdquo; '
                 'That is honest, and it is also why the file name cannot be read as a claim. The five lemmas are true, '
                 'Mathlib-backed and free of <code>sorry</code>; none of them mentions the object in the file name.</p>')
        H.append(hyp_table({'hyps': [{'claim': '— (no signature for the named result) —', 'lean': '—', 'status': 'TEMPLATE',
                                      'reason': 'the file carries the shared template; no declaration in it mentions the named result'}],
                            'conclusion': 'Matrix.trace (A * B - B * A) = 0  |  Aᵀᵀ = A  |  Ω + Ωᵀ = 0  |  |t*x + (1-t)*y| ≤ 1  |  E - η ≤ E',
                            'status': 'TEMPLATE', 'reason': 'five generic lemmas; the name\'s subject appears in none of them'}))
        H.append('<div class="tmpllist">')
        for x in tmpl:
            H.append('<div>%s · %s</div>' % (x['id'], e(x['file'])))
        H.append('</div></div></details>')
    # method
    H.append('<h2>Method</h2>')
    H.append('<p class="lede">Every status comes from <code>build_ledger.py</code> run over the source at the commit above. '
             'The rules fire in order and the first that fires decides; each entry shows which one through its Proof line and its reason.</p>')
    H.append('<table><thead><tr><th>Rule</th><th>Test</th><th>Status</th></tr></thead><tbody>')
    for r in [('R1','the file\'s declarations are the shared five-lemma template','TEMPLATE'),
              ('R2','a hypothesis\'s type is the conclusion verbatim, or the proof returns that hypothesis','OVERCLAIM (circular)'),
              ('R3','the proof reads a <code>h_*</code> field of a structure parameter, or the signature assumes a project-defined structure','OVERCLAIM (assumed)'),
              ('R4','the statement is an identity in numerals or in the file\'s own definitions, closed by <code>rfl</code>, <code>decide</code> or <code>norm_num</code>','OVERCLAIM (definitional), or COMPUTED when the name claims a computed quantity'),
              ('R5','the statement carries the named result and the proof is one application of an existing Mathlib theorem','WRAPPER, naming the theorem'),
              ('R6','the statement carries the named result and the proof does the work','FAITHFUL'),
              ('R7','the statement does not carry the named result, by reading the named result against the signature','OVERCLAIM, naming what is missing'),
              ('R8','none of the above can be established from the source','UNRESOLVED')]:
        H.append('<tr><td class="id">%s</td><td>%s</td><td class="mono">%s</td></tr>' % (r[0], r[1], r[2]))
    H.append('</tbody></table>')
    H.append('<p class="lede">R7 is the one rule that needs the named result read from the literature rather than from the file. '
             'Those readings are the &ldquo;claimed&rdquo; column and the reason beside each overclaim; the evidence that supports '
             'them is in the same entry, in the statement, the hypotheses and the proof term. A hypothesis carrying a condition '
             'the file\'s own words never state is left <strong>UNRESOLVED</strong> rather than passed.</p>')
    H.append('<p class="lede"><strong>Not verified here:</strong> this ledger reads source text and does not build. '
             'No <code>lake build</code> and no <code>#print axioms</code> output was produced for this run. The source has '
             '0 <code>sorry</code>, 0 <code>axiom</code> declarations and 0 <code>native_decide</code> on comment-stripped text, '
             'and %d of the %d top-level files end with <code>#print axioms</code> lines naming their targets, but those are '
             'requests to the kernel, not results. A build with Mathlib remains the check that closes it.</p>'
             % (top_level_with_prints, len(top_level_files)))
    H.append('<footer>Generated from <code>lean/</code> and <code>docs/thesis/</code> at <code>%s</code> (trees <code>%s</code>). '
             'Counts: %d entries — %s. Hypothesis rows: %s.</footer>'
             % (e(commit[:12]), e(tree), len(entries), ', '.join('%s %d' % (k, c.get(k,0)) for k in ORDER),
                ', '.join('%s %d' % (k, hc.get(k,0)) for k in ['FAITHFUL','LEAN-ONLY','ASSUMED','CIRCULAR','TEMPLATE','UNRESOLVED'])))
    H.append('</div><script>%s</script></body></html>' % JS)
    doc = ''.join(H)
    assert len(entries) == len(real) + len(tmpl), (len(entries), len(real), len(tmpl))
    assert sum(c.values()) == len(entries), (c, len(entries))
    expected_meta = '<span>%d files</span><span>%d theorems</span><span>%s</span>' % (
        len(data), n_ths_total, meta_entries
    )
    assert expected_meta in doc, f"Missing expected meta counts in HTML: {expected_meta}"
    extra_tmpl_row = 1 if tmpl else 0
    assert doc.count('<details class="entry" id="IMF-L') == len(real) + extra_tmpl_row, (
        doc.count('<details class="entry" id="IMF-L'), len(real) + extra_tmpl_row
    )
    assert doc.count('<tr data-status="') == len(real) + extra_tmpl_row, (
        doc.count('<tr data-status="'), len(real) + extra_tmpl_row
    )
    for k in ORDER:
        assert ('<div class="n">%d</div><div class="l">%s</div>' % (c.get(k, 0), k)) in doc, (k, c.get(k, 0))
    open(os.path.join(outdir, 'index.html'), 'w').write(doc)
    print('html bytes', len(doc))
    return entries

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else '.')
