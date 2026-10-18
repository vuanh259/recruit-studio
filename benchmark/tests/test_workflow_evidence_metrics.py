from benchmark.workflow_evidence_metrics import evidence_report_lines, evidence_warning_metrics


def test_reviewed_interview_evidence_is_not_generated_from_score():
    from benchmark.workflow_adapters import interview_payload
    question = {'score_evidence': {'4': {'answer_excerpt': 'Recorded answer', 'score_reason': 'Recorded reason'}}}
    assert interview_payload(question, 4, 'Answer').evaluation_evidence.answer_excerpt == 'Recorded answer'
    assert interview_payload({}, 5, 'Strong sounding answer').evaluation_evidence is None


def test_reference_level_is_bound_to_own_runtime_question_without_mutating_reference(monkeypatch):
    from benchmark import workflow_adapters
    profile = {'interview_level': 2, 'rationale': {'evidence_source': 'INTERVIEW', 'evidence': 'Existing quote'}}
    def source(_conn, query, params, _message):
        assert params == ('own-application', 2) and 'application_id=%s' in query
        return {'id': 'runtime-question'}
    monkeypatch.setattr(workflow_adapters, 'one', source)
    resolved = workflow_adapters.linked_manager_profile(None, 'own-application', profile)
    assert resolved['rationale']['interview_id'] == 'runtime-question'
    assert 'interview_id' not in profile['rationale']


def row(expected=None, warnings=None, *, status=200):
    profile = {} if expected is None else {'expected_evidence_warning': expected}
    return {'result': {'actual_status': status, 'profile': profile, 'evidence_warnings': warnings}}


def test_legacy_results_cannot_be_counted_as_warning_successes():
    metric = evidence_warning_metrics([row(), row(warnings=['missing']), row(status=403)])
    assert metric['eligible'] == 2 and metric['measured'] == 0
    assert metric['classification']['precision'] is None
    assert metric['classification']['recall'] is None
    assert 'N/A' in '\n'.join(evidence_report_lines({'evidence_warning_detection': metric}))


def test_warning_detection_uses_independent_labels_and_actual_outputs():
    rows = [row(True, ['missing']), row(False, []), row(True, []), row(False, ['missing'])]
    metric = evidence_warning_metrics(rows)
    assert metric['measured'] == 4
    assert {k: metric['classification'][k] for k in ('tp', 'fp', 'tn', 'fn')} == dict(tp=1, fp=1, tn=1, fn=1)
    assert metric['classification']['precision'] == metric['classification']['recall'] == .5


def test_expected_warning_does_not_count_without_observed_result():
    metric = evidence_warning_metrics([row(True), row('true', []), row(True, [], status=422)])
    assert metric['independently_labeled'] == 1
    assert metric['measured'] == 0
