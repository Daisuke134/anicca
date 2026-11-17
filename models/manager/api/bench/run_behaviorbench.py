"""Official BehaviorBench task adapter. Only loopback Manager routes; no downloads.

Raw predictions/dataset rows are never exported. prior is explicitly unsupported:
Hillstrom visit probabilities are not personality scores or survey responses.
"""
import argparse
import ast
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import urllib.request
from urllib.parse import urlsplit


def local_request(base, path, payload=None):
    url = urlsplit(base)
    if url.scheme != 'http' or url.hostname not in ('127.0.0.1', 'localhost', '::1') or url.username or url.password:
        raise ValueError('Only unauthenticated loopback HTTP is allowed')
    request = urllib.request.Request(base + path, data=None if payload is None else json.dumps(payload).encode(),
                                     headers={'Content-Type': 'application/json'})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(request, timeout=120) as response:
        return json.load(response)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError('Redirects are disabled')


class ManagerModel:
    def __init__(self, base):
        self.base = base

    def __call__(self, prompt, **kwargs):
        if not isinstance(prompt, str):
            raise TypeError('Structured prompts require an explicit adapter; not flattened silently')
        return local_request(self.base, '/v1/generate',
                             {'prompt': prompt, 'backend': 'manager-v1', 'max_tokens': 512})['text']


def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--harness', type=Path, default=Path.home() / 'workspace/.scratch/bb-eval')
    p.add_argument('--data', type=Path, default=Path.home() / 'workspace/.scratch/bb-data')
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--manager-url', default='http://127.0.0.1:8791')
    p.add_argument('--samples', type=int, default=10)
    p.add_argument('--seed', type=int, default=42)
    args = p.parse_args()
    source = args.harness / 'src/behaviorbench/eval/main.py'
    paths = {}
    if source.exists():
        for node in ast.parse(source.read_text()).body:
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'DEFAULT_DATA_PATHS' for t in node.targets):
                paths = ast.literal_eval(node.value)
    if not paths:
        paths = {'pers_score_pred': 'data/big_five/pers_score_pred/test.jsonl'}
    revision = subprocess.check_output(['git', '-C', str(args.harness), 'rev-parse', 'HEAD'], text=True).strip() if source.exists() else None
    try:
        health = local_request(args.manager_url, '/health')
        ready = health.get('weights_present') is True
        api_reason = None if ready else 'Manager weights unavailable'
    except Exception as exc:
        ready = False
        api_reason = 'Manager health unavailable: ' + type(exc).__name__
    args.output.mkdir(parents=True, exist_ok=True)
    for arm in ('prior', 'manager-v1'):
        result = {'arm': arm, 'harness_revision': revision, 'samples_requested': args.samples,
                  'seed': args.seed, 'generation': {'max_tokens': 512, 'temperature': 0.8, 'top_p': 0.95,
                  'seed_supported_by_manager': False}, 'tasks': {}}
        for task, relative in paths.items():
            data = args.data / Path(relative).relative_to('data')
            reasons = []
            if not source.exists(): reasons.append('Official harness unavailable')
            if not data.is_file(): reasons.append('Dataset unavailable')
            if arm == 'prior': reasons.append('Hillstrom prior has no BehaviorBench generation interface')
            elif not ready: reasons.append(api_reason)
            if task.startswith('workflow_'): reasons.append('Workflow group/BLEURT adapter not implemented')
            cell = {'status': 'NOT_MEASURED', 'metrics': None, 'reasons': reasons}
            if not reasons:
                sys.path.insert(0, str(args.harness / 'src'))
                try:
                    from behaviorbench.eval.main import EvaluationRunner
                    # Upstream logs may contain data: retain neither logs nor full results.
                    with contextlib.redirect_stdout(io.StringIO()):
                        evaluation = EvaluationRunner(args.output).run_task(task, ManagerModel(args.manager_url), data,
                                                                          num_samples=args.samples, seed=args.seed)
                    cell = {'status': 'MEASURED', 'metrics': evaluation.metrics, 'reasons': []}
                except Exception as exc:
                    cell['reasons'] = ['Evaluation failed: ' + type(exc).__name__]
            result['tasks'][task] = cell
            print(arm, task, cell['status'], '; '.join(cell['reasons']))
        (args.output / (arm + '.json')).write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    return 2 if not any(c['status'] == 'MEASURED' for c in result['tasks'].values()) else 0


if __name__ == '__main__':
    sys.exit(main())
