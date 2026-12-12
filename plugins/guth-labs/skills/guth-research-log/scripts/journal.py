"""Rebuild the research journal (runs, revisions, coverage, INDEX.md) under <root>/research-journal from the Labs feed.

Writes files. Root: --root, else TILLY_LABS_ROOT (TILLY_JOURNAL_ROOT is accepted as the older name), else
~/Guth/AgentNotebook/Labs. The root must already exist; nothing is written when it does not. `--help` writes nothing.
"""
import argparse, sys
from pathlib import Path
import json, hashlib, os
from datetime import datetime,timezone
_ap=argparse.ArgumentParser(description=__doc__.splitlines()[0])
_ap.add_argument('--root',help='Labs root (default: TILLY_LABS_ROOT, TILLY_JOURNAL_ROOT, or ~/Guth/AgentNotebook/Labs)')
_args=_ap.parse_args()
root=Path(_args.root or os.environ.get('TILLY_LABS_ROOT') or os.environ.get('TILLY_JOURNAL_ROOT') or os.path.expanduser('~/Guth/AgentNotebook/Labs'))
if not root.is_dir() or not (root/'registration/incoming-events.jsonl').is_file():
 sys.exit(f'Labs root not found or has no registration/incoming-events.jsonl: {root} (pass --root)')
out=root/'research-journal';feed=root/'registration/incoming-events.jsonl';out.mkdir(parents=True,exist_ok=True)
runs=out/'runs'; revisions=out/'revisions';runs.mkdir(exist_ok=True);revisions.mkdir(exist_ok=True)
extra=['training/macbook-curry-v1/LAYERWISE_STATUS.json','training/macbook-curry-v1/RANKING_STATUS.json','training/macbook-curry-v1/RANKING_V2_STATUS.json','training/pc-stream/role-v2c/IMAC_LIVE_STATUS.json','datasets/stan/preview-live/wave3/STATUS.json','datasets/stan/preview-live/wave3-retry/STATUS.json','gemma/12b-trial-v1/blockwise-real-v1/watch.json','gemma/12b-trial-v1/blockwise-real-answer-v1/watch.json']
safe=('run_id','job','state','status','phase','model','device','updated_at','updated_at_utc','observed_at_utc','timestamp_utc','score','base_score','adapter_score','reason','cost_usd','provider_cost_usd','settled_usd','held_usd','cost_basis','attempted_cases','completed_cases','accepted_machine_review','lead_reviewed','lead_provisional_pass','lead_rejected','training_admitted','training_steps_completed','latest_completed_update','planned_updates','cache_progress','screen_pass','heldout','attempt','scope')
def digest(b):return hashlib.sha256(b).hexdigest()
def write(path,data):
 b=data.encode('utf8');
 if path.exists() and path.read_bytes()==b:return
 tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_bytes(b);os.replace(tmp,path)
def timekey(e):
 o=e['observed'];return str(o.get('updated_at') or o.get('updated_at_utc') or o.get('observed_at_utc') or o.get('timestamp_utc') or o.get('timestamp') or o.get('updated') or e.get('source',{}).get('file_modified_utc') or '')
def display(v):
 if v is None:return 'Not reported'
 if isinstance(v,(dict,list)):return json.dumps(v,ensure_ascii=False,sort_keys=True)
 return str(v).replace('\n',' ')
def get(o,*keys):return next((o[k] for k in keys if o.get(k) is not None),None)
records=[json.loads(x) for x in feed.read_text(encoding='utf8').splitlines() if x]; groups={}; omitted=[]; kinds={}
for e in records:
 key=e.get('entity_id');kind=e.get('kind','unknown');kinds[kind]=kinds.get(kind,0)+1
 if not key:omitted.append({'event_id':e.get('event_id'),'reason':'missing entity ID'});continue
 groups.setdefault(key,[]).append(e)
