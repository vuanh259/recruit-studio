from uuid import uuid4


def test_review_validates_criterion_and_preserves_original(api, workflow, pg_db):
    app_id = workflow["upload"]["application_id"]
    url = f"/api/v1/applications/{app_id}"
    detail = api.get(url + "/screening")
    assert detail.status_code == 200, detail.text
    criterion = detail.json()["criteria"][0]
    assert criterion["quote"] and criterion["state"] == "match"
    bad = api.post(url + "/criteria/nonexistent/review", json={"review": "rejected"})
    assert bad.status_code == 404
    response = api.post(
        url + f"/criteria/{criterion['key']}/review", json={"review": "rejected", "note": "Check evidence"}
    )
    assert response.status_code == 200, response.text
    assert response.json()["adjusted_score"] == 94
    assert (
        api.post(url + f"/criteria/{criterion['key']}/review", json={"review": "rejected"}).json()["adjusted_score"]
        == 94
    )
    assert (
        api.post(url + f"/criteria/{criterion['key']}/review", json={"review": "accepted"}).json()["adjusted_score"]
        == 100
    )
    with pg_db.cursor() as cur:
        cur.execute("SELECT fit_score FROM screening_results WHERE application_id=%s", (app_id,))
        assert cur.fetchone()[0] == 100
        cur.execute("SELECT count(*) FROM verification_history")
        assert cur.fetchone()[0] == 3


def test_screening_retry_is_idempotent(api, workflow, pg_db):
    url = f"/api/v1/applications/{workflow['upload']['application_id']}/screening"
    key = str(uuid4())
    first = api.post(url, headers={"Idempotency-Key": key})
    second = api.post(url, headers={"Idempotency-Key": key})
    assert first.status_code == second.status_code == 200
    assert first.json()["screening_result_id"] == second.json()["screening_result_id"]
    with pg_db.cursor() as cur:
        cur.execute("SELECT count(*) FROM screening_results WHERE run_key=%s", (key,))
        assert cur.fetchone()[0] == 1


def test_edited_jd_requires_confirmation_before_new_screening(api, workflow):
    job = workflow["job"]
    response = api.put(
        f"/api/v1/jobs/{job['id']}", json={"title": "Changed role", "body": "New unrelated requirements"}
    )
    assert response.status_code == 200
    response = api.post(f"/api/v1/applications/{workflow['upload']['application_id']}/screening")
    assert response.status_code == 409
    detail = api.get(f"/api/v1/applications/{workflow['upload']['application_id']}/screening").json()
    assert detail["screening_stale"] is True
    assert detail["fit_score"] == 100
