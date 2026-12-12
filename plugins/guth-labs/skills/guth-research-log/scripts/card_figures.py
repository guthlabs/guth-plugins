"""Build small, evidence-bound SVGs for Tilly run cards. Standard library only.

Integration: refresh(card, root, journal=None, stem=None) -> Path | None.
Returns None when there is no supported, denominated measurement. The function
only writes a content-cached SVG under journal/figures; it never edits cards.
CLI: python card_figures.py --all [--root LAB_ROOT] or --card PATH.
"""
from __future__ import annotations
import argparse, hashlib, html, json, os, re, tempfile
from pathlib import Path

DEFAULT_ROOT=Path(os.environ.get('TILLY_LABS_ROOT',os.path.expanduser('~/Guth/AgentNotebook/Labs')))
INK='#173a35'; MUTED='#465e58'; GREEN='#14785d'; BLUE='#315c99'; GREY='#697973'; GRID='#dce8e2'; BG='#f8fbf9'
def esc(s):return html.escape(str(s),quote=True)
def number(x):return type(x) is int and x>=0
def ratio(value):
 if not isinstance(value,str):return None
 m=re.fullmatch(r'\s*(\d+)\s*/\s*(\d+)\s*',value)
 if not m:return None
 a,b=map(int,m.groups());return (a,b) if b>0 and a<=b else None

def verified_receipt(card,root,suffix):
 """Only use a receipt whose bytes still match the card's frozen hash."""
 root=Path(root).resolve()
 for ref in card.get('receipts') or []:
  rel=ref.get('path');want=ref.get('sha256')
  if not isinstance(rel,str) or not rel.endswith(suffix) or not isinstance(want,str):continue
  q=(root/rel).resolve()
  if root not in q.parents or not q.is_file():continue
  raw=q.read_bytes()
  if hashlib.sha256(raw).hexdigest()!=want:continue
  try:return json.loads(raw)
  except (ValueError,UnicodeDecodeError):continue
 return None

def panel(title,rows):
 # rows are (label, passing, denominator, color); reject unknown or impossible data.
 if not rows or not all(number(a) and number(n) and n>0 and a<=n for _,a,n,_ in rows):return None
 if len({n for _,_,n,_ in rows})!=1:return None
 return {'title':title,'rows':rows,'n':rows[0][2]}

def figure_spec(card,root):
 rid=card.get('run_id','');m=card.get('metrics') or {};c=card.get('counts') or {};panels=[];note='Counts shown as passed / evaluated; descriptive results only.'
 if rid=='source-identified:imac-role-v2c-sequential-retry':
  n=c.get('heldout_cases');b=m.get('base_exact');a=m.get('adapter_exact')
  rec=verified_receipt(card,root,'imac-sequential-imac-training-result.json')
  devsets=[d for d in (card.get('dataset') or []) if isinstance(d,dict) and str(d.get('id','')).endswith('/dev.jsonl') and number(d.get('size'))]
  dev_n=devsets[0]['size'] if len(devsets)==1 else None
  if rec and dev_n and isinstance(rec.get('checkpoints'),list):
   ck=rec['checkpoints'];expected=[12,24,48]
   if [v.get('step') for v in ck]==expected:
    dev=panel('Development · exact answer and source', [('Plain',rec.get('baseline_exact'),dev_n,GREY)]+[(f"Update {v['step']}",v.get('exact'),dev_n,BLUE if v['step']!=rec.get('selected_step') else GREEN) for v in ck]);
    if dev:panels.append(dev)
  q=panel('Heldout · exact answer and source',[('Plain',b,n,GREY),('Selected adapter',a,n,GREEN)])
  if q:panels.append(q)
  note='Development checkpoints selected the adapter; the heldout is a separate 24-case test.'
 elif rid=='macbook-curry-qwen1p7-20261124-v1':
  x=ratio(m.get('baseline_acceptable') or m.get('base_acceptable'));y=ratio(m.get('candidate_acceptable') or m.get('adapter_acceptable'))
  if x and y:
   q=panel('Development · acceptable owner drafts',[('Plain',*x,GREY),('Adapter',*y,GREEN)])
   if q:panels.append(q)
  note='Eight synthetic briefs; the heldout was not opened.'
 elif rid=='macbook-curry-1p7-template-ablation-v1':
  s=m.get('structural') or {};o=s.get('old') or {};n=s.get('canonical') or {};total=o.get('total')
  if total==n.get('total'):
   for title,key in [('Parseable JSON','parseable_json'),('Strict schema','strict_schema')]:
    q=panel(title,[('Legacy template',o.get(key),total,GREY),('Canonical template',n.get(key),total,GREEN)])
    if q:panels.append(q)
  x=ratio(m.get('old_user_ready'));y=ratio(m.get('canonical_user_ready'))
  if x and y:
   q=panel('Usable owner draft',[('Legacy template',*x,GREY),('Canonical template',*y,GREEN)])
   if q:panels.append(q)
  note='Same eight development briefs; template comparison reuses development data.'
 elif rid.startswith('batch:'):
  accepted=c.get('machine_accepted');rejected=c.get('machine_rejected');scored=c.get('machine_scored');unscored=c.get('unscored');total=c.get('case_records')
  if all(number(x) for x in (accepted,rejected,scored,unscored,total)) and total>0 and accepted+rejected==scored and scored+unscored==total:
   q=panel('Case records · machine checks', [('Machine accepted',accepted,total,GREEN),('Machine rejected',rejected,total,GREY),('Unscored',unscored,total,BLUE)])
   if q:panels.append(q)
  note='Machine checks only; unmatched calls are separate from case records.'
 elif rid=='guth-triage-refill-20261124-v1':
  den=c.get('completed');rows=[('Machine pass',c.get('machine_pass'),den,BLUE),('Source-reviewed pass',c.get('source_reviewed_pass'),den,GREEN)]
  q=panel('Completed synthetic cases',rows)
  if q:panels.append(q)
  note='Source review and machine pass are overlapping stages, not additive totals.'
 else:
  # A denominator named completed/attempted is essential; never infer from planned.
  den=c.get('attempted') if number(c.get('attempted')) else c.get('completed')
  q=panel('Machine-screened attempts',[('Machine pass',c.get('machine_pass'),den,GREEN)])
  if q:panels.append(q)
  note='Machine screen only; a pass does not establish human review or promotion.'
 if not panels:return None
 return {'title':'Results at a glance','panels':panels,'note':note}

