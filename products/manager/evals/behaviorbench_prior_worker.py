"""Invoke unchanged upstream task factory/scorer and heuristic without API extras.

The upstream models package eagerly imports paid API clients, even for priors.
Loading the exact heuristic source file avoids that optional dependency, without
copying or changing its model, prompt, parser, or metric implementation.
"""
import importlib.util
import json
import sys
from pathlib import Path


def main():
    upstream, task, data, output = sys.argv[1:]
    sys.path.insert(0, str(Path(upstream) / 'src'))
    from behaviorbench.eval.tasks import create_configured_task_class
    spec = importlib.util.spec_from_file_location('upstream_heuristic', Path(upstream) / 'src/behaviorbench/models/heuristic_model.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    model = module.HeuristicModel(strategy='multiround_avg')
    result = create_configured_task_class(task)(data_path=data, seed=42).run_evaluation(model)
    Path(output).write_text(json.dumps(dict(metrics={task: result.metrics}, tasks=[result.to_dict(include_full_results=True)]), indent=2))
    print(result.summary())


if __name__ == '__main__':
    main()
