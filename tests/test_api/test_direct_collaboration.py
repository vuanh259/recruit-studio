import secrets
from unittest.mock import MagicMock
from uuid import uuid4

from src.api.routes.accounts import search_users
from src.core.auth import get_hr
from src.main import app
from src.services.account_security import token_hash


def create_session(conn, user_id):
    token = "rs_" + secrets.token_urlsafe(32)
    with conn, conn.cursor() as cur:
        cur.execute("INSERT INTO auth_sessions(token_hash,user_id,expires_at) VALUES (%s,%s,now()+interval '1 hour')",
                    (token_hash(token), user_id))
    return token


def test_recipient_search_requires_exact_identity_and_collaborator_role():
    conn = MagicMock()
    cur = conn.cursor.return_value.__enter__.return_value
    cur.fetchall.return_value = []
    search_users("first.last@example.com", current_user={"id": str(uuid4())}, conn=conn)
    statement, params = cur.execute.call_args.args
    assert "lower(email)=lower(%s)" in statement
    assert "role IN ('RECRUITER','HIRING_MANAGER')" in statement
    assert "ILIKE" not in statement
    assert params == ("first.last@example.com",)

    manager_id = str(uuid4())
    search_users(manager_id, current_user={"id": str(uuid4())}, conn=conn)
    statement, params = cur.execute.call_args.args
    assert "WHERE id=%s" in statement
    assert "role IN ('RECRUITER','HIRING_MANAGER')" in statement
    assert params == (manager_id,)


def test_direct_delivery_and_fixed_roles_between_independent_accounts(api, pg_db):
    # Use real session authentication, not the legacy ADMIN test override.
    original = app.dependency_overrides.pop(get_hr)
    try:
        users = {}
        for name, role in [
            ("HR A", "RECRUITER"),
            ("HR B", "RECRUITER"),
            ("Manager M", "HIRING_MANAGER"),
            ("Manager N", "HIRING_MANAGER"),
        ]:
            uid, org = str(uuid4()), str(uuid4())
            with pg_db, pg_db.cursor() as cur:
                cur.execute("INSERT INTO organizations(id,name,slug) VALUES (%s,%s,%s)", (org, name, org))
                cur.execute(
                    "INSERT INTO users(id,auth_subject,email,full_name,role,org_id) VALUES (%s,%s,%s,%s,%s,%s)",
                    (uid, uid, uid + "@test.invalid", name, role, org),
                )
            users[name] = (uid, {"Authorization": "Bearer " + create_session(pg_db, uid)})
        m, mh = users["Manager M"]
        n, nh = users["Manager N"]
        jobs = []
        apps = []
        for hr in ["HR A", "HR B"]:
            uid, headers = users[hr]
            payload = {"title": hr + " position", "body": "Python backend experience", "hiring_manager_id": m}
            created = api.post("/api/v1/jobs", headers=headers, json=payload)
            assert created.status_code == 201, created.text
            job = created.json()["id"]
            jobs.append(job)
            candidate, resume, application = str(uuid4()), str(uuid4()), str(uuid4())
            with pg_db, pg_db.cursor() as cur:
                cur.execute(
                    "INSERT INTO candidates(id,full_name,email) VALUES (%s,'Candidate',%s)",
                    (candidate, candidate + "@test.invalid"),
                )
                cur.execute(
                    "INSERT INTO candidate_resumes(id,candidate_id,drive_file_id,file_name,mime_type,size_bytes,content_sha256,cv_version) "
                    "VALUES (%s,%s,%s,'cv.pdf','application/pdf',100,%s,1)",
                    (resume, candidate, str(uuid4()), "a" * 64),
                )
                cur.execute(
                    "INSERT INTO job_applications(id,candidate_id,resume_id,job_id) VALUES (%s,%s,%s,%s)",
                    (application, candidate, resume, job),
                )
            apps.append(application)
            assert api.get(f"/api/v1/jobs/{job}/candidates", headers=mh).status_code == 404
            sent = api.post(f"/api/v1/applications/{application}/forward", headers=headers, json={"notes": hr})
            assert sent.status_code == 200, sent.text
            received = api.get(f"/api/v1/jobs/{job}/candidates", headers=mh)
            assert received.status_code == 200, received.text
            assert received.json()[0]["sender_name"] == hr
            assert received.json()[0]["forwarded_to_user_id"] == m
            # An unforwarded application must not leak into the manager's counters.
            with pg_db, pg_db.cursor() as cur:
                extra_resume = str(uuid4())
                extra_candidate = str(uuid4())
                cur.execute("INSERT INTO candidates(id,full_name,email) VALUES (%s,'Unforwarded',%s)",
                            (extra_candidate, extra_candidate + "@test.invalid"))
                cur.execute(
                    "INSERT INTO candidate_resumes(id,candidate_id,drive_file_id,file_name,mime_type,size_bytes,content_sha256,cv_version) "
                    "VALUES (%s,%s,%s,'cv2.pdf','application/pdf',100,%s,2)",
                    (extra_resume, extra_candidate, str(uuid4()), "b" * 64),
                )
                cur.execute(
                    "INSERT INTO job_applications(id,candidate_id,resume_id,job_id) VALUES (%s,%s,%s,%s)",
                    (str(uuid4()), extra_candidate, extra_resume, job),
                )
            assert api.get(f"/api/v1/jobs/{job}", headers=mh).json()["total_applications"] == 1
            assert api.get(f"/api/v1/jobs/{job}", headers=headers).json()["total_applications"] == 2
        assert len(api.get("/api/v1/jobs", headers=mh).json()) == 2
        assert all(job["total_applications"] == 1 for job in api.get("/api/v1/jobs", headers=mh).json())
        assert api.get("/api/v1/jobs", headers=nh).json() == []
        collaborators = api.get("/api/v1/auth/members", headers=mh).json()
        assert {row["id"] for row in collaborators} == {m, users["HR A"][0], users["HR B"][0]}
        assert {row["id"] for row in api.get("/api/v1/auth/members", headers=nh).json()} == {n}
        assert (
            api.post(
                f"/api/v1/applications/{apps[0]}/manager-decision", headers=nh, json={"decision": "ACCEPTED"}
            ).status_code
            == 404
        )
        decision = api.post(
            f"/api/v1/applications/{apps[0]}/manager-decision",
            headers=mh,
            json={"decision": "ACCEPTED", "notes": "Good profile"},
        )
        assert decision.status_code == 200, decision.text
        # Roles are administered centrally; a member cannot self-escalate.
        assert api.patch("/api/v1/auth/role", headers=mh, json={"role": "RECRUITER"}).status_code == 404
        ah = users["HR A"][1]
        assert len(api.get("/api/v1/jobs", headers=ah).json()) == 1
        assert api.delete(f"/api/v1/jobs/{jobs[0]}", headers=users["HR B"][1]).status_code == 404
        assert api.patch("/api/v1/auth/role", headers=ah, json={"role": "ADMIN"}).status_code == 404
        updated = api.put(
            f"/api/v1/jobs/{jobs[0]}",
            headers=ah,
            json={"title": "Updated position", "body": "Python backend experience", "hiring_manager_id": n},
        )
        assert updated.status_code == 200, updated.text
        assert len(api.get("/api/v1/jobs", headers=mh).json()) == 2
        assert api.get("/api/v1/jobs", headers=nh).json() == []
        assert api.post(f"/api/v1/applications/{apps[0]}/forward", headers=ah, json={}).status_code == 200
        assert len(api.get("/api/v1/jobs", headers=mh).json()) == 1
        assert len(api.get("/api/v1/jobs", headers=nh).json()) == 1
        with pg_db.cursor() as cur:
            cur.execute("SELECT count(*) FROM application_deliveries")
            assert cur.fetchone()[0] == 3
        assert (
            api.post("/api/v1/auth/google", json={"is_dev_mode": True, "email": "other@test.invalid"}).status_code
            == 404
        )
    finally:
        app.dependency_overrides[get_hr] = original


