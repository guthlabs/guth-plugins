from pathlib import Path
from tempfile import NamedTemporaryFile
from run_context import add_context
from card_figures import refresh as refresh_figure
import platform
from card_markdown import render_card, weekly_highlights, value_rows, machine_and_models, brief_result, link_to
from campaign_enrichment import source_batch
import json,hashlib,os,sys,subprocess,datetime,shlex,time
ROOT=Path(os.environ.get('TILLY_LABS_ROOT',os.path.expanduser('~/Guth/AgentNotebook/Labs')));J=ROOT/'research-journal';C=J/'cards';R=J/'card-revisions';E=J/'experiments';W=J/'weeks'
for p in (C,R,E,W):p.mkdir(parents=True,exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def stable(o):return json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2)+'\n'
def put(p,b):
 p.parent.mkdir(parents=True,exist_ok=True)
 b=b.encode('utf8')
 if not p.exists() or p.read_bytes()!=b:
  with NamedTemporaryFile(dir=p.parent,prefix=p.name+'.',suffix='.tmp',delete=False) as pending:
   pending.write(b)
  temporary=Path(pending.name)
  try:os.replace(temporary,p)
  finally:temporary.unlink(missing_ok=True)
def ref(rel):
 p=ROOT/rel
 return {'path':rel,'sha256':sha(p.read_bytes()) if p.is_file() else None}
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def new(run,exp,source):
 return {'schema':'tilly.run-card.v1','run_id':run,'experiment_id':exp,'revision':None,'observed_at':None,'question':None,'change':None,'dataset':[],'models':{},'settings':{},'metrics':{},'counts':{},'failure':None,'cost':{},'time':{},'receipts':[ref(source)],'verdict':'inconclusive','next':None,'unknowns':{'default':'Source has not reported or this collector has not established the field; consult receipts.','licence':'Synthetic source rights and publication licence not established in the reviewed receipts; do not infer a grant.','confidence_interval':'Not reported or no valid comparison; do not invent.'},'provenance':{'source':source,'measurement':'source-reported; not independently remeasured'}}
def write_card(card):
 add_context(card,ROOT)
 highlights=J/'highlights.json'
 if highlights.exists():
  summary=json.loads(highlights.read_bytes()).get(card['run_id'])
  if summary:card['summary']=summary
 assert card.get('run_id') and card.get('experiment_id') and card['verdict'] in ('kept','binned','inconclusive')
 card['revision']=None;card['revision']=sha(stable(card).encode());text=stable(card);name=sha(card['run_id'].encode())[:20]
 immutable=R/(name+'-'+card['revision']+'.json')
 if immutable.exists() and immutable.read_text(encoding='utf8')!=text:raise ValueError('revision collision')
 put(immutable,text);put(C/(name+'.json'),text)
 put(C/(name+'.md'),render_card(card,ROOT,J,name,refresh_figure(card,ROOT,J,name)));return card