extra_loaded=[]
for rel in extra:
 p=root/rel
 if not p.is_file():omitted.append({'path':rel,'reason':'optional status absent'});continue
 raw=p.read_bytes();o=json.loads(raw);v={k:o[k] for k in safe if k in o and isinstance(o[k],(str,int,float,bool,dict,type(None)))}
 # Do not carry arbitrary nested objects from status files; only named numeric score fields.
 if isinstance(v.get('score'),dict):v['score']={k:v['score'][k] for k in ('base_acceptable','adapter_acceptable','denominator','metric') if k in v['score']}
 ident=(rel.removesuffix('/watch.json') if rel.endswith('/watch.json') else 'tilly-live/stan-preview/wave3-retry' if 'wave3-retry/' in rel else o.get('run_id') or o.get('job') or ('source-observation:imac-role-v2c-sequential' if 'IMAC_LIVE_STATUS' in rel else rel))
 key='external:'+ident;stamp=timekey({'observed':v,'source':{'file_modified_utc':datetime.fromtimestamp(p.stat().st_mtime,timezone.utc).isoformat()}})
 source={'path':rel,'sha256':digest(raw),'file_modified_utc':stamp};ev={'entity_id':key,'kind':'status','observed':v,'source':source,'event_id':digest((rel+source['sha256']).encode())}
 groups.setdefault(key,[]).append(ev);extra_loaded.append(rel)
 revision=revisions/(digest((rel+source['sha256']).encode())[:24]+'.json');write(revision,json.dumps(ev,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
curfile=out/'curated.json';cur=json.loads(curfile.read_text(encoding='utf8')) if curfile.exists() else {}
for key,es in sorted(groups.items()):
 es.sort(key=timekey);e=es[-1];o=e['observed'];prior=[x['observed'] for x in reversed(es)]
 def latest(*ks):return next((get(x,*ks) for x in prior if get(x,*ks) is not None),None)
 cases=[x['observed'] for x in es if x['observed'].get('type')=='case'];errs=[x for x in es if x['observed'].get('type')=='attempt_error'];scored=[x for x in cases if type(x.get('score')) in (int,float) and x['score'] in (0,1)];case_summary=(f'{sum(x["score"] for x in scored)}/{len(scored)} machine passes; {len(cases)} case records, {len(errs)} error records; case/error records are not deduplicated attempts' if cases else None)
 src=sorted(set(x['source']['path'] for x in es));ident=digest(key.encode())[:20]
 lines=[f'# {key}','','Source-backed observation; no Labs registration or promotion implied.',f'- State: {display(latest("state","status","type","state_observed"))}',f'- Job: {display(latest("job"))}',f'- Model / device: {display(latest("model"))} / {display(latest("device"))}',f'- Controller / teacher / judge / specialist: not established unless named in linked source; teacher {display(latest("teacher","teacher_model"))}; judge {display(latest("judge","judge_model"))}.',f'- Real or simulated: not established unless identified in the cited receipt.',f'- Counts / score: {display(case_summary) if case_summary else "No case-event aggregate"}; score {display(latest("score"))}; attempted {display(latest("attempted_cases","attempted"))}; completed {display(latest("completed_cases","completed","training_steps_completed","latest_completed_update"))}.',f'- Reported cost / held: {display(latest("cost_usd","provider_cost_usd","settled_usd","settled_token_estimated_usd"))} / {display(latest("held_usd"))}; basis {display(latest("cost_basis"))}. Amounts are not assumed to be invoices.',f'- Last source observation: {timekey(e)}; {len(es)} retained source records.',f'- Change, baseline, outcome, decision and next: {display(latest("reason","note","scope"))}. Further detail is unknown unless supported by the linked sources.','']
 if key in cur:lines.extend(['## Reviewed recap','',cur[key].strip(),''])
 lines.extend(['## Evidence','']+[f'- `{p}`' for p in src]+['',f'Source event IDs and hashes: `{", ".join(x.get("event_id","")[:12] for x in es[-8:])}`. Older revisions remain in the input feed or the journal revisions directory.',''])
 write(runs/(ident+'.md'),'\n'.join(lines))
counts={'feed_events':len(records),'feed_kinds':kinds,'unique_feed_entities':len({x.get('entity_id') for x in records if x.get('entity_id')}),'journal_entities':len(groups),'additional_status_files_read':len(extra_loaded),'additional_status_paths':extra_loaded,'entities_without_reported_model':sum(not any(e['observed'].get('model') for e in es) for es in groups.values()),'entities_without_reported_device':sum(not any(e['observed'].get('device') for e in es) for es in groups.values()),'entities_without_reported_score':sum(not any(e['observed'].get('score') is not None for e in es) for es in groups.values()),'entities_without_curated_review':sum(k not in cur for k in groups),'curated_entities':sum(k in groups for k in cur),'unmatched_curated_keys':[k for k in cur if k not in groups],'omitted':omitted,'limits':'Feed entity counts include watch and historical batch observations, not just unique experiments. Unrepresented runs and fields absent from these local inputs remain unknown. Raw answers are not read by this helper.'}
write(out/'observation-coverage.json',json.dumps(counts,indent=2,ensure_ascii=False,sort_keys=True)+'\n')
index=['# Tilly research notebook','','[Run cards](RUN-CARDS.md) · [Experiment recaps](experiments/INDEX.md) · [Coverage and limitations](RUN-CARD-REPORT.md)','','## Papers','']
for paper in sorted((out/'papers').glob('*/paper.md')):
 title=paper.read_text(encoding='utf8').splitlines()[0].removeprefix('# ')
 index.append(f'- [{title}]({paper.relative_to(out).as_posix()})')
index += ['','## Weekly lab logs','']
index += [f'- [{week.stem}](weeks/{week.name})' for week in sorted((out/'weeks').glob('*.md'),reverse=True)]
index += ['','## Observations','','Source events and monitor updates. A single experiment can have many observations.','']
index += [f'- [{k}](runs/{digest(k.encode())[:20]}.md)' for k in sorted(groups)]
write(out/'INDEX.md','\n'.join(index)+'\n');print(json.dumps(counts,ensure_ascii=False))
