from __future__ import annotations
import argparse, hashlib, html, json, math, re, shutil, sys
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import quote

SCHEMA = 'tilly.run-card.v1'
def sha(data): return hashlib.sha256(data).hexdigest()
def pretty(x):
    if x is None or x == '' or x == {} or x == []: return 'Not reported'
    if isinstance(x, (dict, list)): return json.dumps(x, ensure_ascii=False, sort_keys=True)
    return str(x)
def md(x): return pretty(x).replace('\\','\\\\').replace('|','\\|').replace('\n','<br>')
def h(x): return html.escape(pretty(x))
def ref(path): return '/'.join(quote(x, safe='-._~') for x in Path(path).as_posix().split('/'))
def finite(x): return isinstance(x, (int,float)) and not isinstance(x,bool) and math.isfinite(x)
def metrics(obj, prefix=''):
    if isinstance(obj,dict):
        for k,v in obj.items():
            name = f'{prefix}.{k}' if prefix else str(k)
            if finite(v): yield name,v
            elif isinstance(v,dict) and finite(v.get('value')): yield name,v['value']
            elif isinstance(v,dict): yield from metrics(v,name)
            elif isinstance(v,str):
                fraction=re.fullmatch(r'(\d+)\s*/\s*([1-9]\d*)',v)
                if fraction:
                    numerator,denominator=map(int,fraction.groups())
                    if numerator <= denominator:
                        yield f'{name} (% of cases)',100*numerator/denominator

def chart(name, values):
    # The vertical scale always contains zero, including for negative outcomes.
    lo=min([0.0]+[float(v) for _,v in values]); hi=max([0.0]+[float(v) for _,v in values]); span=hi-lo or 1
    left, width, row = 220, 470, 34; height=80+row*len(values)
    def xx(v): return left+(float(v)-lo)/span*width
    zero=xx(0)
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 740 {height}" role="img" aria-label="{html.escape(name,quote=True)} recorded numeric values">', '<rect width="100%" height="100%" fill="white"/>', f'<text x="10" y="24" font-size="15">{h(name)} — recorded values</text>', f'<line x1="{zero:.2f}" x2="{zero:.2f}" y1="35" y2="{height-22}" stroke="#555"/>']
    for i,(label,value) in enumerate(values):
        y=47+row*i; end=xx(value)
        parts += [f'<text x="10" y="{y+12}" font-size="12">{h(label[:30])}</text>',f'<rect x="{min(zero,end):.2f}" y="{y}" width="{abs(end-zero):.2f}" height="16" fill="#315f9c"/>',f'<text x="{min(705,max(left,end)+5):.2f}" y="{y+12}" font-size="12">{h(value)}</text>']
    parts.append('</svg>'); return '\n'.join(parts)

