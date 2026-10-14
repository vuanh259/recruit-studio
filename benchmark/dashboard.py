"""Create a private, offline HTML/JSON quality report from actual saved outputs."""
import argparse
import html
import json
from pathlib import Path

from benchmark.compare import compare_runs
from benchmark.quality import quality_summary


def summarize_run(root):
    records = json.loads((root / 'raw_outputs.json').read_text(encoding='utf-8'))
    dataset = json.loads((root / 'dataset_snapshot.json').read_text(encoding='utf-8'))
    meta = json.loads((root / 'metadata.json').read_text(encoding='utf-8'))
    methods = {}
    for method in sorted({r['method'] for r in records}):
        rows = [r for r in records if r['method'] == method]
        methods[method] = {**quality_summary(rows), 'attempts': len(rows),
                           'success_rate': sum(bool(r.get('schema_valid')) for r in rows) / len(rows)}
        methods[method]['by_jd'] = {jd: quality_summary([r for r in rows if r.get('jd_sha256') == jd])
                                    for jd in sorted({r['jd_sha256'] for r in rows if r.get('jd_sha256')})}
    return {'run': root.name, 'commit': meta.get('commit'), 'model': meta.get('model'),
            'label_status': dataset.get('label_status', 'unknown'), 'methods': methods,
            'scope': 'Saved service pipeline outputs, not a new live or upload/UI benchmark. '
            'Provisional labels are not HR-validated hiring outcomes. Repeated attempts are correlated.'}


def render(report):
    esc = html.escape
    parts = ['<!doctype html><html lang="vi"><meta charset="utf-8"><title>Benchmark Recruit Studio</title>',
             '<style>body{font:17px system-ui;background:#edf3f7;color:#102a43;max-width:1100px;margin:40px auto;padding:20px} '
             'table{border-collapse:collapse;width:100%;background:white}td,th{padding:12px;border:1px solid #ccd9e2;text-align:left} '
             'h2{color:#086d77}.bar{display:block;background:#147f88;height:9px;margin-top:7px}</style>',
             '<h1>Benchmark Recruit Studio</h1><p>Precision/Recall chỉ tính trên output hợp lệ có nhãn. '
             'Luôn đọc cùng tỷ lệ thành công và độ phủ. N/A nghĩa là không đủ mẫu, không phải 0%.</p>']
    for run in report['runs']:
        parts += [f'<h2>{esc(run["run"])}</h2>', f'<p>Commit: {esc(str(run["commit"]))} · Model: '
                  f'{esc(str(run["model"]))} · Nhãn: {esc(run["label_status"])}</p>',
                  '<table><tr><th>Phương pháp</th><th>Thành công</th><th>Precision</th><th>Recall</th><th>F1</th><th>P95 (s)</th><th>TP / FP / TN / FN</th></tr>']
        for method, m in run['methods'].items():
            q = m['relevance_valid_only']
            values = [m['success_rate'], q['precision'], q['recall'], q['f1']]
            cells = ''.join('<td>N/A</td>' if v is None else f'<td>{v:.1%}<span class="bar" style="width:{100*v:.1f}%"></span></td>' for v in values)
            latency = m['latency_p95_all_attempts']
            parts += [f'<tr><td>{esc(method)}</td>{cells}<td>{latency:.2f}</td>'
                      f'<td>{q["tp"]} / {q["fp"]} / {q["tn"]} / {q["fn"]}</td></tr>' if latency is not None else
                      f'<tr><td>{esc(method)}</td>{cells}<td>N/A</td><td>N/A</td></tr>']
        parts += ['</table>', '<p>Chi tiết kỹ năng, độ phủ, thời gian trung vị và từng JD nằm trong JSON đi kèm.</p>',
                  f'<p>{esc(run["scope"])}</p>']
    if report.get('comparison'):
        c = report['comparison']
        parts += [f'<h2>Hồi quy giữa hai bản</h2><p>Lượt lỗi mới: {c["new_failures"]}. '
                  f'Lượt thiếu ở bản sau: {c["missing_after_count"]}. Điểm đổi cần review, không tự chứng minh tốt hơn.</p>']
    return '\n'.join(parts) + '</html>'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--before', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = {'runs': [summarize_run(args.run)]}
    if args.before:
        report['comparison'] = compare_runs(args.before, args.run)
        report['runs'].insert(0, summarize_run(args.before))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render(report), encoding='utf-8')
    args.output.with_suffix('.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(args.output)


if __name__ == '__main__':
    main()
