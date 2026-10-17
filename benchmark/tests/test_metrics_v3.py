import hashlib
import json

import pytest

from benchmark.metrics import evidence_items, quote_metrics, skill_metrics
from benchmark.rescore import rescore
from benchmark.run_benchmark import Case, Dataset, measurements, write_reports
from src.models.matching import MatchAnalysisResponse, SkillAssessment


def skills(*items):
    return [SkillAssessment(requirement=name, matched=value) for name, value in items]


def test_reviewed_skill_identity_aliases_do_not_infer_missing_or_versioned_judgments() -> None:
    """Align actual whole-skill judgments only, not Vue Router, CSS versions or missing outputs."""
    from benchmark.metrics import assessment_key

    result = skill_metrics(skills(("Vue", True), ("Unit test", False)), {"VueJS": True, "Unit Testing": False})
    assert result["skill_correct_count"] == 2 and result["skill_missing_count"] == 0
    assert skill_metrics(skills(("Vue Router", True)), {"VueJS": True})["skill_missing_count"] == 1
    assert skill_metrics(skills(("CSS", True)), {"CSS3": True})["skill_missing_count"] == 1
    assert assessment_key("Vue.js or React") == assessment_key("React / VueJS")


def test_aliases_and_distinct_frameworks():
    m = skill_metrics(skills(('Spring Framework', True), ('Hibernate ORM', True), ('Spring Boot', False)),
                      {'Spring': True, 'Hibernate': True, 'Spring Boot': False})
    assert m['skill_accuracy'] == 1
    assert skill_metrics(skills(('Spring Boot', True)), {'Spring': True})['skill_missing_count'] == 1


def test_grouped_missing_and_conflicting_judgments_are_not_guessed():
    m = skill_metrics(skills(('Java, Spring', False), ('Postgres', True), ('PostgreSQL', False)),
                      {'Java': False, 'Spring': False, 'PostgreSQL': True})
    assert m['skill_missing_count'] == 2
    assert m['skill_conflict_count'] == 1
    assert m['skill_accuracy'] == 0
    assert m['skill_accuracy_assessed_only'] is None
    with pytest.raises(ValueError, match='Conflicting reference'):
        skill_metrics([], {'Postgres': True, 'PostgreSQL': False})


def test_source_contract_does_not_accept_wrong_document():
    case = Case(id='a', cv_text='Python developer experience. ' * 10,
                jd_text='Required Java and Spring. ' * 10)
    result = MatchAnalysisResponse(fit_score=0, match_tier='low', recommendation='review',
        required_skills_coverage=0, explanation='Review', skill_assessments=[
            {'requirement': 'Java', 'matched': False, 'evidence': [{'text': 'Required Java and Spring.'}]},
            {'requirement': 'Python', 'matched': True, 'evidence': [{'text': 'Required Java and Spring.'}]}])
    items = list(evidence_items(result, case, 'recruit_studio'))
    assert [q['source_document'] for q in items] == ['jd', 'cv']
    assert [q['source_present'] for q in items] == [True, False]
    m = quote_metrics(items)
    assert m['quote_presence_rate'] == 0
    assert m['jd_quote_presence_rate'] == 1
    assert quote_metrics(evidence_items(result, case, 'llm_only'))['quote_presence_rate'] == 0


def test_reviewed_requires_provenance():
    case = Case(id='a', cv_text='Python developer. ' * 10, jd_text='Required Python. ' * 10)
    with pytest.raises(ValueError, match='label_reviewers'):
        Dataset(name='test', cases=[case], label_status='reviewed')
    assert Dataset(name='test', cases=[case], label_status='reviewed',
                   label_reviewers=['Reviewer'], label_review_notes='Checked against CV and JD').label_status == 'reviewed'


def test_rescore_preserves_original_files_and_failure(tmp_path):
    case = Case(id='a', cv_text='Java developer experience. ' * 10,
                jd_text='Required Java and Spring. ' * 10, expected_skill_matches={'Java': True})
    response = MatchAnalysisResponse(fit_score=80, match_tier='high', recommendation='review',
        required_skills_coverage=100, explanation='Review',
        skill_assessments=[{'requirement': 'Java', 'matched': True}])
    valid = {'case_id': 'a', 'method': 'llm_only', 'repetition': 1, 'schema_valid': True,
             'error_type': None, 'latency_seconds': 1.2, 'raw': {'response': response.model_dump()},
             **measurements(response, case, 70)}
    failed = {'case_id': 'a', 'method': 'recruit_studio', 'repetition': 1, 'schema_valid': False,
              'error_type': 'TimeoutError', 'latency_seconds': 240, 'raw': None}
    source = tmp_path / 'original'
    write_reports(source, Dataset(name='legacy', cases=[case]), [valid, failed], {'prompt_version': 'v2'})
    snapshot = json.loads((source/'dataset_snapshot.json').read_text(encoding='utf-8'))
    snapshot['label_status'] = 'reviewed'
    (source/'dataset_snapshot.json').write_text(json.dumps(snapshot), encoding='utf-8')
    before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in source.iterdir() if p.is_file()}
    dataset, _ = rescore(source, tmp_path / 'new')
    assert dataset.label_status == 'provisional'
    assert before == {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in source.iterdir() if p.is_file()}
    original = json.loads((source/'raw_outputs.json').read_text(encoding='utf-8'))
    revised = json.loads((tmp_path/'new/raw_outputs.json').read_text(encoding='utf-8'))
    for a, b in zip(original, revised):
        for key in ('raw', 'latency_seconds', 'error_type', 'fit_score', 'relevance_correct'):
            assert a.get(key) == b.get(key)


def test_rescore_cli_accepts_legacy_two_method_summary(tmp_path, monkeypatch):
    import sys

    from benchmark.rescore import main
    from benchmark.tests.test_runner import case, output

    item = case()
    row = {"case_id": item.id, "method": "llm_only", "repetition": 1,
           "schema_valid": True, "latency_seconds": 1,
           "raw": {"response": output().model_dump()}, **measurements(output(), item, 70)}
    source = tmp_path / "legacy"
    write_reports(source, Dataset(name="legacy", cases=[item]), [row], {})
    summary_path = source / "summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    del summary["rule_based"]
    summary_path.write_text(json.dumps(summary), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["rescore", str(source), "--output-root", str(tmp_path / "rescored")])
    main()
    assert list((tmp_path / "rescored").glob("*/legacy/readiness.json"))