def draw(spec):
 width=960;left=255;chart_w=510;right=785;top=66;gap=30;row_h=32
 height=top+sum(35+len(p['rows'])*row_h+gap for p in spec['panels'])+55
 parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',f'<title id="title">{esc(spec["title"])}</title>',f'<desc id="desc">{esc(spec["note"])}</desc>',f'<rect width="{width}" height="{height}" rx="16" fill="{BG}"/>',f'<text x="24" y="37" font-family="Arial,sans-serif" font-size="23" font-weight="700" fill="{INK}">{esc(spec["title"])}</text>']
 y=top
 for p in spec['panels']:
  n=p['n'];parts.append(f'<text x="24" y="{y+13}" font-family="Arial,sans-serif" font-size="16" font-weight="700" fill="{INK}">{esc(p["title"])}</text>');y+=34
  ystart=y-11;yend=y+(len(p['rows'])-1)*row_h+14
  for tick in range(5):
   xx=left+chart_w*tick/4;parts.append(f'<line x1="{xx:.1f}" y1="{ystart}" x2="{xx:.1f}" y2="{yend}" stroke="{GRID}"/>')
  for label,a,total,color in p['rows']:
   bar=chart_w*a/total;parts.append(f'<text x="24" y="{y+6}" font-family="Arial,sans-serif" font-size="14" fill="{INK}">{esc(label)}</text>')
   if bar>0:parts.append(f'<rect x="{left}" y="{y-9}" width="{bar:.2f}" height="19" rx="4" fill="{color}"/>')
   else:parts.append(f'<circle cx="{left}" cy="{y}" r="3" fill="{color}"/>')
   parts.append(f'<text x="{right}" y="{y+6}" font-family="Arial,sans-serif" font-weight="700" font-size="14" fill="{INK}">{a} / {total}</text>');y+=row_h
  y+=gap
 parts.append(f'<text x="24" y="{height-23}" font-family="Arial,sans-serif" font-size="12" fill="{MUTED}">{esc(spec["note"])}</text>');parts.append('</svg>');return ('\n'.join(parts)+'\n').encode('utf8')

def refresh(card,root=DEFAULT_ROOT,journal=None,stem=None):
 if not isinstance(card,dict) or not isinstance(card.get('run_id'),str) or not card['run_id']:return None
 root=Path(root);journal=Path(journal) if journal is not None else root/'research-journal';expected=hashlib.sha256(card['run_id'].encode()).hexdigest()[:20]
 if stem is not None and stem!=expected:raise ValueError('card stem does not match run ID')
 spec=figure_spec(card,root)
 if spec is None:return None
 data=draw(spec);dest=journal/'figures'/f'{expected}.svg'
 if dest.is_file() and dest.read_bytes()==data:return dest
 dest.parent.mkdir(parents=True,exist_ok=True);name=None
 try:
  with tempfile.NamedTemporaryFile(dir=dest.parent,prefix='.'+expected+'.',suffix='.tmp',delete=False) as f:f.write(data);name=f.name
  os.replace(name,dest)
 finally:
  if name and os.path.exists(name):os.unlink(name)
 return dest

def main():
 ap=argparse.ArgumentParser(description=__doc__);g=ap.add_mutually_exclusive_group(required=True);g.add_argument('--all',action='store_true');g.add_argument('--card',type=Path);ap.add_argument('--root',type=Path,default=DEFAULT_ROOT);args=ap.parse_args();journal=args.root/'research-journal';files=sorted((journal/'cards').glob('*.json')) if args.all else [args.card];done=skipped=errors=0
 for path in files:
  try:
   card=json.loads(path.read_text(encoding='utf8'));out=refresh(card,args.root,journal,path.stem)
   if out:done+=1;print(out)
   else:skipped+=1
  except (ValueError,OSError,TypeError) as e:errors+=1;print(f'{path.name}: {e}',file=__import__('sys').stderr)
 print(json.dumps({'figures':done,'skipped_unmeasured':skipped,'errors':errors}));return 1 if errors else 0
if __name__=='__main__':raise SystemExit(main())
