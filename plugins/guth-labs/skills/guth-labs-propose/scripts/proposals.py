"""Validate and stage hash-bound experiment proposals. No network or model calls."""
import argparse, datetime, hashlib, json, math, os, pathlib, re, shutil, sys, tempfile, uuid

SCHEMA = 'guth.labs.experiment-proposal/v1'
FIELDS = set('schema id createdAt agentID agentName replyTo title kind situation hypothesis baseline intervention successCriteria regressionChecks stopRule family model controls metrics notebookPrompts visualization evidence cases repetitions memoryTokens guideCharacters disabledPercent maxModelCalls maxCostUSD authority'.split())
TEXT = 'agentID agentName replyTo title situation hypothesis baseline intervention successCriteria regressionChecks stopRule model visualization'.split()

def require(ok, message):
    if not ok: raise ValueError(message)

def string(value, label, maximum=8000):
    require(isinstance(value,str) and bool(value.strip()) and len(value)<=maximum, 'Invalid '+label)

def unique_object(pairs):
    result={}
    for key,value in pairs:
        require(key not in result,'Duplicate JSON field')
        result[key]=value
    return result

def validate_bytes(raw):
    require(len(raw)<=131072,'Packet exceeds 128 KiB')
    p=json.loads(raw.decode('utf-8'),object_pairs_hook=unique_object,parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Non-finite JSON number')))
    require(isinstance(p,dict) and set(p)==FIELDS,'Missing or unknown packet fields')
    require(p['schema']==SCHEMA and p['authority']=='proposal_only','Unsupported schema or authority')
    string(p['id'],'id',36); identity=uuid.UUID(p['id']); require(len(p['id'])==36,'Use a hyphenated UUID')
    string(p['createdAt'],'createdAt',40)
    require(re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?(?:Z|\+00:00)',p['createdAt']) is not None,'Use an ISO-8601 UTC timestamp')
    created=datetime.datetime.fromisoformat(p['createdAt'].replace('Z','+00:00'))
    require(created.tzinfo is not None and created.utcoffset()==datetime.timedelta(0),'createdAt must be UTC')
    for key in TEXT: string(p[key],key,120 if key=='title' else 200 if key in ['agentName','model'] else 8000)
    require(re.fullmatch(r'agent://guth/[a-z][a-z0-9-]{0,63}',p['agentID']) is not None and p['agentID']!='agent://guth/sol','Invalid canonical agent ID')
    require(p['kind'] in ['observed_issue','exploration'],'Invalid proposal kind')
    require(p['family'] in ['Memory','Evidence','Reasoning','Tools','Efficiency','Lineage'],'Invalid family')
    for key in ['controls','metrics','notebookPrompts']:
        require(isinstance(p[key],list) and 1<=len(p[key])<=12,'Invalid '+key)
        for item in p[key]: string(item,key)
    require(isinstance(p['evidence'],list) and len(p['evidence'])<=12,'Invalid evidence')
    require(p['kind']!='observed_issue' or len(p['evidence'])>0,'Observed issue needs evidence')
    for item in p['evidence']:
        require(isinstance(item,dict) and set(item)=={'label','locator','sha256'},'Invalid evidence fields')
        string(item['label'],'evidence label'); string(item['locator'],'evidence locator')
        require(isinstance(item['sha256'],str) and re.fullmatch('[0-9a-f]{64}',item['sha256']) is not None,'Invalid evidence hash')
    require(isinstance(p['cases'],list) and 1<=len(p['cases'])<=20,'Invalid cases')
    for item in p['cases']:
        require(isinstance(item,dict) and set(item)=={'id','prompt','expected','scoring'},'Invalid case fields')
        for key,value in item.items(): string(value,'case '+key)
    require(len({c['id'] for c in p['cases']})==len(p['cases']),'Duplicate case IDs')
    for key,low,high in [('repetitions',1,20),('memoryTokens',256,65536),('guideCharacters',100,32000),('maxModelCalls',1,10000)]:
        require(type(p[key]) is int and low<=p[key]<=high,'Invalid '+key)
    require(type(p['disabledPercent']) is int and p['disabledPercent'] in [0,25,50,75],'Invalid disabledPercent')
    require(p['maxModelCalls']>=len(p['cases'])*p['repetitions']*2,'Call ceiling is below paired case count')
    require(type(p['maxCostUSD']) in [int,float] and math.isfinite(p['maxCostUSD']) and 0<=p['maxCostUSD']<=1000,'Invalid cost ceiling')
    # A small backstop, not a privacy classifier. The submitting agent must review excerpts.
    text=raw.decode('utf-8')
    require(not re.search(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|\b(?:sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,})\b',text),'Credential-like content rejected')
    return p

def load(path):
    with pathlib.Path(path).open('rb') as f: raw=f.read(131073)
    return raw,validate_bytes(raw)

def write_sync(path, raw):
    with path.open('xb') as f: f.write(raw); f.flush(); os.fsync(f.fileno())

def submit(path, inbox):
    raw,p=load(path); digest=hashlib.sha256(raw).hexdigest(); identity=str(uuid.UUID(p['id']))
    inbox=pathlib.Path(inbox).resolve(); inbox.mkdir(parents=True,exist_ok=True)
    lock=inbox/'.submit.lock'; fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    staging=None
    try:
        os.write(fd,str(os.getpid()).encode()); os.close(fd)
        destination=inbox/'submissions'/identity
        if destination.exists():
            require((destination/'proposal.guthlab.json').read_bytes()==raw,'Proposal ID conflict; preserve prior submission and use a new ID')
            receipt=json.loads((destination/'receipt.json').read_text())
            require(receipt['sha256']==digest,'Stored receipt hash mismatch')
            return {**receipt,'status':'duplicate_local','packet':str(destination/'proposal.guthlab.json')}
        destination.parent.mkdir(exist_ok=True)
        staging=pathlib.Path(tempfile.mkdtemp(prefix='.proposal-',dir=inbox))
        receipt={'schema':'guth.labs.proposal-custody/v1','proposalID':identity,'sha256':digest,'status':'staged_local','agentID':p['agentID'],'recordedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'authority':'proposal_only'}
        write_sync(staging/'proposal.guthlab.json',raw)
        write_sync(staging/'receipt.json',json.dumps(receipt,indent=2).encode())
        os.rename(staging,destination); staging=None
        return {**receipt,'packet':str(destination/'proposal.guthlab.json')}
    finally:
        if staging is not None:
            require(staging.resolve().parent == inbox and staging.name.startswith('.proposal-'),'Unsafe temporary cleanup path')
            shutil.rmtree(staging)
        lock.unlink()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation',choices=['validate','submit']); parser.add_argument('--input',required=True); parser.add_argument('--inbox')
    args=parser.parse_args()
    try:
        if args.operation=='validate':
            raw,p=load(args.input); result={'status':'valid','proposalID':p['id'],'sha256':hashlib.sha256(raw).hexdigest()}
        else:
            require(bool(args.inbox),'An explicit verified inbox is required'); result=submit(args.input,args.inbox)
        print(json.dumps(result)); return 0
    except (OSError,ValueError,KeyError,TypeError) as exc:
        print(json.dumps({'status':'rejected','reason':str(exc)})); return 1

if __name__=='__main__': sys.exit(main())