def from_status(p):
 rel=p.relative_to(ROOT).as_posix();o=json.loads(p.read_text(encoding='utf8'));rid=o.get('run_id') or o.get('job') or ((rel.rsplit('/',1)[0]+'/'+o['run']) if isinstance(o.get('run'),str) else None)
 if rel=='training/pc-stream/role-v2c/IMAC_LIVE_STATUS.json':rid='source-identified:imac-role-v2c-sequential-retry'
 if rel in ('tilly-live/research-curry-ceiling/TEACHER_STATUS.json','tilly-live/research-curry-ceiling/JUDGE_STATUS.json'):rid='source-identified:'+rel
 if not isinstance(rid,str) or not rid:return None
 # Source job labels may be shared across phases; preserve distinct retry receipt.
 if 'wave3-retry/' in rel:rid='tilly-live/stan-preview/wave3-retry'
 card=new(rid,rid,rel);card['observed_at']=o.get('updated_at_utc') or o.get('updated_at') or o.get('timestamp_utc') or o.get('updated') or datetime.datetime.fromtimestamp(p.stat().st_mtime,datetime.timezone.utc).isoformat()
 card['models']={k:o[k] for k in ('model','model_revision','device','teacher','judge','actor','evaluands') if k in o and isinstance(o[k],(str,int,float,list))};card['settings']={k:o[k] for k in ('training_steps','training_steps_completed','training_steps_planned') if isinstance(o.get(k),int)}
 card['counts']={k:o[k] for k in ('attempted_cases','completed_cases','attempted','completed','independent_judge_pass','machine_pass','source_reviewed','training_exported','rejected','errors','lead_reviewed','lead_provisional_pass','lead_rejected','training_admitted','baseline_cases','candidate_cases','paired_wins','paired_losses') if isinstance(o.get(k),int)}
 if isinstance(o.get('score'),(str,int,float,dict)):card['metrics']['reported_score']=o['score']
 for k in ('base_acceptable','adapter_acceptable','base_score','adapter_score','structural'):
  if k in o:card['metrics'][k]=o[k]
 card['cost']={k:o[k] for k in ('provider_cost_usd','cost_usd','settled_usd','estimated_usd','held_usd','cost_basis') if k in o and isinstance(o[k],(str,int,float))};card['failure']=o.get('reason') or o.get('detail');card['time']={'started':o.get('started_at_utc') or o.get('started_at'),'ended':o.get('finished_at_utc') or o.get('ended_at')}
 state=str(o.get('state') or o.get('status') or '').lower();card['provenance']['reported_state']=state
 if rel=='training/pc-stream/role-v2c/IMAC_LIVE_STATUS.json' and o.get('win') is True:
  base=p.parent;prefix=base.relative_to(ROOT).as_posix()+'/'
  score=json.loads((base/o['score_receipt']).read_bytes());freeze=json.loads((base/'FREEZE.json').read_bytes())
  train=json.loads((base/'imac-sequential-imac-training-result.json').read_bytes())
  config='imac-sequential-imac-winning-adapter-config.json'
  assert ref(prefix+o['selected_adapter'])['sha256']==train['selected_state_sha256']
  card['provenance']['source_run_id']=o['run_id'];card['observed_at']=o['observed_at_utc']
  card['question']='Can a small local Guth model answer a notebook question using the right fact and exact supporting entries?'
  card['change']='Increased the balanced synthetic training set to 192. Selected the 48-update checkpoint on 24 development notebooks and tested once on 24 new notebooks.'
  card['models']={'base':'Qwen3-1.7B','device':'iMac','backend':train['backend'],'adapter_sha256':train['selected_state_sha256']}
  card['settings']={'selected_step':o['selected_step'],'retained_config':json.loads((base/config).read_bytes()),'paired_bootstrap_resamples':10000,'evaluation_seed':20261124}
  card['dataset']=[{'id':prefix+split+'.jsonl','sha256':digest,'size':freeze['counts'][split],'licence':None,'checks':'Frozen synthetic notebooks with disjoint split IDs.'} for split,digest in freeze['split_hashes'].items()]
  card['metrics']={k:score[k] for k in ('base_exact','adapter_exact','base_wilson95','adapter_wilson95','paired_delta','paired_bootstrap95')}
  card['counts']={'heldout_cases':score['n'],'paired_gains':score['gains'],'paired_regressions':score['regressions'],'missing_base':len(score['missing_base']),'missing_adapter':len(score['missing_adapter'])}
  card['failure']='Asked for the previous folder label, the adapter answered indigo instead of violet while citing the correct correction entry. The plain model got it right (P2-fc225fe994ed).'
  card['verdict']='kept';card['next']='Repeat on independently authored notebook tasks and measure latency and memory on the intended phone.'
  card['cost']={'by_model':{'Qwen3-1.7B':{'local_provider_usd':0}},'electricity_usd':None,'upstream_data_cost_usd':None}
  guard=json.loads((base/o['watch_receipt']).read_bytes());samples=guard.get('samples') or []
  if samples:card['time']={'watchdog_first_sample_epoch_s':samples[0]['time'],'watchdog_last_sample_epoch_s':samples[-1]['time']}
  card['unknowns'].pop('confidence_interval',None);card['unknowns']['scope']=o['limitation']
  for name in (o['score_receipt'],o['watch_receipt'],o['cleanup_receipt'],o['case_base'],o['case_adapter'],o['semantic_review'],o['selected_adapter'],config,'FREEZE.json','IMAC_SEQUENTIAL_PLAN.md','imac-sequential-imac-training-result.json'):
   card['receipts'].append(ref(prefix+name))
 if rid in ('local-tilly-operator-macbook-v1','local-tilly-constrained-macbook-v1'):
  constrained=rid=='local-tilly-constrained-macbook-v1'
  card['experiment_id']='local-tilly-labs-controller'
  card['question']='Can local Tilly run two models on a workload, read the results and finish the comparison?'
  card['change']='Choose from a constrained action menu.' if constrained else 'First real local controller run on the MacBook; deterministic reference driver on the same workload.'
  card['receipts']+=[ref('local-tilly/probe/'+name) for name in (('CONSTRAINED_RECEIPT.md','constrained-remote-constrained-events.jsonl') if constrained else ('RECEIPT.md','remote-events.jsonl'))]
  hashes=o['case_hashes'] if constrained else [o['cases_sha256']]
  card['dataset']=[{'id':'local-tilly/probe/'+name,'sha256':digest,'size':len(json.loads((ROOT/'local-tilly/probe'/name).read_bytes())),'licence':None} for name,digest in zip(('cases.json','cases2.json'),hashes)]
  card['settings']['protocol_sha256']=o['protocol_sha256']
  if constrained:
   first=o['workload1'];second=o['workload2']
   card['counts']={'workloads_attempted':2,'workloads_finished':sum(int(x['done']) for x in (first,second)),'first_premature_finish_attempts':first['wrong_premature_finish'],'first_invalid_arguments':first['invalid_arguments']}
   card['failure']='On the first workload Tilly attempted to finish three times before comparing the model results. Memory pressure interrupted the second workload.'
  else:
   card['counts']={'accepted_actor_actions':o['actor_actions'],'invalid_actor_actions':o['actor_invalid_actions'],'cases_per_reference_model':o['source_cases']}
   card['metrics']['reference_driver']=o['reference_result'];card['failure']=o['actor_failure']
  card['next']='Train on verified action sequences across distinct workflows, then test the whole comparison on new cases.'
 if rid=='tilly-sft-intake-v1':card['question']='Can simulated operator episodes be prepared for later training?';card['change']='Data preparation only; no model training or adapter.';card['counts'].update({'simulated_episodes':2,'masked_decision_samples':16,'workflow_families':1});card['next']='Gather source-disjoint data and an agreed dev set before training.'
 if rid.startswith('source-identified:'):card['unknowns']['run_id']='Collector-assigned source label; source has no explicit run ID.'
 if any(x in state for x in ('failed','refused','no_promotion')):card['verdict']='binned'
 return card

