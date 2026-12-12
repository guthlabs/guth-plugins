"""Bounded development-device packet delivery and native import receipt checking."""
import argparse, hashlib, json, pathlib, re, shlex, subprocess, sys, uuid
from proposals import load, require

def route_at(path):
    r = json.loads(pathlib.Path(path).read_text(encoding='utf-8-sig'))
    require(set(r) == set('transport sshHost sshUser identityFile deviceID bundleID remoteStaging'.split()), 'Invalid route fields')
    require(r['transport'] == 'ssh_devicectl', 'Unsupported transport')
    for key, pattern in [('sshHost', r'[A-Za-z0-9][A-Za-z0-9.-]*'), ('sshUser', r'[a-zA-Z_][a-zA-Z0-9_-]*'), ('deviceID', r'[A-Za-z0-9-]+'), ('bundleID', r'[A-Za-z0-9][A-Za-z0-9.-]+'), ('remoteStaging', r'/[A-Za-z0-9/_-]+')]:
        require(isinstance(r[key], str) and re.fullmatch(pattern, r[key]) is not None, 'Invalid route '+key)
    require(pathlib.Path(r['identityFile']).is_file(), 'Configured identity file unavailable')
    return r

def run(args, out, name):
    result = subprocess.run(args, capture_output=True, timeout=60)
    (out/(name+'.stdout')).write_bytes(result.stdout)
    (out/(name+'.stderr')).write_bytes(result.stderr)
    require(result.returncode == 0, name+' failed; inspect saved transport evidence')
    return result.stdout

def verify_ack(ack, identity, digest):
    require(ack.get('schema') == 'guth.labs.experiment-proposal-receipt/v1', 'Unsupported native receipt')
    require(ack.get('proposalID', '').lower() == identity and ack.get('sha256') == digest, 'Native receipt does not match this packet')
    require(ack.get('status') in ['imported', 'duplicate'] and ack.get('importedPlanID', '').lower() == identity, 'Native receipt does not confirm draft import')
    return {'status': 'imported_as_draft', 'proposalID': identity, 'sha256': digest, 'nativeStatus': ack['status']}

def operate(operation, packet, route, output):
    raw, p = load(packet); r = route_at(route)
    identity = str(uuid.UUID(p['id'])); digest = hashlib.sha256(raw).hexdigest()
    out = pathlib.Path(output).resolve(); out.mkdir(parents=True, exist_ok=False)
    opts = ['-i', r['identityFile'], '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10', '-o', 'StrictHostKeyChecking=yes']
    host = r['sshUser']+'@'+r['sshHost']
    def ssh(args, label): return run(['ssh', *opts, host, shlex.join(args)], out, label)
    remote = r['remoteStaging'].rstrip('/')+'/'+identity+'-'+digest
    domain = ['--device', r['deviceID'], '--domain-type', 'appDataContainer', '--domain-identifier', r['bundleID'], '--timeout', '30']
    try:
        ssh(['mkdir', '-p', remote], 'remote-directory')
        if operation == 'deliver':
            # Use the validated snapshot, not a potentially changed caller file.
            snapshot = out/'proposal.json'; snapshot.write_bytes(raw)
            run(['scp', *opts, str(snapshot), host+':'+remote+'/proposal.json'], out, 'stage-packet')
            observed = ssh(['shasum', '-a', '256', remote+'/proposal.json'], 'remote-hash').decode().split()[0]
            require(observed == digest, 'Mac staging hash mismatch')
            destination = 'Documents/LabsInbox/'+identity+'-'+digest+'.json'
            ssh(['xcrun', 'devicectl', 'device', 'copy', 'to', *domain, '--source', remote+'/proposal.json', '--destination', destination, '--json-output', '-'], 'copy-to-device')
            result = {'status': 'delivered_to_device_inbox', 'proposalID': identity, 'sha256': digest, 'destination': destination}
        else:
            # Unique receive target prevents a failed copy from reusing an old receipt.
            receipt = remote+'/ack-'+str(uuid.uuid4())+'.json'
            ssh(['xcrun', 'devicectl', 'device', 'copy', 'from', *domain, '--source', 'Documents/LabsInbox/receipts/'+identity+'.json', '--destination', receipt, '--json-output', '-'], 'read-native-receipt')
            local = out/'native-receipt.json'
            run(['scp', *opts, host+':'+receipt, str(local)], out, 'receive-native-receipt')
            result = verify_ack(json.loads(local.read_text()), identity, digest)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        result = {'status': 'delivery_unconfirmed' if operation == 'deliver' else 'import_unconfirmed', 'proposalID': identity, 'sha256': digest, 'reason': str(exc)}
    (out/'result.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=['deliver', 'check'])
    for key in ['packet', 'route', 'output']: parser.add_argument('--'+key, required=True)
    a = parser.parse_args()
    try:
        result = operate(a.operation, a.packet, a.route, a.output)
        print(json.dumps(result)); return 0 if result['status'] in ['delivered_to_device_inbox', 'imported_as_draft'] else 1
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(json.dumps({'status': 'rejected', 'reason': str(exc)})); return 1

if __name__ == '__main__': sys.exit(main())
