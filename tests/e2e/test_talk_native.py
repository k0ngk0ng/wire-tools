#!/usr/bin/env python3
"""Read-only, opt-in acceptance of running native Talk audio endpoints.

Example: python3 tests/e2e/test_talk_native.py --ssh-host root@HOST \
  --identity ~/.ssh/KEY --seconds 15 --require-active --report native-talk.json
Samples and results are stored inside .cache/evidence; no audio is recorded.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shlex
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ssh-host')
    parser.add_argument('--identity', type=Path)
    parser.add_argument('--ssh-control-path', type=Path)
    parser.add_argument('--seconds', type=float, default=15)
    parser.add_argument('--require-active', action='store_true')
    parser.add_argument('--report', default='native-talk.json')
    args = parser.parse_args()
    if args.seconds < 5:
        parser.error('sample at least 5 seconds to detect stalled callbacks')
    if Path(args.report).name != args.report:
        parser.error('report must be a filename below .cache/evidence')
    ssh = ['ssh', '-o', 'BatchMode=yes', '-o', 'IdentitiesOnly=yes',
           '-o', 'ConnectTimeout=10', '-o', 'StrictHostKeyChecking=yes']
    if args.identity:
        ssh += ['-i', str(args.identity.expanduser())]
    if args.ssh_control_path:
        ssh += ['-S', str(args.ssh_control_path.resolve())]
    hosts = ['local', 'remote'] if args.ssh_host else ['local']
    report = {'test': 'native Talk continuous device health', 'samples': [],
              'audio_recorded': False, 'playback_injected': False}

    def status(host):
        cmd = ['wirectl', 'talk', 'status', '--json']
        if host == 'remote':
            cmd = ssh + [args.ssh_host, shlex.join(cmd)]
        result = subprocess.run(cmd, text=True, capture_output=True, timeout=20)
        if result.returncode:
            raise RuntimeError(host + ': status command failed')
        s = json.loads(result.stdout)
        return {key: s.get(key) for key in ('version', 'call', 'muted', 'output_muted',
                'input_device', 'output_device', 'ring_output_device', 'self_level',
                'peers', 'sent_frames', 'received_frames', 'rejected_packets')}

    start = time.monotonic()
    errors = set()
    try:
        with ThreadPoolExecutor(max_workers=len(hosts)) as pool:
            while time.monotonic() - start < args.seconds:
                rows = dict(zip(hosts, pool.map(status, hosts)))
                report['samples'].append({'elapsed': time.monotonic() - start, 'hosts': rows})
                for host, s in rows.items():
                    for direction in ('input', 'output'):
                        if not (s.get(direction + '_device') or {}).get('online'):
                            errors.add(host + ': ' + direction + ' offline')
                    if s['muted'] or s['output_muted']:
                        errors.add(host + ': audio muted')
                    if args.require_active and (s['call'] or {}).get('state') != 'active':
                        errors.add(host + ': call is not active')
                time.sleep(.25)
    except Exception as error:
        errors.add(str(error))
    report.update(successful=not errors, errors=sorted(errors), seconds=time.monotonic() - start)
    target = ROOT / '.cache/evidence' / args.report
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'successful': report['successful'], 'errors': report['errors'],
                      'samples': len(report['samples']), 'report': str(target.relative_to(ROOT))}))
    return 0 if report['successful'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