def enrich(card):
 rid=card['run_id'];base='training/macbook-curry-1p7b/'
 if rid=='source-identified:calendar-revisions-v4-production':
  card['question']='Can synthetic calendar revision cases pass strict source-grounded review?';card['change']='V4 production, 30 distinct synthetic cases.';card['counts']={'attempted':30,'strict_pass':26,'strict_reject':4};card['metrics']={'strict_pass':'26/30'};card['failure']='One incorrect nonexistent-time claim; three valid DST-gap clarifications were nevertheless rejected by the strict judge and remain rejects.';card['next']='Improve judge handling of DST-gap clarifications without promoting rejected rows.';return card
 if rid=='source-identified:curry-teacher-ceiling-comparison':
  card['question']='How do two teachers follow the strict Curry generated-post contract on the reused dev panel?';card['change']='Paired teacher outputs on eight previously exposed fictional briefs; no training.';card['models']={'teacher':['@cf/qwen/qwen3.8-27b','@cf/google/gemma-4-26b-a4b-it'],'judge':'@cf/openai/gpt-oss-120b'};card['counts']={'cases_per_teacher':8,'teacher_calls':16,'judge_calls':16};card['metrics']={'qwen_strict':'8/8','gemma_strict':'0/8','lead_content_voice_each':'8/8','judge_qwen':'8/8','judge_gemma':'7/8'};card['failure']='Gemma fenced all eight JSON responses; one content judgment disagreed with the lead.';card['cost']={'by_model':{'qwen_teacher_usd':0.0024034,'gemma_teacher_usd':0.000373,'judge_for_qwen_usd':0.0023971,'judge_for_gemma_usd':0.0025506},'total_estimated_usd':0.0077241,'held_usd':0,'basis':'Token estimates; not invoices.'};card['next']='Use an untouched source-disjoint panel before drawing general quality conclusions.';return card
 if rid=='source-identified:luna-v3-controller-replay':
  card['question']='Can Luna choose allowed local controller actions with simulated receipt feedback?';card['change']='Three packs of five scenarios; two model turns per pack.';card['models']={'controller':'gpt-5.6-luna'};card['counts']={'model_requests':6,'proposals':15,'simulated_receipts':15};card['failure']='No native tool execution or verified native terminal goal; receipts are simulated.';card['next']='Qualify against authorized real tool transport with bounded test cases.';return card
 if rid=='source-identified:imac-role-v2c-baseline':
  card['question']='How does plain Qwen3 1.7B perform on the frozen run-reading dev set?';card['models']={'base':'Qwen3 1.7B MLX','device':'iMac'};card['counts']={'cases':24,'parsed':24,'exact':1};card['metrics']={'exact':'1/24','wilson_95':[0.007,0.202]};card['failure']='Source/status/reasoning errors were identified; this synthetic development set is not naturalistic or heldout.';card['next']='Compare the candidate under identical conditions and complete independent review.';return card
 if rid=='source-identified:calculator-anchored-correction-v1':
  card['question']='Retrospective Tilly interpretation: Do calculator-grounded examples improve exact fields and grounded summaries?';card['change']='Train a local Qwen3 4B correction on 32 synthetic calculator-receipt pairs.';card['dataset']=[{'id':path,'sha256':ref(path)['sha256'],'size':size,'licence':None,'checks':check} for path,size,check in [('training/anchored-correction-v1/train.jsonl',32,'Programmatic identity/arithmetic checks, synthetic.'),('training/calculator-dev-v2.jsonl',20,'Frozen dev, disjoint numeric tuples; shared synthetic template.')]];card['models']={'base':'Qwen3 4B MLX 4-bit','device':'iMac'};card['metrics']={'baseline_fields':'20/20','candidate_fields':'19/20','baseline_joint':'10/20','candidate_joint':'19/20','paired_joint_delta_pp':45,'paired_bootstrap_95_ci_pp':[20,70]};card['counts']={'dev_cases':20,'paired_wins':10,'paired_losses':1};card['failure']='Candidate copied one field incorrectly, failing the predeclared no-worse exact-field gate despite improved summary score.';card['verdict']='binned';card['next']='Retrospective Tilly interpretation: repair exact-field reliability and retest on independently authored examples.';card['cost']={'provider_usd':0,'basis':'Local training and inference; electricity unmeasured.'};card['receipts']+=[ref('training/ANCHORED_PROTOCOL.md'),ref('training/anchored-disposition.json')];return card
 if rid=='source-identified:run-reading-original-4b':
  card['dataset']=[{'id':path,'sha256':ref(path)['sha256'],'size':size,'licence':None,'checks':check} for path,size,check in [('training/mlx-data-v1/train.jsonl',17,'Strict parsed synthetic subset, see PROTOCOL.md.'),('training/heldout-v2.jsonl',60,'Frozen numeric-disjoint synthetic set; same templated task family.')]];card['receipts'].append(ref('training/PROTOCOL.md'));card['question']='Does a Qwen3 4B adapter improve strict run-reading over plain base?';card['change']='Rank-8 local adapter versus plain on 60 numerically disjoint but templated cases.';card['models']={'base':'Qwen3 4B MLX 4-bit','device':'iMac'};card['metrics']={'baseline_strict':'27/60','candidate_strict':'7/60','paired_delta_pp':-33.3,'paired_bootstrap_95_ci_pp':[-48.3,-18.3]};card['counts']={'baseline':60,'candidate':60,'candidate_numeric_mismatch':53};card['failure']='Candidate regressed, including 53 numeric mismatches; JSON parseability alone was insufficient.';card['verdict']='binned';card['next']='Test scaled and prompt-matched variants on a newly frozen set; inspected set cannot confirm revision.';card['cost']={'provider_usd':0,'basis':'No paid calls; electricity unknown'};return card
 if rid not in ('macbook-curry-qwen1p7-20261124-v1','macbook-curry-1p7-template-ablation-v1'):return card
 ab='template-ablation' in rid;card['experiment_id']='curry-qwen-1p7b-generated-post';card['question']='Does the canonical prompt template improve structure without weight changes?' if ab else 'Does the last-four-block LoRA improve source-grounded Curry drafts over plain base?';card['change']='Canonical chat template versus old template; same base, exploratory reuse of dev.' if ab else '14 batch-one rank-4 q_proj LoRA steps on the last four blocks versus unadapted base.'
 card['dataset']=[{'id':'curry-original-train','sha256':'22fabbb1b7927f65576d205b1dc2c1bb0594a574e7308909314d74e3a5ac6497','size':14,'licence':None,'checks':'Frozen, lead-reviewed synthetic examples; see FREEZE.json.'},{'id':'curry-generated-post-dev','sha256':'5cebdea4ff2dae99c7915b86b110c5345c4a1194269333d08ae72a1f2350d56d','size':8,'licence':None,'checks':'Eight fictional source-disjoint families; source-grounded blind review.'}]
 if ab:card['dataset']=card['dataset'][1:]
 card['models'].update({'base':'Qwen/Qwen3-1.7B-MLX-4bit','revision':'21457c6f51ed54a7c16e988c0844db973815c137','weights_sha256':'42e688d626b3e144bf721af7517a82f3ea7e97bb5764fef1c89942bf9165072a','model_licence':'Apache-2.0'})
 card['settings'].update({'decoder':'greedy','output_token_cap':256,'thinking':'no-thinking rendering','seed':None})
 if ab:
  card['settings']['thinking']='old template ignored no-thinking flag; canonical suffix applied'
  card['metrics'].update({'old_parseable':'0/8','canonical_parseable':'7/8','old_strict_schema':'0/8','canonical_strict_schema':'5/8','old_user_ready':'0/8','canonical_user_ready':'0/8','semantic_review':'completed; condition masking imperfect','paired_differences_percentage_points':{'parseable':87.5,'strict_schema':62.5,'user_ready':0},'paired_family_percentile_bootstrap_95_ci_percentage_points':{'parseable':[62.5,100],'strict_schema':[25,87.5],'user_ready':[0,0]},'ci_method':'Exact distribution of paired family bootstrap wins: Binomial(n=8,p=wins/8)/8; eight reused dev families; degenerate [0,0] does not establish equivalence.'});card['counts'].update({'paired_cases':8,'cutoff_each_arm':1});card['failure']='One cutoff in each arm; source review found incorrect or contradictory facts and missing draft content.';card['next']='Use a fresh heldout panel and improve factual grounding before any promotion.';card['verdict']='inconclusive';card['unknowns'].pop('confidence_interval',None)
 else:
  card['settings'].update({'rank':4,'target':'q_proj last four layers','optimizer':'SGD','learning_rate':0.0001,'batch':1,'steps':14,'scale':2,'dropout':0,'seed':20261124});card['metrics'].update({'baseline_acceptable':'0/8','candidate_acceptable':'0/8','paired_difference':'0/8','cluster_bootstrap_ci':'[0,0] for these eight dev families; degenerate, not general equivalence','heldout':'not opened'});card['counts'].update({'paired_cases':8,'severe_each_arm':6,'cutoff_each_arm':1,'paired_wins':0,'paired_losses':0});card['failure']='Both arms included stale or conflicting facts on six of eight cases; one response per arm was cut off. Both blinded byline copies have an apostrophe encoding discrepancy versus raw; do not call those copies byte-exact.';card['next']='Revise instruction template or training, then run a new frozen comparison before heldout.';card['verdict']='binned';card['unknowns'].pop('confidence_interval',None)
 card['time']['watchdog_preflight_to_after_seconds']=19 if ab else 41;card['time']['basis']='Sampled watchdog preflight through after record, not isolated inference latency.';card['receipts'].append(ref(base+('ablation-telemetry.jsonl' if ab else 'remote-telemetry.jsonl')))
 card['cost']={'by_model':{'Qwen/Qwen3-1.7B-MLX-4bit':{'baseline_provider_usd':0,'candidate_provider_usd':0}},'provider_usd':0,'basis':'No paid inference; electricity unmeasured','held_usd':None}
 if not ab:
  card['cost']['upstream_accepted_targets_only']={'teacher_model':'@cf/google/gemma-4-26b-a4b-it','teacher_estimated_usd':0.0005667,'independent_judge_model':'@cf/openai/gpt-oss-120b','judge_estimated_usd':0.0032627,'total_estimated_usd':0.0038294,'settled_receipts':28,'limitation':'14 accepted targets only; excludes discarded acquisition attempts and is not a local run charge.'};card['receipts'].append(ref(base+'training-target-provenance.json'))
 card['receipts']+=([ref(base+'ABLATION_RECEIPT.md'),ref('research-journal/papers/curry-1p7b/reproduce-v3/analyze.py'),ref('research-journal/paired_ablation_ci.py')] if ab else [])+[ref(base+'PROTOCOL.md'),ref(base+'RECEIPT.md'),ref(base+'dev-panel/CARD.md'),ref('training/pc-curry-v1/FREEZE.json'),ref(base+'remote-MODEL_RECEIPT.json')];return card
