import json

import pytest

from benchmark.compare import CONFIG_KEYS, compare_runs


def saved(tmp_path, name, rows):
    directory = tmp_path / name
    directory.mkdir()
    metadata = {key: "same" for key in CONFIG_KEYS}
    metadata.update(embeddings=False, commit=name)
    for filename, data in (("metadata.json", metadata), ("dataset_snapshot.json", {"cases": ["a"]}),
                           ("raw_outputs.json", rows)):
        (directory / filename).write_text(json.dumps(data), encoding="utf-8")
    return directory


def test_failed_and_missing_results_not_zero_scores(tmp_path):
    row = dict(method="recruit_studio", case_id="a", repetition=1, schema_valid=True,
               fit_score=80, recommendation="shortlist")
    before = saved(tmp_path, "before", [row, {**row, "repetition": 2}])
    after = saved(tmp_path, "after", [{**row, "schema_valid": False}])
    report = compare_runs(before, after)
    assert report["new_failures"] == 1
    assert report["missing_after_count"] == 1
    assert all(r["score_delta"] is None for r in report["changes"])


def test_incompatible_settings_rejected(tmp_path):
    before, after = saved(tmp_path, "before", []), saved(tmp_path, "after", [])
    metadata = json.loads((after / "metadata.json").read_text())
    metadata["model"] = "different"
    (after / "metadata.json").write_text(json.dumps(metadata))
    with pytest.raises(ValueError, match="model"):
        compare_runs(before, after)


def test_score_changes_are_paired_by_repetition(tmp_path):
    row = dict(method="recruit_studio", case_id="a", repetition=1, schema_valid=True,
               fit_score=80, recommendation="shortlist", latency_seconds=5)
    report = compare_runs(saved(tmp_path, "before", [row]),
                          saved(tmp_path, "after", [{**row, "fit_score": 70, "recommendation": "review", "latency_seconds": 7}]))
    assert report["changes"][0]["score_delta"] == -10
    assert report["changes"][0]["recommendation_changed"] is True
    assert report["changes"][0]["latency_seconds_delta"] == 2


@pytest.mark.parametrize("key,value", [("openai_base_url", "https://gateway.example/v1"),
                                       ("direct_output_mode", "json_schema")])
def test_gateway_settings_must_agree(tmp_path, key: str, value: str) -> None:
    """Refuse comparisons across provider endpoints or constrained/free JSON output modes."""
    before, after = saved(tmp_path, "before", []), saved(tmp_path, "after", [])
    metadata = json.loads((after / "metadata.json").read_text())
    metadata[key] = value
    (after / "metadata.json").write_text(json.dumps(metadata))
    with pytest.raises(ValueError, match=key):
        compare_runs(before, after)
