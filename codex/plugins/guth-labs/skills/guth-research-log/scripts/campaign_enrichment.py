from pathlib import Path
import json,hashlib,collections
from decimal import Decimal

def source_batch(root,source,start,end):
 stem=Path(source).name.removesuffix('runs.jsonl'); base=(root/Path(source).parent)/stem
 def rows(suffix):
  p=base.parent/(base.name+suffix+'.jsonl') if stem else base/(suffix+'.jsonl')
  return [json.loads(line) for line in p.read_text(encoding='utf8').splitlines() if line],p
 attempts,ap=rows('attempts');calls,cp=rows('calls');cases,rp=rows('rows')
 # Time assigns a request attempt to a nonoverlapping bounded invocation, not to a supervisor or a later event.
 inside=[a for a in attempts if start<=str(a.get('started') or a.get('at') or '')<=end];keys={a.get('key') for a in inside if a.get('key')};teacher={a.get('key') for a in inside if a.get('stage') in ('teacher','teacher-first') and a.get('key')}
 batch=[]
 for r in cases:
  ks=([r.get('teacher_call')] if r.get('teacher_call') else r.get('teacher_calls') or [])
  if teacher.intersection(ks):
   accepted=r.get('accepted') if isinstance(r.get('accepted'),bool) else r.get('machine_pass') if isinstance(r.get('machine_pass'),bool) else None
   batch.append({'case_id':r.get('id'),'scenario_sha256':r.get('scenario_hash'),'source_kind':r.get('source_kind'),'teacher':r.get('teacher'),'judge':r.get('judge'),'machine_accepted':accepted,'source_review':r.get('source_review'),'teacher_call_keys':ks,'judge_call_key':r.get('judge_call')})
 matches=[x for x in calls if x.get('key') in keys];seen=set();dollars=collections.defaultdict(Decimal);holds=collections.defaultdict(Decimal);dupes=[]
 for x in matches:
  key=x.get('key')
  if key in seen:dupes.append(key);continue
  seen.add(key);model=x.get('model') or 'not reported'
  if isinstance(x.get('cost_usd'),(int,float)):dollars[model]+=Decimal(str(x['cost_usd']))
  if isinstance(x.get('held_usd'),(int,float)):holds[model]+=Decimal(str(x['held_usd']))
 sh=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 return {'source_files':[{'path':p.relative_to(root).as_posix(),'sha256':sh(p)} for p in (ap,cp,rp)],'cases':sorted(batch,key=lambda x:str(x['case_id'])),'teacher_attempt_count':len(teacher),'call_attempt_count':len(keys),'matched_call_count':len(seen),'unmatched_call_attempt_count':len(keys-seen),'duplicate_call_keys':dupes,'by_model_estimated_usd':{k:float(v) for k,v in sorted(dollars.items())},'by_model_reported_holds_usd':{k:float(v) for k,v in sorted(holds.items())},'method':'Case attribution uses exact teacher-call key joined to a teacher-attempt timestamp in this nonoverlapping invocation window. Call costs are matched by unique attempt key; not invoices. Missing attempts and source review remain unknown.'}