def test_search_users_and_assign_by_email(api, pg_db):
    original = app.dependency_overrides.pop(get_hr)
    try:
        recruiter_id, manager_id = str(uuid4()), str(uuid4())
        recruiter_email = f"recruiter_{uuid4().hex[:6]}@example.com"
        manager_email = f"manager_{uuid4().hex[:6]}@gmail.com"
        with pg_db, pg_db.cursor() as cur:
            cur.execute(
                "INSERT INTO organizations(id,name,slug) VALUES (%s,%s,%s)", (str(uuid4()), "Org", str(uuid4()))
            )
            cur.execute(
                "INSERT INTO users(id,auth_subject,email,full_name,role) VALUES (%s,%s,%s,%s,'RECRUITER')",
                (recruiter_id, recruiter_id, recruiter_email, "Recruiter User"),
            )
            cur.execute(
                "INSERT INTO users(id,auth_subject,email,full_name,role) VALUES (%s,%s,%s,%s,'HIRING_MANAGER')",
                (manager_id, manager_id, manager_email, "Hiring Manager User"),
            )

        recruiter_headers = {"Authorization": "Bearer " + create_session(pg_db, recruiter_id)}

        # Partial addresses must not enumerate accounts; exact addresses resolve recipients.
        search_res = api.get(f"/api/v1/auth/users/search?q={manager_email[:8]}", headers=recruiter_headers)
        assert search_res.status_code == 200, search_res.text
        assert search_res.json() == []
        search_res = api.get("/api/v1/auth/users/search", params={"q": manager_email}, headers=recruiter_headers)
        assert search_res.status_code == 200, search_res.text
        results = search_res.json()
        assert any(u["id"] == manager_id and u["email"] == manager_email for u in results)
        assert all(u["role"] == "HIRING_MANAGER" for u in results)

        # 2. Create job by manager email instead of UUID
        create_res = api.post(
            "/api/v1/jobs",
            headers=recruiter_headers,
            json={
                "title": "Email Assigned Job",
                "body": "Python experience required",
                "hiring_manager_id": manager_email,
            },
        )
        assert create_res.status_code == 201, create_res.text
        job_data = create_res.json()
        assert job_data["hiring_manager_id"] == manager_id
        assert job_data["hiring_manager_email"] == manager_email

        job_id = job_data["id"]

        # 3. Update job by manager email
        update_res = api.put(
            f"/api/v1/jobs/{job_id}",
            headers=recruiter_headers,
            json={"title": "Updated Email Assigned Job", "body": "Updated body", "hiring_manager_id": manager_email},
        )
        assert update_res.status_code == 200, update_res.text
        assert update_res.json()["hiring_manager_id"] == manager_id
        assert update_res.json()["hiring_manager_email"] == manager_email

        # 4. Assign non-existent email returns 404
        non_existent_res = api.post(
            "/api/v1/jobs",
            headers=recruiter_headers,
            json={
                "title": "Non-existent Job",
                "body": "Valid job description content with enough characters",
                "hiring_manager_id": "nonexistent@example.com",
            },
        )
        assert non_existent_res.status_code == 404
        with pg_db, pg_db.cursor() as cur:
            cur.execute("UPDATE users SET account_status='DISABLED' WHERE id=%s", (manager_id,))
        assert api.get("/api/v1/auth/users/search", params={"q": manager_email}, headers=recruiter_headers).json() == []
    finally:
        app.dependency_overrides[get_hr] = original
