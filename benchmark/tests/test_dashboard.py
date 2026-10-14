import json

from benchmark.dashboard import render, summarize_run


def test_report_is_content_free_and_html_escaped(tmp_path):
    (tmp_path / 'raw_outputs.json').write_text(json.dumps([
        {'method': 'product', 'schema_valid': True, 'latency_seconds': 2,
         'predicted_relevant': True, 'expected_relevant': True,
         'raw': {'private_cv': 'SECRET TEXT'}}]), encoding='utf-8')
    (tmp_path / 'dataset_snapshot.json').write_text('{"label_status":"provisional"}', encoding='utf-8')
    (tmp_path / 'metadata.json').write_text('{"model":"<script>bad</script>"}', encoding='utf-8')
    run = summarize_run(tmp_path)
    output = render({'runs': [run]})
    assert 'SECRET TEXT' not in output
    assert '<script>' not in output
    assert 'provisional' in output
    assert run['methods']['product']['relevance_valid_only']['tp'] == 1
