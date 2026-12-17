from fastapi.testclient import TestClient


def _register_recruiter(client: TestClient, email: str, org_name: str) -> None:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Recruiter Alpha",
            "email": email,
            "password": "StrongPassword123!",
            "confirm_password": "StrongPassword123!",
            "organization_name": org_name,
        },
    )
    assert resp.status_code == 201


def _seed_job_and_applications(client: TestClient) -> tuple[str, str, str]:
    job_id = client.post(
        "/api/v1/jobs",
        json={
            "title": "Senior Python Engineer",
            "description": "Build rule-based FastAPI services and PostgreSQL pipelines.",
            "publish_immediately": True,
        },
    ).json()["id"]

    app1 = client.post(
        "/api/v1/applications/manual",
        json={
            "job_id": job_id,
            "full_name": "Ananya Rao",
            "email": "ananya@example.com",
            "location": "Remote",
            "total_experience_years": 4.0,
            "skills": ["Python", "FastAPI", "PostgreSQL"],
            "education": [{"degree": "B.Tech CS", "institution": "IIT", "graduation_year": 2020}],
            "confirmed": True,
        },
    )
    assert app1.status_code == 201

    app2 = client.post(
        "/api/v1/applications/manual",
        json={
            "job_id": job_id,
            "full_name": "Vikram Das",
            "email": "vikram@example.com",
            "total_experience_years": None,
            "skills": ["Python", "FastAPI"],
            "education": [],
            "confirmed": True,
        },
    )
    assert app2.status_code == 201
    return job_id, app1.json()["id"], app2.json()["id"]


def test_candidate_management_status_notes_and_evaluation_workflow(client: TestClient) -> None:
    _register_recruiter(client, "alpha@acme.com", "Acme Org")
    job_id, app1_id, app2_id = _seed_job_and_applications(client)

    # Candidate listing, filtering, detail, and correction
    cand_list = client.get("/api/v1/candidates", params={"skill": "PostgreSQL"}).json()
    assert cand_list["total"] == 1
    cand_id = cand_list["items"][0]["id"]

    cand_detail = client.get(f"/api/v1/candidates/{cand_id}").json()
    assert len(cand_detail["applications"]) == 1

    patched_cand = client.patch(
        f"/api/v1/candidates/{cand_id}",
        json={"location": "Hyderabad", "skills": ["Python", "FastAPI", "PostgreSQL", "Docker"]},
    )
    assert patched_cand.status_code == 200
    assert patched_cand.json()["location"] == "Hyderabad"
    assert "Docker" in patched_cand.json()["skills"]

    # Application status change & notes timeline
    status_resp = client.patch(
        f"/api/v1/applications/{app1_id}",
        json={"status": "under_review"},
    )
    assert status_resp.status_code == 200
    assert status_resp.json()["status"] == "under_review"

    note_resp = client.post(
        f"/api/v1/applications/{app1_id}/notes",
        json={"content": "Strong FastAPI background; ready for technical screen."},
    )
    assert note_resp.status_code == 201
    assert len(note_resp.json()["notes"]) == 1
    assert len(note_resp.json()["activities"]) >= 3

    # Configure evaluation rules v1 and v2
    r1 = client.put(
        f"/api/v1/jobs/{job_id}/rules",
        json={
            "min_experience_years": 2.0,
            "mandatory_skills": ["Python", "FastAPI"],
            "preferred_skills": [{"skill": "Docker", "weight": 2.0}],
            "required_education_keywords": ["B.Tech"],
            "shortlist_score_threshold": 70.0,
        },
    )
    assert r1.status_code == 200
    assert r1.json()["version_number"] == 1

    r2 = client.put(
        f"/api/v1/jobs/{job_id}/rules",
        json={
            "min_experience_years": 2.0,
            "mandatory_skills": ["Python", "FastAPI"],
            "preferred_skills": [{"skill": "PostgreSQL", "weight": 2.0}],
            "required_education_keywords": ["B.Tech"],
            "shortlist_score_threshold": 75.0,
        },
    )
    assert r2.status_code == 200
    assert r2.json()["version_number"] == 2
    assert len(client.get(f"/api/v1/jobs/{job_id}/rules/versions").json()) == 2

    # Run evaluation across job applications against active v2 rule
    run_resp = client.post(f"/api/v1/jobs/{job_id}/evaluations/run")
    assert run_resp.status_code == 200
    run_body = run_resp.json()
    assert run_body["rule_version_number"] == 2
    assert run_body["evaluated_count"] == 2
    assert run_body["shortlisted_count"] == 1
    assert run_body["needs_review_count"] == 1

    # Dashboard reflects live shortlisted & needs_review counts
    dash = client.get("/api/v1/dashboard/summary").json()
    assert dash["shortlisted_candidates"] == 1
    assert dash["needs_review_candidates"] == 1

    # Recruiter overrides Vikram's evaluation with a reason
    override_resp = client.post(
        f"/api/v1/applications/{app2_id}/evaluations/override",
        json={
            "category": "shortlisted",
            "reason": "Verified 3 years experience during phone pre-screen.",
        },
    )
    assert override_resp.status_code == 200
    assert override_resp.json()["is_overridden"] is True
    assert override_resp.json()["effective_category"] == "shortlisted"

    dash_after = client.get("/api/v1/dashboard/summary").json()
    assert dash_after["shortlisted_candidates"] == 2
    assert dash_after["needs_review_candidates"] == 0

    # Cross-org isolation
    client.cookies.clear()
    _register_recruiter(client, "beta@other.com", "Beta Org")
    assert client.get("/api/v1/candidates").json()["total"] == 0
    assert client.get(f"/api/v1/candidates/{cand_id}").status_code == 404
    assert client.post(f"/api/v1/jobs/{job_id}/evaluations/run").status_code == 404
