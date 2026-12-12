from pathlib import Path
import json, collections,os

def update_coverage(root,j,cov):
 cards=[json.loads(p.read_text(encoding='utf8')) for p in (j/'cards').glob('*.json')];ids=[c['run_id'] for c in cards]
 if len(ids)!=len(set(ids)):raise ValueError('duplicate run IDs')
 generated=set(cov['run_ids']);extra=sorted(set(ids)-generated);class_counts=dict(collections.Counter(x['category'] for x in cov['receipt_classification']))
 gaps={'dataset':sum(not c.get('dataset') for c in cards),'question':sum(not c.get('question') for c in cards),'failure':sum(not c.get('failure') for c in cards),'next':sum(not c.get('next') for c in cards)}
 batches=[c for c in cards if c['run_id'].startswith('batch:campaign/')];joined=sum(1 for c in batches if c.get('counts',{}).get('teacher_attempts')==c.get('counts',{}).get('case_records')==c.get('counts',{}).get('scheduled') and c.get('counts',{}).get('unmatched_call_attempts')==0)
 cov.update({'total_card_files':len(cards),'additional_wrapped_or_manual_run_ids':extra,'card_field_gaps':gaps,'receipt_classification_counts':class_counts,'campaign_batches_joined':joined,'campaign_batches_total':len(batches)})
 text=f'''# Run-card coverage and verification

The compiler-facing inventory is `RUN-CARDS.md`; schema and revision rules are in `CARD-SCHEMA.md`. This collection has **{len(cards)} distinct run cards**: {cov['cards_this_collect']} from the source collector and {len(extra)} additional wrapped or manual cards. That total includes **{len(batches)} timestamped historical campaign batches**, of which {joined} have matching scheduled, teacher-attempt and case-record counts and no unmatched call attempts. Case and call joins rely on exact keys and nonoverlapping invocation windows; costs are token estimates, not invoices. Machine acceptance is not source or human approval. Synthetic dataset licence or redistribution rights are not inferred.

The bounded receipt inventory classifies {sum(class_counts.values())} candidates: {json.dumps(class_counts,sort_keys=True)}; {len(cov['receipt_candidates_not_yet_mapped_to_cards'])} remain unresolved. Three source status aggregates without run IDs are explained in `coverage.json`. This inventory does not prove that all same-day artifacts were discovered. Current cards lacking fields: dataset {gaps['dataset']}, question {gaps['question']}, concrete failure {gaps['failure']}, next step {gaps['next']}; null means not established, not zero.

The dedicated Curry 1.7B SFT and template-ablation cards preserve source hashes, baseline and candidate counts, limits and offline reanalysis. SFT estimates separately report $0 direct local provider spend and $0.0038294 for teacher/judge on the 14 accepted targets only; other acquisition and electricity are excluded. Both blinded byline copies contain an apostrophe encoding discrepancy from raw source. The ablation's reused eight-case dev panel and imperfect masking do not establish general quality; degenerate intervals do not establish equivalence.

`test_campaign_enrichment.py` verifies the 18 current batch joins, unique teacher keys, source/sidecar hashes and no assigned licence. `test_run_card.py` exercises identical reruns, source correction retention, wrapper success, error and cooperative stop. Stop and interrupt attempt to terminate and reap the owned direct child with bounded waits; abrupt wrapper death, power loss or unreapable descendants require reconciliation from receipts. A source status does not prove present liveness.

Explicit one-shot feed refreshes run both collectors. The campaign owner installed a bounded best-effort hook in terminal finish/error/finally with unconditional lock cleanup; the stopped supervisor was not restarted to exercise it. New runs using the wrapper finalize automatically. Existing unwrapped MacBook producers are not retroactively enrolled: their owner requested no runtime edits, so their own orchestration or an explicit collection must supply finalization. No running Guth or service was changed.
'''
 p=j/'RUN-CARD-REPORT.md';data=text.encode('utf8')
 if not p.exists() or p.read_bytes()!=data:
  tmp=p.with_suffix('.tmp');tmp.write_bytes(data);os.replace(tmp,p)
 return cov