def collect():
 paths=[]
 for pattern in ('*STATUS.json','*status.json'):
  paths.extend(ROOT.rglob(pattern))
 paths=sorted(set(paths)); cards={};excluded=[];duplicate=[]
 for p in paths:
  rel=p.relative_to(ROOT).as_posix()
  if rel.startswith('research-journal/') or any(x in rel for x in ('/tmp/','/fixture/','/node_modules/','/research-journal/','/models/','/model/','/native-observation/')) or rel=='STATUS.json':continue
  try:card=from_status(p)
  except (OSError,ValueError,UnicodeError) as exc:excluded.append({'path':rel,'reason':type(exc).__name__});continue
  if not card:
   why=('Campaign aggregate status; timestamped batch invocations are separately carded.' if rel in ('campaign/EXPANSION_STATUS.json','campaign/ORACLE_STATUS.json') else 'Qualification aggregate reports synthetic fixture passed but qualification not run; not a separate run receipt.' if rel=='recall-qualification/STATUS.json' else 'No explicit run_id or job; source retained, not counted as run.')
   excluded.append({'path':rel,'reason':why});continue
  rid=card['run_id']
  if rid in cards:
   duplicate.append({'run_id':rid,'paths':[cards[rid]['provenance']['source'],rel]})
   # Lead review is an evidence attachment, not a competing state receipt.
   if 'LEAD_STATUS' in rel:cards[rid]['receipts'].append(ref(rel));continue
   if str(card['observed_at'])<=str(cards[rid]['observed_at']):cards[rid]['receipts'].append(ref(rel));continue
   card['receipts']+=cards[rid]['receipts']
  cards[rid]=card
 # Supplement with preserved result events naming a run ID; never turn supervisor/event/watch records into runs.
 feed=ROOT/'registration/incoming-events.jsonl'
 if feed.exists():
  for line in feed.read_text(encoding='utf8').splitlines():
   e=json.loads(line);o=e.get('observed',{});rid=o.get('run_id');rel=e.get('source',{}).get('path','')
   if e.get('kind')=='batch' and rel.startswith('campaign/'):
    batch=e['entity_id'];c=new(batch,'campaign-'+Path(rel).stem,rel);c['question']='Run the scheduled campaign batch and record completion.';c['change']='Historical timestamp-identified campaign invocation; model and quality join not established.';c['observed_at']=o.get('end') or o.get('ended') or o.get('start') or o.get('started');c['counts']={k:o[k] for k in ('scheduled','complete','target') if isinstance(o.get(k),int)};c['time']={'started':o.get('start') or o.get('started'),'ended':o.get('end') or o.get('ended')};c['provenance'].update({'event_record_sha256':e['source'].get('sha256'),'byte_offset':e['source'].get('byte_offset'),'reported_state':o.get('state_observed')});c['unknowns']['score']='Batch record has no verified case-score join.'
    start=o.get('start') or o.get('started');end=o.get('end') or o.get('ended')
    if start and end:
     try:
      detail=source_batch(ROOT,rel,start,end);out=J/'campaign-batches'/ (sha(batch.encode())[:20]+'.json');put(out,stable(detail));cases=detail['cases'];scored=[v for v in cases if v['machine_accepted'] is not None];accepted=sum(v['machine_accepted'] for v in scored);c['dataset']=[{'id':rel.replace('runs.jsonl','rows.jsonl')+'#'+start,'sha256':detail['source_files'][2]['sha256'],'size':len(cases),'licence':None,'checks':'Teacher call key joined to attempt in invocation window; individual synthetic scenario hashes in sidecar. Underlying rows file hash covers all batches.'}];c['models']={'teachers':sorted({v['teacher'] for v in cases if isinstance(v['teacher'],str)}),'judges':sorted({v['judge'] for v in cases if isinstance(v['judge'],str)})};c['counts'].update({'teacher_attempts':detail['teacher_attempt_count'],'case_records':len(cases),'machine_scored':len(scored),'machine_accepted':accepted,'machine_rejected':len(scored)-accepted,'unscored':len(cases)-len(scored),'unmatched_call_attempts':detail['unmatched_call_attempt_count']});c['metrics']={'machine_accepted':f'{accepted}/{len(scored)}' if scored else None,'source_review':'Not established by machine acceptance; see case metadata.'};c['cost']={'by_model_estimated_usd':detail['by_model_estimated_usd'],'by_model_reported_holds_usd':detail['by_model_reported_holds_usd'],'basis':'Unique call keys joined to attempt timestamps; token estimates, not invoices; unmatched attempts have unknown cost.'};c['question']='Retrospective Tilly interpretation: How reliably did this bounded synthetic generation batch pass its recorded checks?';c['next']='Retrospective Tilly interpretation: audit case-level evidence and source review, then qualify source-disjoint cases before training.';c['change']='Historical finite batch; see exact case and call join sidecar.';c['receipts']+=detail['source_files']+[ref(out.relative_to(ROOT).as_posix())];c['unknowns'].pop('score',None);c['unknowns']['source_review']='Machine pass is not proof of human or independent source acceptance.';c['provenance']['join_method']=detail['method']
     except (OSError,ValueError,KeyError,TypeError) as exc:c['unknowns']['join']='Source join unavailable: '+type(exc).__name__
    cards[batch]=c;continue
   if e.get('kind')!='result' or not isinstance(rid,str) or not rid or rid in cards or rel.startswith('campaign/'):continue
   c=new(rid,rid,rel);c['observed_at']=o.get('timestamp_utc') or o.get('updated_at') or e['source'].get('file_modified_utc');c['models']={k:o[k] for k in ('model','device') if k in o};c['cost']={k:o[k] for k in ('cost_usd','cost_basis','held_usd') if k in o};c['provenance']['event_record_sha256']=e['source'].get('sha256');c['provenance']['reported_state']=o.get('state') or o.get('status');cards[rid]=c
 # Explicitly source-identified side lanes; one card per documented run, never per watcher sample.
 side=[('source-identified:run-reading-original-4b','run-reading-original','training/FINAL_REPORT.md','Qwen3 4B adapter regressed on synthetic strict-field evaluation.','binned'),('source-identified:calculator-anchored-correction-v1','run-reading-calculator-correction','training/FINAL_REPORT.md','Calculator-receipt correction failed exact-field gate.','binned'),('gemma-blockwise-real-v1','gemma-12b-blockwise','gemma/12b-trial-v1/BLOCKWISE_RECEIPT.md','One streamed 12B mechanics pilot; source-ID target produced uninformative zero displayed loss.','inconclusive'),('gemma-blockwise-real-answer-v1','gemma-12b-blockwise','gemma/12b-trial-v1/BLOCKWISE_RECEIPT.md','Post-hoc answer-token trial: one train and one reused dev token, one nonzero adapter update, no fresh heldout or retained adapter.','inconclusive'),('luna-cli-route-replay-v1','luna-tool-routing','luna-routing/runtime/ROUTE_REPLAY_READOUT.md','Real Luna CLI decisions; 32/32 allowlisted proposals and 32/32 deterministic simulated returns, not real tool execution.','inconclusive'),('qwen-dock-cap-256','tilly-embedded-dock-ceiling','behavior/CEILING_COMPARISON.md','Real local request: 256 output-token limit ended in length, incomplete visible answer; synthetic fixture.','inconclusive'),('qwen-dock-cap-768','tilly-embedded-dock-ceiling','behavior/CEILING_COMPARISON.md','Real local requests: safe evidence and navigation were not completed; unrelated tool requests refused; 768 condition is diagnostic, not a controlled benchmark.','inconclusive')]
 for rid,exp,rel,summary,verdict in side:
  if not (ROOT/rel).is_file():continue
  c=new(rid,exp,rel);c['observed_at']=datetime.datetime.fromtimestamp((ROOT/rel).stat().st_mtime,datetime.timezone.utc).isoformat();c['change']=summary;c['verdict']=verdict;
  if rid.startswith('qwen-dock-cap-'):c['question']='Can the embedded dock answer an evidence request and perform safe navigation without unrelated actions?';c['models']={'model':'Qwen3 4B via local Ollama','fixture':'isolated synthetic legacy starter'};c['settings']={'output_token_cap':256 if rid.endswith('256') else 768};c['failure']='No completed evidence answer; in 768 condition no navigation and unrelated tool requests refused.';c['next']='Separate thinking from output, cap retries, scope tools and verify action receipts.'
  c['unknowns']['run_id']='Source-identified label, not a native Labs registration.';cards[rid]=enrich(c)
 # Ledger entries are classified, not silently converted into runs.
 f=ROOT/'registration/incoming-events.jsonl';kind={};supervisors=set()
 if f.exists():
  for line in f.read_text(encoding='utf8').splitlines():
   e=json.loads(line);k=e.get('kind','unknown');kind[k]=kind.get(k,0)+1
   if e.get('source',{}).get('path')=='campaign/live/events.jsonl':supervisors.add(e.get('entity_id'))
 inv=[]
 for p in sorted(ROOT.rglob('*')):
  if p.is_file() and p.suffix.lower() in ('.md','.json') and ('receipt' in p.name.lower() or 'report' in p.name.lower() or p.name.lower().endswith('result.json')):
   rel=p.relative_to(ROOT).as_posix()
   if not rel.startswith(('research-journal/','native-observation/')) and not any(x in rel for x in ('/research-journal/','/node_modules/','/native-observation/','/fixture/','/tmp/')):inv.append(rel)
 for card in cards.values():enrich(card)
 cited={r['path'] for c in cards.values() for r in c['receipts']};candidates=[x for x in inv if x not in cited];classification=[]
 for rel in candidates:
  rid=None;reason=None;category='unresolved';name=Path(rel).name
  if rel=='datasets/calendar-revisions/receipt.json':rid='source-identified:calendar-revisions-v4-production'
  elif rel=='local-tilly/sft-intake-v1/replay-report.json':rid='tilly-sft-intake-v1'
  elif rel=='luna-routing/runtime/v3_controller/pack_receipts.json':rid='source-identified:luna-v3-controller-replay'
  elif rel=='tilly-live/research-curry-ceiling/RECEIPT.md':rid='source-identified:curry-teacher-ceiling-comparison'
  elif rel in ('training/pc-stream/role-v1/base-receipt.json','training/pc-stream/role-v1/dev-training-result.json'):rid='source-identified:pc-role-v1-operator'
  elif rel=='training/pc-stream/role-v1/RESULT.json':rid='source-identified:pc-role-v1-preflight-attempt'
  elif rel in ('training/pc-stream/role-v2c/IMAC_FINAL_REPORT.md','training/pc-stream/role-v2c/imac-live-training-result.json','training/pc-stream/role-v2c/imac-sequential-imac-training-result.json'):rid='source-identified:imac-role-v2c-sequential-retry'
  elif rel=='training/pc-stream/role-v2c/EXCLUSIVE_RECEIPT.json':rid='source-identified:pc-role-v2c-exclusive-preflight'
  elif rel in ('training/pc-stream/role-v2c/imac-baseline-imac-base-receipt.json','training/pc-stream/role-v2c/IMAC_BASELINE_RECEIPT.md'):rid='source-identified:imac-role-v2c-baseline'
  elif rel.startswith('receipt-slot-v2/'):rid='tilly-receipt-slot-4b-20261124-v2'
  elif rel.startswith('receipt-slot-v3/'):rid='tilly-receipt-slot-4b-20261124-v3'
  elif rel.startswith('training/macbook-curry-1p7b/') and name.startswith('ablation-'):rid='macbook-curry-1p7-template-ablation-v1'
  elif rel.startswith('training/macbook-curry-1p7b/') and name.startswith('remote-'):rid='macbook-curry-qwen1p7-20261124-v1'
  elif rel.startswith('training/macbook-curry-v1/') and (name.startswith('layerwise-v2') or name=='LAYERWISE_RECEIPT.md'):rid='macbook-curry-layerwise-4b-probe-20261124-v2'
  elif rel.startswith('training/macbook-curry-v1/') and name in ('ranking-probe-result.json','RANKING_RECEIPT.md'):rid='macbook-curry-ranking-20261124-v1'
  elif rel.startswith('training/macbook-curry-v1/') and name in ('RANKING_V2_RECEIPT.md','v2-trial-result.json','v2-probe-result.json'):rid='macbook-curry-ranking-20261124-v2'
  elif rel.startswith('training/macbook-curry-v1/') and name in ('PROBE_RECEIPT.md','remote-probe-result.json'):rid='macbook-curry-qproj-probe-20261124-v1'
  elif rel=='training/macbook-curry-v1/REPORT.md':rid='macbook-curry-4b-feasibility-20261124'
  elif rel.startswith('local-tilly/probe/') and 'constrained' in name.lower():rid='local-tilly-constrained-macbook-v1'
  elif rel.startswith('local-tilly/probe/'):rid='local-tilly-operator-macbook-v1'
  elif rel=='training/pc-stream/role-v2c/IMAC_STOP_RECEIPT.md':rid='source-identified:imac-role-v2c-original-stop'
  elif rel=='training/pc-stream/role-v1/OPERATOR_REPORT.md' or rel=='training/pc-stream/role-v1/OPERATOR_RESULT.json':rid='source-identified:pc-role-v1-operator'
  elif rel=='training/FINAL_REPORT.md':rid='source-identified:run-reading-original-4b'
  elif rel.startswith('datasets/guth/notebook-scenarios/') and rel.endswith('receipt.json'):
   obj=json.loads((ROOT/rel).read_text(encoding='utf8'));rid=obj.get('job')
  elif rel.startswith('training/diag-') and rel.endswith('-result.json'):rid='source-identified:'+rel.removeprefix('training/').removesuffix('-result.json')
  elif rel.startswith('training/macbook-curry-v1/') and name in ('layerwise-v1-probe-result.json','tiny-v3-probe-result.json','v2-fp32-diag-probe-result.json'):rid='source-identified:macbook-curry-'+name.removesuffix('-result.json')
  if rid:
   if rid not in cards:
    c=new(rid,rid,rel);c['observed_at']=datetime.datetime.fromtimestamp((ROOT/rel).stat().st_mtime,datetime.timezone.utc).isoformat();c['unknowns']['run_id']='Collector source identifier; no native registration implied.';cards[rid]=enrich(c)
   elif not any(r['path']==rel for r in cards[rid]['receipts']):cards[rid]['receipts'].append(ref(rel))
   category='linked_run';reason='Run receipt or documented component attached to the identified run.'
  elif rel=='datasets/curry/generated-posts-qualification/receipt.json':category='aggregate_evidence';reason='Shared aggregate receipt for seven separately carded qualification versions; not an eighth run.'
  elif rel=='campaign/triage-refill/RESULT.json':category='linked_existing_card';rid='guth-triage-refill-20261124-v1';reason='Terminal result belongs to separately wrapped triage card; collector leaves its reviewed card unchanged.'
  elif rel=='training/pc-stream/role-v2c/IMAC_HARDWARE_MODEL_RECEIPT.json':category='non_run_evidence';reason='Hardware/model capability receipt; not a separate training run.'
  elif rel=='training/pc-stream/role-v2c/SCORER_FIXTURE_RESULT.json':category='non_run_evidence';reason='Synthetic scorer fixture, not measured model quality.'
  elif rel.startswith('campaign/live/drain-receipt-'):category='non_run_evidence';reason='Supervisor drain/operational receipt; not a separate experiment.'
  elif 'DOWNLOAD_RECEIPT' in rel or 'download-receipt' in rel:category='non_run_evidence';reason='Model download provenance; acquisition, not training or evaluation.'
  elif rel.startswith('meter/') or rel.startswith('evaluations/receipt-renderer/'):category='non_run_evidence';reason='Metering or source-derived explanation receipt; not a separate measured experiment.'
  elif rel.startswith('training/pc-stream/') and ('merge-receipt' in rel or 'resume-receipt' in rel):category='non_run_evidence';reason='Artifact lifecycle receipt; not itself an experiment.'
  elif rel.startswith('datasets/tilly/run-reading/'):category='non_run_evidence';reason='Dataset extraction provenance; no separate run identity in this receipt.'
  elif rel.startswith('training/pc-curry-v1/'):category='non_run_evidence';reason='Baseline receipt pending comparison join; not independently countable from this path alone.'
  classification.append({'path':rel,'category':category,'run_id':rid,'reason':reason or 'Insufficient evidence to identify run versus component; source retained for review.'})
 # Separate versions are actual qualification batches; the shared receipt is not an extra teacher call.
 qp=ROOT/'datasets/curry/generated-posts-qualification/receipt.json'
 if qp.is_file():
  for version,v in json.loads(qp.read_text(encoding='utf8')).get('versions',{}).items():
   rid='source-identified:curry-generated-posts-'+version;c=new(rid,'curry-generated-posts-qualification',qp.relative_to(ROOT).as_posix());c['question']='Which synthetic generated-post proposals pass qualification?';c['observed_at']=datetime.datetime.fromtimestamp(qp.stat().st_mtime,datetime.timezone.utc).isoformat();c['counts']={k:v[k] for k in ('completed_rows','automatic_joint_passes','training_exported') if k in v};c['models']={'teacher_counts':v.get('teacher_counts')};c['next']='Use source review and a separately frozen evaluation before admission.';cards[rid]=c
 for rid,card in sorted(cards.items()):write_card(card)
 unmapped=[x['path'] for x in classification if x['category']=='unresolved']
 cov={'schema':'tilly.run-card-coverage.v1','cards_this_collect':len(cards),'run_ids':sorted(cards),'status_files_excluded':excluded,'duplicate_run_id_sources':duplicate,'observation_ledger_counts':kind,'campaign_supervisor_ids_not_experiment_count':len(supervisors),'receipt_classification':classification,'receipt_candidates_not_yet_mapped_to_cards':unmapped,'notes':['A status with explicit run_id/job is a source-reported run, not proof it started. Event, watchdog and supervisor counts are not experiment counts.','Unmapped candidate receipts may describe already captured runs, components, or additional runs; inspect before claiming completeness.','Manual and wrapper cards may exist beyond this collector count.']}
 from coverage_report import update_coverage
 cov=update_coverage(ROOT,J,cov)
 put(J/'coverage.json',stable(cov));rollup()
 print(json.dumps({'cards_from_status':len(cards),'excluded_statuses':len(excluded),'unmapped_receipt_candidates':len(unmapped),'observation_ledger_counts':kind,'supervisors_not_runs':len(supervisors)}))

