"""Run the upstream multiround historical-mean prior twice, without API calls.

Requires an installed pinned behaviorbench checkout and original HF data bundle.
Raw upstream outputs (including dataset text) stay in the private output folder.
Only summary receipts may be committed. Other task families require separately
registered priors: do not use a multiround baseline for unrelated tasks.
"""
import argparse
import hashlib
import importlib.metadata
import os
import json
import math
import subprocess
import sys
from pathlib import Path

HARNESS_COMMIT = 'ddd646ed2bbecdb79094eb56763ee7664d2f8e1a'
DATASET_VERSION = 'ec382c701589da2f24bf697dd1b3bb9f7bd62a35'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def finite_metrics(metrics):
    undefined = [k for k, v in metrics.items() if isinstance(v, float) and not math.isfinite(v)]
    return {k: None if k in undefined else v for k, v in metrics.items()}, undefined


def denominator(metadata):
    # ConfigurableTask's num_samples includes failed parses already.
    return metadata['num_samples']


def validate_data(files, root, manifest):
    if {str(p.relative_to(root)) for p in files} != set(manifest['files']):
        raise ValueError('Missing or unexpected data files; require the entire pinned multiround bundle')
    for path in files:
        if digest(path) != manifest['files'].get(str(path.relative_to(root))):
            raise ValueError('Dataset bytes do not match pinned manifest')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--upstream', type=Path, required=True)
    p.add_argument('--data', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--receipts', type=Path, required=True)
    a = p.parse_args()
    a.upstream, a.data, a.output = [x.resolve() for x in (a.upstream, a.data, a.output)]
    commit = subprocess.check_output(['git', '-C', str(a.upstream), 'rev-parse', 'HEAD'], text=True).strip()
    if commit != HARNESS_COMMIT:
        raise ValueError('Unexpected upstream commit')
    if subprocess.check_output(['git', '-C', str(a.upstream), 'status', '--porcelain'], text=True).strip():
        raise ValueError('Upstream checkout must be clean')
    files = sorted((a.data / 'moblab/multiround_behavior').glob('*_multiround_test.jsonl'))
    if not files:
        raise ValueError('No original multiround data files')
    manifest = json.loads((Path(__file__).resolve().parents[3] / 'docs/managerbench/receipts/behaviorbench-data.json').read_text())
    if manifest['revision'] != DATASET_VERSION:
        raise ValueError('Unexpected data revision')
    validate_data(files, a.data, manifest)
    receipts = []
    for path in files:
        task = 'multiround_behavior_' + path.name.removesuffix('_multiround_test.jsonl')
        for repeat in (1, 2):
            out = a.output / task / str(repeat)
            out.mkdir(parents=True, exist_ok=False)
            worker = Path(__file__).with_name('behaviorbench_prior_worker.py').resolve()
            command = [sys.executable, str(worker), str(a.upstream), task, str(path), str(out / 'result.json')]
            with (out / 'run.log').open('w') as log:
                run = subprocess.run(command, cwd=a.upstream, stdout=log, stderr=subprocess.STDOUT, timeout=180)
            artifacts = list(out.rglob('*.json'))
            receipt = dict(task=task, model='prior (upstream multiround_avg)', repeat=repeat,
                           command=command, exit_code=run.returncode, dataset='befm/BehaviorBench',
                           dataset_version=DATASET_VERSION, dataset_file=path.name, dataset_sha256=digest(path),
                           seed=42, sampling='all rows; no subsampling', prompt_version=digest(path),
                           model_sha=digest(a.upstream/'src/behaviorbench/models/heuristic_model.py'),
                           adapter_sha=digest(worker),
                           harness_commit=commit, status='NOT_MEASURED', metrics=None,
                           log_path=str(out / 'run.log'), log_sha256=digest(out / 'run.log'),
                           runner_source_sha256=digest(Path(__file__)),
                           runner_commit=subprocess.check_output(['git', '-C', str(Path(__file__).resolve().parents[3]), 'rev-parse', 'HEAD'], text=True).strip(),
                           environment={'python': sys.version.split()[0], 'PYTHONPATH': os.environ.get('PYTHONPATH'),
                                        **{name: importlib.metadata.version(name) for name in ('numpy', 'scipy', 'pandas', 'PyYAML', 'scikit-learn', 'joblib', 'threadpoolctl')}})
            if run.returncode == 0 and len(artifacts) == 1:
                artifact = artifacts[0]; data = json.loads(artifact.read_text()); record = data['tasks'][0]
                receipt.update(artifact_path=str(artifact), artifact_sha256=digest(artifact),
                               denominator=denominator(record['metadata']),
                               invalid_count=record['metadata']['num_failed_parses'])
                # Upstream drops invalid predictions from metrics. Never admit such
                # a score as an all-row result; keep its failure receipt instead.
                if task == 'multiround_behavior_push_pull':
                    # Upstream ConfigurableTask counts invalid classification responses as wrong.
                    receipt.update(status='MEASURED', metrics={k: data['metrics'][task][k] for k in ('Accuracy', 'f1_macro')},
                                   undefined_metrics=[], invalid_policy='upstream classification: invalid equals wrong')
                elif receipt['invalid_count'] == 0:
                    metrics, undefined = finite_metrics(data['metrics'][task])
                    receipt.update(status='MEASURED', metrics=metrics, undefined_metrics=undefined)
                else:
                    receipt.update(status='INVALID_RESPONSES_NOT_ADMITTED')
            receipts.append(receipt)
            a.receipts.parent.mkdir(parents=True, exist_ok=True)
            a.receipts.write_text(json.dumps(receipts, indent=2, allow_nan=False)+'\n')
            print(task, repeat, receipt['status'], flush=True)


if __name__ == '__main__':
    main()
