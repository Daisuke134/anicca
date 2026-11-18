"""Render the public static leaderboard from receipt summaries, never raw data."""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3] / 'docs/managerbench'


def table(headers, rows):
    escape = lambda value: html.escape(str(value))
    return '<table><thead><tr>' + ''.join('<th>'+escape(h)+'</th>' for h in headers) + '</tr></thead><tbody>' + ''.join('<tr>'+''.join('<td>'+escape(v)+'</td>' for v in row)+'</tr>' for row in rows) + '</tbody></table>'


def main():
    historical = json.loads((ROOT/'receipts/historical.json').read_text())
    runs_path = ROOT/'receipts/behaviorbench-runs.json'
    runs = json.loads(runs_path.read_text()) if runs_path.exists() else []
    body = '''<h1>ManagerBench</h1><p>Behavior simulation · Behavior intervention · Comedy</p>
<p>No overall score. Different datasets and scales are never averaged.</p>
<p><strong>Partial launch:</strong> model comparisons and real intervention outcomes remain unmeasured.
Historical reports are not verified rankings. Be.FM is research only.</p>
<p><a href="README.md">Protocol and limitations</a> · <a href="receipts/coverage.json">All 12 task families / model availability</a> · <a href="choice-logging.md">Choice logging</a></p>'''
    for arm in ['Behavior simulation','Behavior intervention','Comedy']:
        body += '<section><h2>'+arm+'</h2>'
        if arm == 'Behavior simulation':
            body += '<h3>UMich BehaviorBench: full multiround splits</h3><p>Prior = unchanged upstream multiround_avg heuristic. Two deterministic repeats, seed 42, all rows. Each subtask is a separate condition; no cross-task ranking.</p>'
            groups = {}
            for r in runs:
                groups.setdefault(r['task'], []).append(r)
            rows = []
            for task, rr in groups.items():
                if len(rr) != 2 or any(r['status'] != 'MEASURED' for r in rr):
                    rows.append([task,'NOT_MEASURED','','','','','']);continue
                metric = 'Accuracy' if task.endswith('push_pull') else 'MAE_with_normalization_mae'
                values = [r['metrics'][metric] for r in rr]
                score = f'{min(values):.4f}' if min(values) == max(values) else f'{min(values):.4f}–{max(values):.4f}'
                rows.append([task,score,('Accuracy ↑' if metric == 'Accuracy' else 'Normalized MAE ↓'),rr[0]['denominator'],len(rr),sum(r['invalid_count'] for r in rr),', '.join(rr[0].get('undefined_metrics',[])) or 'none'])
            body += table(['Task (prior)','Score','Metric','N per run','Runs','Invalid total','Undefined metrics'], rows)
            body += '<p><a href="receipts/behaviorbench-runs.json">Run receipts: commands, artifact paths and hashes, dataset/version, denominator, prompt and model/adapter SHA, harness commit</a></p>'
        body += '<h3>Historical reports — REPORTED_UNVERIFIED</h3>'
        body += table(['Model','Reported result','Metric','Receipt status'], [[r['model'],f"{r['reported_score']:.4f}",r['metric'],r['status']] for r in historical if r['arm']==arm])
        body += '<p><a href="receipts/historical.json">Historical source receipts and missing fields</a></p>'
        if arm == 'Behavior intervention':
            body += '<p>Real intervention cases: zero. Brier is outcome prediction, not causal intervention benefit.</p>'
        if arm == 'Comedy':
            body += table(['Control','Score','Status'], [['prior','—','NOT_MEASURED: no historical generation receipt']])
            body += '<p>Chumor understanding and HumorDB image classification/regression/pair comparison: NOT_MEASURED. These are separate from generation. <a href="receipts/comedy-availability.json">Availability receipts</a></p>'
        body += '</section>'
    body += '<footer>Existing methods: eval-coach and Anthropic Demystifying evals. No dataset text or private device records are published.</footer>'
    (ROOT/'index.html').write_text('''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ManagerBench — independent evaluation surfaces</title><style>body{font:16px/1.6 system-ui;max-width:1120px;margin:auto;padding:24px;color:#18252c;background:#fafaf7}h1{font-size:3rem;margin-bottom:0}h2{margin-top:2.5rem;border-top:2px solid #31685b;padding-top:1rem}table{border-collapse:collapse;width:100%;font-size:.9rem;display:block;overflow:auto}th,td{text-align:left;padding:10px;border-bottom:1px solid #ccd6d0}th{background:#e5eee8}a{color:#235c4b}footer{margin-top:3rem;color:#53615c}</style><main>'''+body+'</main></html>\n')


if __name__ == '__main__':
    main()