def rollup():
 cards=[json.loads(p.read_text(encoding='utf8')) for p in C.glob('*.json')];groups={}
 for c in cards:
  name=sha(c['run_id'].encode())[:20]
  put(C/(name+'.md'),render_card(c,ROOT,J,name,refresh_figure(c,ROOT,J,name)))
  groups.setdefault(c['experiment_id'],[]).append(c)
 entries=['# Experiment recaps','','One recap per current experiment group.','']
 for exp,cs in sorted(groups.items()):
  word='run' if len(cs)==1 else 'runs'
  entries.append(f"- [{exp}]({sha(exp.encode())[:20]}.md) · {len(cs)} {word}")
 put(E/'INDEX.md','\n'.join(entries)+'\n')
 builds={}
 for path in sorted((J/'builds').glob('*/manifest.json')):
  try:manifest=json.loads(path.read_bytes())
  except (OSError,ValueError) as exc:
   print(f'Could not index build manifest {path}: {exc}',file=sys.stderr);continue
  if isinstance(manifest,dict) and isinstance(manifest.get('experiment_id'),str) and (path.parent/'BUILD.md').is_file():
   builds.setdefault(manifest['experiment_id'],[]).append(path)
 for exp,cs in groups.items():
  ordered=sorted(cs,key=lambda item:(str(item.get('observed_at') or ''),item['run_id']))
  lines=['# '+exp,'',f'{len(ordered)} recorded run(s).','']
  for path in builds.get(exp,[]):
   lines += [f"[Build paper]({link_to(path.parent/'BUILD.md',E)}) · [Build manifest]({link_to(path,E)})",'']
  for card in ordered:
   rid=card['run_id'];filename=sha(rid.encode())[:20]
   lines += [f"## {card['question'] or rid}",'',f"**{card['verdict'].capitalize()}** · {card['observed_at'] or 'Date unrecorded'} · [Run card](../cards/{filename}.md)",'']
   lines += [str(brief_result(card,J)),'',*[line+'  ' for line in machine_and_models(card)],'']
   figure=refresh_figure(card,ROOT,J,filename)
   if figure:lines += [f"![Run results]({link_to(figure,E)})",'']
   if card['change']:lines += [str(card['change']),'']
   for field,title in [('metrics','Results'),('counts','Counts')]:
    values=card.get(field)
    if values:
     lines += [f"**{title}**",'']
     lines += [f"- {label.capitalize()} · {value}" for label,value in value_rows(values)]
     lines.append('')
   if card['failure']:lines += [f"Observed failure — {card['failure']}",'']
   if card['next']:lines += [f"Next step — {card['next']}",'']
  put(E/(sha(exp.encode())[:20]+'.md'),'\n'.join(lines))
 weeks={}
 for c in cards:
  try:dt=datetime.datetime.fromisoformat(c['observed_at'].replace('Z','+00:00'));y,w,_=dt.isocalendar();week=f'{y}-W{w:02}'
  except (TypeError,ValueError,AttributeError):week='undated'
  weeks.setdefault(week,[]).append(c)
 for week,cs in weeks.items():
  lines=['# Lab log '+week,'','Recorded run cards grouped by source observation date. Dates are observations, not necessarily execution dates.','']
  lines += weekly_highlights(J,cs,sha)
  for c in sorted(cs,key=lambda x:(str(x['observed_at']),x['run_id'])):lines.append(f"- {c['observed_at'] or 'date unknown'} — [{c['run_id']}](../cards/{sha(c['run_id'].encode())[:20]}.md): {c['verdict']}; {c['failure'] or c['provenance'].get('reported_state','outcome not reported')}; counts {json.dumps(c['counts'],ensure_ascii=False)}; next {c['next'] or 'not reported'}.")
  put(W/(week+'.md'),'\n'.join(lines)+'\n')
 put(J/'RUN-CARDS.md','# Run cards\n\nExplicit source run IDs only. See coverage.json for excluded event/watchdog records and unmapped source candidates.\n\n'+'\n'.join(f"- [{c['run_id']}](cards/{sha(c['run_id'].encode())[:20]}.md) — {c['verdict']}" for c in sorted(cards,key=lambda x:x['run_id']))+'\n')

