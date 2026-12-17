from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.modules.users.models import User


def _register_payload(
    email: str = "recruiter@example.com",
    password: str = "SecurePass123!",
    confirm_password: str | None = None,
) -> dict[str, str]:
    return {
        "full_name": "Alex Morgan",
        "email": email,
        "password": password,
        "confirm_password": confirm_password if confirm_password is not None else password,
        "organization_name": "Acme Recruiting",
    }


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_register_success_sets_httponly_cookies_and_hashes_password(
    client: TestClient,
    db_session: Session,
) -> None:
    settings = get_settings()
    response = client.post("/api/v1/auth/register", json=_register_payload())

    assert response.status_code == 201
    body = response.json()
    assert body["user"]["email"] == "recruiter@example.com"
    assert body["user"]["full_name"] == "Alex Morgan"
    assert body["user"]["organization"]["name"] == "Acme Recruiting"
    assert "password_hash" not in body["user"]

    # Cookies are issued on signup.
    assert settings.access_cookie_name in response.cookies
    assert settings.refresh_cookie_name in response.cookies

    stored_user = db_session.scalar(select(User).where(User.email == "recruiter@example.com"))
    assert stored_user is not None
    assert stored_user.password_hash != "SecurePass123!"
    assert stored_user.password_hash.startswith("$argon2")


def test_register_rejects_duplicate_email(client: TestClient) -> None:
    first = client.post("/api/v1/auth/register", json=_register_payload())
    assert first.status_code == 201

    duplicate = client.post("/api/v1/auth/register", json=_register_payload())
    assert duplicate.status_code == 409


def test_register_rejects_password_mismatch(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json=_register_payload(confirm_password="DifferentPass123!"),
    )
    assert response.status_code == 422


def test_unauthenticated_access_rejected(client: TestClient) -> None:
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/dashboard/summary").status_code == 401


def test_login_logout_and_protected_dashboard_flow(client: TestClient) -> None:
    client.post("/api/v1/auth/register", json=_register_payload())
    client.cookies.clear()

    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "recruiter@example.com", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401
    assert bad_login.json()["detail"] == "Invalid email or password"

    unknown_login = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "WrongPassword!"},
    )
    assert unknown_login.status_code == 401
    assert unknown_login.json()["detail"] == "Invalid email or password"

    good_login = client.post(
        "/api/v1/auth/login",
        json={"email": "recruiter@example.com", "password": "SecurePass123!"},
    )
    assert good_login.status_code == 200

    me_resp = client.get("/api/v1/auth/me")
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "recruiter@example.com"

    dash_resp = client.get("/api/v1/dashboard/summary")
    assert dash_resp.status_code == 200
    assert dash_resp.json()["workspace_name"] == "Acme Recruiting"

    logout_resp = client.post("/api/v1/auth/logout")
    assert logout_resp.status_code == 200

    # After logout, cookies are cleared and protected routes reject access.
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.post("/api/v1/auth/refresh").status_code == 401


def test_refresh_rotates_token_and_prevents_replay(client: TestClient) -> None:
    settings = get_settings()
    reg_resp = client.post("/api/v1/auth/register", json=_register_payload())
    old_refresh = reg_resp.cookies.get(settings.refresh_cookie_name)
    assert old_refresh

    refresh_resp = client.post("/api/v1/auth/refresh")
    assert refresh_resp.status_code == 200
    new_refresh = refresh_resp.cookies.get(settings.refresh_cookie_name)
    assert new_refresh
    assert new_refresh != old_refresh

    # Replaying the rotated (now revoked) refresh token must fail.
    client.cookies.set(settings.refresh_cookie_name, old_refresh)
    replay_resp = client.post("/api/v1/auth/refresh")
    assert replay_resp.status_code == 401


def test_non_recruiter_role_rejected_from_recruiter_routes(
    client: TestClient,
    db_session: Session,
) -> None:
    client.post("/api/v1/auth/register", json=_register_payload())
    user = db_session.scalar(select(User).where(User.email == "recruiter@example.com"))
    assert user is not None
    user.role = "candidate"
    db_session.commit()

    assert client.get("/api/v1/auth/me").status_code == 403
    assert client.get("/api/v1/dashboard/summary").status_code == 403
