from benchmark.quality import classification, quality_summary


def test_confusion_and_undefined():
    r = classification([(True, True), (False, True), (True, False), (False, False)])
    assert (r['tp'], r['fp'], r['fn'], r['tn']) == (1, 1, 1, 1)
    assert r['precision'] == r['recall'] == r['f1'] == .5
    assert classification([])['precision'] is None
    assert classification([(False, False)])['recall'] is None


def test_failure_coverage_and_legacy_labels():
    rows = [{'schema_valid': True, 'predicted_relevant': True,
             'relevance_correct': False, 'latency_seconds': 2},
            {'schema_valid': False, 'latency_seconds': 10}]
    r = quality_summary(rows)
    assert r['relevance_valid_only']['fp'] == 1
    assert r['relevance_evaluated_attempt_fraction'] == .5
    assert r['latency_p95_all_attempts'] == 10