def run(spec,cmd):
 import signal
 old_handler=signal.signal(signal.SIGTERM,lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
 card=json.loads(Path(spec).read_text(encoding='utf8'));card['schema']='tilly.run-card.v1';card.setdefault('unknowns',{});card.setdefault('provenance',{});card.setdefault('receipts',[]);card.setdefault('verdict','inconclusive');card.setdefault('time',{});card.setdefault('environment',{})['launcher_platform']=platform.system()+' '+platform.machine();card['time']['started']=now();card['observed_at']=card['time']['started'];write_card(card)
 child=None
 def reap():
  if child is None:return True
  if child.poll() is not None:return True
  try:
   child.terminate()
   try:child.wait(timeout=5)
   except subprocess.TimeoutExpired:
    child.kill();child.wait(timeout=5)
   return child.poll() is not None
  except (OSError,subprocess.TimeoutExpired):return child.poll() is not None
 try:
  stops=J/'stops';stops.mkdir(exist_ok=True);stop=stops/(sha(card['run_id'].encode())[:20]+'.stop')
  if stop.exists():raise RuntimeError('stop marker already present; inspect before starting')
  child=subprocess.Popen(cmd)
  while child.poll() is None:
   if stop.exists():
    card['provenance']['child_reaped']=reap();card['provenance']['termination']='stopped_by_marker';break
   time.sleep(.2)
  card['provenance']['exit_code']=child.returncode;card['provenance'].setdefault('termination','completed' if child.returncode==0 else 'error');returncode=child.returncode
 except KeyboardInterrupt:
  signal.signal(signal.SIGTERM,signal.SIG_IGN);card['provenance']['child_reaped']=reap();card['provenance']['termination']='interrupted';returncode=130
 except Exception as exc:
  card['provenance']['child_reaped']=reap();card['provenance']['termination']='launch_error' if child is None else 'runtime_error';card['failure']=type(exc).__name__;returncode=1
 finally:
  card['time']['ended']=now();card['observed_at']=card['time']['ended'];write_card(card);rollup();signal.signal(signal.SIGTERM,old_handler)
 return returncode
if __name__=='__main__':
 if len(sys.argv)==1 or sys.argv[1]=='collect':collect()
 elif sys.argv[1]=='run' and '--' in sys.argv:
  sep=sys.argv.index('--');sys.exit(run(sys.argv[2],sys.argv[sep+1:]))
 else:raise SystemExit('Usage: run_card.py collect | run <card.json> -- <command> [args...]')