def main():
    ap=argparse.ArgumentParser(description='Compile exact local run-card revisions into an offline paper bundle; no network access.')
    ap.add_argument('--experiment',required=True);ap.add_argument('--card',action='append',required=True,help='Canonical card revision JSON; repeat for each run')
    ap.add_argument('--editorial',help='Optional JSON: title, abstract, method, limits, and references [{path,sha256?,label?}]')
    ap.add_argument('--source-root',help='Base directory for card receipt paths; defaults to each card parent')
    ap.add_argument('--output',required=True,help='New or empty output directory')
    a=ap.parse_args(); out=Path(a.output).resolve()
    if out.exists() and any(out.iterdir()): ap.error('output directory must be empty')
    cards=[];seen=set()
    for filename in a.card:
        p=Path(filename).resolve(); raw=p.read_bytes(); c=json.loads(raw)
        if c.get('schema')!=SCHEMA or c.get('experiment_id')!=a.experiment or not c.get('run_id') or not c.get('revision'):
            ap.error(f'invalid card schema, experiment, run_id or revision: {p}')
        canonical=dict(c);canonical['revision']=None
        expected_revision=sha((json.dumps(canonical,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode('utf8'))
        if c['revision'] != expected_revision: ap.error(f'card revision hash mismatch: {p}')
        if c['run_id'] in seen: ap.error(f'duplicate run_id: {c["run_id"]}')
        seen.add(c['run_id']);cards.append((p,raw,c))
    ep=Path(a.editorial).resolve() if a.editorial else None
    editorial=json.loads(ep.read_text(encoding='utf8')) if ep else {}
    if not isinstance(editorial,dict) or not isinstance(editorial.get('references',[]),list): ap.error('editorial must be an object with a references array')
    out.mkdir(parents=True,exist_ok=True); (out/'cards').mkdir();(out/'evidence').mkdir();(out/'charts').mkdir()
    sources=[]; evidence=[]; warnings=[]; editorial_source=None
    if ep:
        raw=ep.read_bytes(); dst=f'evidence/{sha(raw)}.json'; (out/dst).write_bytes(raw)
        editorial_source={'bundle_path':dst,'sha256':sha(raw),'input_name':ep.name}
    for p,raw,c in cards:
        dst=f'cards/{sha(raw)}.json';(out/dst).write_bytes(raw)
        sources.append({'run_id':c['run_id'],'source_revision':c['revision'],'card_sha256':sha(raw),'bundle_path':dst,'input_name':p.name})
        for item in c.get('receipts') or []:
            if isinstance(item,dict): evidence.append((Path(a.source_root).resolve() if a.source_root else p.parent,item,'receipt',c['run_id']))
            else: warnings.append(f'{c["run_id"]}: malformed receipt reference')
    for item in editorial.get('references',[]):
        if isinstance(item,dict):evidence.append((ep.parent,item,'editorial reference',None))
        else:warnings.append('Malformed editorial reference')
    linked=[]
    for base,item,kind,run_id in evidence:
        name=item.get('path'); expected=item.get('sha256');label=item.get('label') or name or 'unnamed reference'
        if not isinstance(name,str) or not name:
            warnings.append(f'{kind}: missing path ({run_id or label})'); continue
        source=Path(name);source=source if source.is_absolute() else base/source
        if not source.is_file():warnings.append(f'{kind} not found: {name}');continue
        raw=source.read_bytes();actual=sha(raw)
        if expected and actual.lower()!=str(expected).lower():warnings.append(f'{kind} hash mismatch: {name}');continue
        if not expected:warnings.append(f'{kind} lacks a supplied source hash: {name}')
        suffix=source.suffix if len(source.suffix)<15 else '';dst=f'evidence/{actual}{suffix}';(out/dst).write_bytes(raw)
        linked.append({'kind':kind,'run_id':run_id,'label':str(label),'original_path':name,'source_sha256':expected,'sha256':actual,'bundle_path':dst})
    grouped={}
    for _,_,c in cards:
        for k,v in metrics(c.get('metrics') or {}):grouped.setdefault(k,[]).append((str(c['run_id']),v))
    plots=[]
    for key,vs in sorted(grouped.items()):
        filename='charts/'+sha(key.encode())[:16]+'.svg';svg=chart(key,vs);(out/filename).write_text(svg,encoding='utf8');plots.append((key,filename,svg))
    title=editorial.get('title') or f'Experiment {a.experiment}';lines=[f'# {md(title)}','','Offline report from supplied run-card revisions. Editorial text is supplied by the author and is not independently verified.','',f'**Experiment:** {md(a.experiment)}','','## Abstract','',md(editorial.get('abstract')),'','## Method','',md(editorial.get('method')),'','### Recorded run context','']
    parts=[f'<h1>{h(title)}</h1>','<p>Offline report from supplied run-card revisions. Editorial text is supplied by the author and is not independently verified.</p>',f'<p><strong>Experiment:</strong> {h(a.experiment)}</p>']
    def section(title,value):
        lines.extend([f'## {title}','',md(value),'']);parts.extend([f'<h2>{h(title)}</h2>',f'<p>{h(value)}</p>'])
    parts += ['<h2>Abstract</h2>',f'<p>{h(editorial.get("abstract"))}</p>','<h2>Method</h2>',f'<p>{h(editorial.get("method"))}</p>','<h3>Recorded run context</h3>']
    fields=[('Question','question'),('Change','change'),('Observed at','observed_at'),('Machine and runtime','environment'),('Models','models'),('Settings','settings'),('Dataset','dataset'),('Metrics','metrics'),('Counts','counts'),('Failure','failure'),('Cost','cost'),('Time','time'),('Verdict','verdict'),('Next step','next'),('Unknowns','unknowns'),('Provenance','provenance')]
    lines += ['| Run | Field | Recorded value |','| --- | --- | --- |'];parts += ['<table><thead><tr><th>Run</th><th>Field</th><th>Recorded value</th></tr></thead><tbody>']
    for _,_,c in cards:
        for label,key in fields:
            lines.append(f'| {md(c["run_id"])} | {label} | {md(c.get(key))} |');parts.append(f'<tr><td>{h(c["run_id"])}</td><th>{h(label)}</th><td>{h(c.get(key))}</td></tr>')
    lines.append('');parts.append('</tbody></table>')
    lines += ['## Results charts','', 'Charts show reported numeric metrics, grouped by matching key. Comparability, units, denominators, baselines and intervals require source review; no interval is inferred.',''];parts += ['<h2>Results charts</h2><p>Charts show reported numeric metrics, grouped by matching key. Comparability, units, denominators, baselines and intervals require source review; no interval is inferred.</p>']
    if not plots:lines += ['No numeric metric values were reported.',''];parts += ['<p>No numeric metric values were reported.</p>']
    for key,path,svg in plots:
        lines += [f'### {md(key)}','',f'![Recorded values for {md(key)}]({ref(path)})',''];parts += [f'<h3>{h(key)}</h3>',svg]
    section('Limitations',editorial.get('limits'))
    lines += ['## Reproduce it and receipts','','Bundle integrity is not proof of reproducibility. Check the original methods, environment, data access and permissions.',''];parts += ['<h2>Reproduce it and receipts</h2><p>Bundle integrity is not proof of reproducibility. Check the original methods, environment, data access and permissions.</p>']
    if not linked: lines += ['No evidence files were supplied or available.',''];parts += ['<p>No evidence files were supplied or available.</p>']
    for x in linked:
        lines.append(f'- [{md(x["label"])}]({ref(x["bundle_path"])}) — SHA-256 `{x["sha256"]}` ({md(x["kind"])})');parts.append(f'<p><a href="{ref(x["bundle_path"])}">{h(x["label"])}</a> — SHA-256 <code>{x["sha256"]}</code> ({h(x["kind"])})</p>')
    lines += ['','## Missing or unresolved evidence',''];parts += ['<h2>Missing or unresolved evidence</h2>']
    if not warnings:warnings.append('None detected among supplied references; completeness of the evidence is not established.')
    for x in warnings:lines.append(f'- {md(x)}');parts.append(f'<p>{h(x)}</p>')
    lines += ['','## Card provenance',''];parts += ['<h2>Card provenance</h2>']
    for x in sources:
        lines.append(f'- {md(x["run_id"])}: source revision `{md(x["source_revision"])}`; [card]({ref(x["bundle_path"])}) SHA-256 `{x["card_sha256"]}`');parts.append(f'<p>{h(x["run_id"])}: source revision <code>{h(x["source_revision"])}</code>; <a href="{ref(x["bundle_path"])}">card</a> SHA-256 <code>{x["card_sha256"]}</code></p>')
    lines += ['', 'See the [bundle manifest](manifest.json) and [integrity verifier](verify.py). Run `python verify.py` from the bundle directory. Integrity does not verify scientific claims, licenses, completeness, or replication.',''];parts += ['<p>See the <a href="manifest.json">bundle manifest</a> and <a href="verify.py">integrity verifier</a>; run <code>python verify.py</code>. Integrity does not verify scientific claims, licenses, completeness, or replication.</p>']
    (out/'paper.md').write_text('\n'.join(lines),encoding='utf8')
    page='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+h(title)+'</title><style>body{font:16px/1.5 system-ui,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;color:#18212b}table{border-collapse:collapse;width:100%;overflow-wrap:anywhere}td,th{border:1px solid #ccd4dc;padding:.4rem;text-align:left;vertical-align:top}svg{max-width:100%;height:auto}code{overflow-wrap:anywhere}h1,h2,h3{line-height:1.2}</style></head><body>'+''.join(parts)+'</body></html>'
    (out/'paper.html').write_text(page,encoding='utf8')
    verifier='''from pathlib import Path\nimport hashlib,json,sys\np=Path(__file__).resolve().parent\nm=json.loads((p/'manifest.json').read_text(encoding='utf8'))\nerrors=[]\nfor item in m['files']:\n f=(p/item['path']).resolve()\n if not f.is_relative_to(p) or not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest()!=item['sha256']:errors.append(item['path'])\nprint(json.dumps({'integrity':'FAIL' if errors else 'PASS','errors':errors,'scope':'Listed files only; no scientific, completeness, license or replication assessment.'}))\nsys.exit(bool(errors))\n'''
    (out/'verify.py').write_text(verifier,encoding='utf8')
    files=[{'path':p.relative_to(out).as_posix(),'sha256':sha(p.read_bytes())} for p in sorted(out.rglob('*')) if p.is_file()]
    manifest={'schema':'tilly.paper-manifest.v1','experiment_id':a.experiment,'created_at':datetime.now(timezone.utc).isoformat(),'cards':sources,'editorial_source':editorial_source,'evidence':linked,'warnings':warnings,'files':files,'integrity_scope':'All listed bundle files; manifest itself is not self-hashed. Scientific validity and completeness are not established.'}
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'output':str(out),'cards':len(cards),'charts':len(plots),'evidence':len(linked),'warnings':warnings},ensure_ascii=False))
if __name__=='__main__':
    try:main()
    except (OSError,ValueError,json.JSONDecodeError) as e:print(f'compile failed: {e}',file=sys.stderr);sys.exit(2)
