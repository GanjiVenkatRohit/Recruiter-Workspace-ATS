from fastapi.testclient import TestClient


def _register_recruiter(client: TestClient, email: str, org_name: str) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Recruiter User",
            "email": email,
            "password": "StrongPassword123!",
            "confirm_password": "StrongPassword123!",
            "organization_name": org_name,
        },
    )
    assert response.status_code == 201


def _job_payload(title: str = "Backend Python Engineer", publish: bool = False) -> dict:
    return {
        "title": title,
        "department": "Engineering",
        "location": "Remote",
        "employment_type": "full_time",
        "description": "Build deterministic FastAPI services and PostgreSQL workflows.",
        "min_experience_years": 2,
        "max_experience_years": 5,
        "publish_immediately": publish,
    }


def test_unauthenticated_recruiter_job_endpoints_rejected(client: TestClient) -> None:
    assert client.get("/api/v1/jobs").status_code == 401
    assert client.post("/api/v1/jobs", json=_job_payload()).status_code == 401


def test_recruiter_job_lifecycle_and_public_visibility(client: TestClient) -> None:
    _register_recruiter(client, "alice@acme.com", "Acme Org")

    # Create draft job: must not appear in public careers API.
    create_resp = client.post("/api/v1/jobs", json=_job_payload("Platform Engineer", publish=False))
    assert create_resp.status_code == 201
    job = create_resp.json()
    job_id = job["id"]
    assert job["status"] == "draft"

    assert client.get("/api/v1/public/jobs").json()["total"] == 0
    assert client.get(f"/api/v1/public/jobs/{job_id}").status_code == 404
    assert client.get("/api/v1/dashboard/summary").json()["active_jobs"] == 0

    # Edit draft job
    patch_resp = client.patch(
        f"/api/v1/jobs/{job_id}",
        json={"title": "Senior Platform Engineer", "location": "Bengaluru"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["title"] == "Senior Platform Engineer"
    assert patch_resp.json()["location"] == "Bengaluru"

    # Publish job -> appears on public careers and increments dashboard active_jobs.
    pub_resp = client.post(f"/api/v1/jobs/{job_id}/publish")
    assert pub_resp.status_code == 200
    assert pub_resp.json()["status"] == "published"
    assert pub_resp.json()["published_at"] is not None

    assert client.get("/api/v1/dashboard/summary").json()["active_jobs"] == 1

    public_list = client.get("/api/v1/public/jobs").json()
    assert public_list["total"] == 1
    assert public_list["items"][0]["title"] == "Senior Platform Engineer"
    assert public_list["items"][0]["organization_name"] == "Acme Org"
    assert "created_by_user_id" not in public_list["items"][0]

    public_detail = client.get(f"/api/v1/public/jobs/{job_id}")
    assert public_detail.status_code == 200
    assert public_detail.json()["id"] == job_id

    # Close job -> disappears from public careers.
    close_resp = client.post(f"/api/v1/jobs/{job_id}/close")
    assert close_resp.status_code == 200
    assert close_resp.json()["status"] == "closed"
    assert client.get("/api/v1/public/jobs").json()["total"] == 0
    assert client.get(f"/api/v1/public/jobs/{job_id}").status_code == 404
    assert client.get("/api/v1/dashboard/summary").json()["active_jobs"] == 0

    # Archive job -> cannot edit or publish afterward.
    archive_resp = client.post(f"/api/v1/jobs/{job_id}/archive")
    assert archive_resp.status_code == 200
    assert archive_resp.json()["status"] == "archived"

    assert client.patch(f"/api/v1/jobs/{job_id}", json={"title": "Edited"}).status_code == 409
    assert client.post(f"/api/v1/jobs/{job_id}/publish").status_code == 409


def test_public_job_search_and_filters(client: TestClient) -> None:
    _register_recruiter(client, "alice@acme.com", "Acme Org")

    client.post(
        "/api/v1/jobs",
        json={
            "title": "Python Backend Developer",
            "department": "Engineering",
            "location": "Remote",
            "employment_type": "full_time",
            "description": "Build FastAPI backend APIs and data models.",
            "publish_immediately": True,
        },
    )
    client.post(
        "/api/v1/jobs",
        json={
            "title": "Product Designer",
            "department": "Design",
            "location": "Hyderabad",
            "employment_type": "contract",
            "description": "Design clean candidate and recruiter interfaces.",
            "publish_immediately": True,
        },
    )

    assert client.get("/api/v1/public/jobs", params={"search": "FastAPI"}).json()["total"] == 1
    assert client.get("/api/v1/public/jobs", params={"department": "Design"}).json()["total"] == 1
    assert client.get("/api/v1/public/jobs", params={"location": "Remote"}).json()["total"] == 1
    assert (
        client.get("/api/v1/public/jobs", params={"employment_type": "contract"}).json()["total"]
        == 1
    )


def test_cross_organization_job_isolation(client: TestClient) -> None:
    _register_recruiter(client, "alice@acme.com", "Acme Org")
    alice_job = client.post("/api/v1/jobs", json=_job_payload("Acme Secret Role")).json()
    alice_job_id = alice_job["id"]

    # Second recruiter in a separate organization cannot view or mutate Alice's job.
    client.cookies.clear()
    _register_recruiter(client, "bob@beta.com", "Beta Org")

    assert client.get("/api/v1/jobs").json()["total"] == 0
    assert client.get(f"/api/v1/jobs/{alice_job_id}").status_code == 404
    assert client.patch(f"/api/v1/jobs/{alice_job_id}", json={"title": "Hijacked"}).status_code == 404
    assert client.post(f"/api/v1/jobs/{alice_job_id}/publish").status_code == 404
    assert client.post(f"/api/v1/jobs/{alice_job_id}/close").status_code == 404
    assert client.post(f"/api/v1/jobs/{alice_job_id}/archive").status_code == 404


def test_rich_text_job_description_sanitization_and_length_check(client: TestClient) -> None:
    _register_recruiter(client, "alice@acme.com", "Acme Org")

    # Empty HTML formatting tags must be rejected.
    empty_html = client.post(
        "/api/v1/jobs",
        json={
            "title": "Frontend Engineer",
            "description": "<p><strong>   </strong></p><p><br/></p>",
        },
    )
    assert empty_html.status_code == 422

    # Safe formatting tags are preserved while <script> and inline event attributes are stripped.
    dirty_html = (
        "<h2><strong>About the Role</strong></h2>"
        "<p onclick=\"alert('xss')\">Build <strong>modern</strong> React UIs.</p>"
        "<script>alert('xss')</script>"
        "<ul><li>Work closely with FastAPI engineers</li></ul>"
    )
    created = client.post(
        "/api/v1/jobs",
        json={
            "title": "Frontend Engineer",
            "description": dirty_html,
            "publish_immediately": True,
        },
    )
    assert created.status_code == 201
    saved_desc = created.json()["description"]
    assert "<h2><strong>About the Role</strong></h2>" in saved_desc
    assert "<strong>modern</strong>" in saved_desc
    assert "<ul><li>Work closely with FastAPI engineers</li></ul>" in saved_desc
    assert "<script>" not in saved_desc
    assert "onclick" not in saved_desc
    assert "alert(" not in saved_desc
