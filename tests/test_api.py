from datetime import datetime, timedelta, timezone

import jwt
from app.database.models import User, CreditTransaction
from sqlalchemy import func
from app.database.repository import save_report
from app.services.security import hash_password


def register_user(client, email):
    response = client.post(
        "/auth/register",
        json={
            "email": email,
            "password": "StrongTestPassword123!",
        },
    )
    assert response.status_code == 201
    return response.json()["user"]


def login_user(client, email):
    response = client.post(
        "/auth/login",
        json={
            "email": email,
            "password": "StrongTestPassword123!",
        },
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def test_register_login_and_current_user(client):
    email = "first@example.com"
    created = register_user(client, email)

    token = login_user(client, email)
    response = client.get("/auth/me", headers=auth_header(token))

    assert response.status_code == 200
    assert response.json()["user"]["id"] == created["id"]
    assert response.json()["user"]["email"] == email


def test_protected_routes_reject_missing_token(client):
    assert client.get("/auth/me").status_code == 401
    assert client.get("/reports").status_code == 401

    response = client.post(
        "/analyze",
        json={
            "business_name": "Example Business",
            "website": "https://example.com",
            "description": "A sample business description.",
        },
    )
    assert response.status_code == 401


def test_users_can_only_view_and_delete_their_own_reports(
    client,
    db_session,
):
    user_a = register_user(client, "owner@example.com")
    user_b = register_user(client, "other@example.com")

    token_a = login_user(client, "owner@example.com")
    token_b = login_user(client, "other@example.com")

    report = save_report(
        db=db_session,
        user_id=user_a["id"],
        report_data={
            "business_name": "Owner Business",
            "website": "https://owner-example.com",
            "description": "A test business owned by account A.",
            "findings": [{"title": "Website opportunity"}],
            "pages_researched": 1,
        },
    )

    report_id = report.id

    # Account A can see its own report.
    response_a = client.get(
        "/reports",
        headers=auth_header(token_a),
    )
    assert response_a.status_code == 200
    assert response_a.json()["total"] == 1
    assert response_a.json()["reports"][0]["id"] == report_id

    # Account B cannot see Account A's report.
    response_b = client.get(
        "/reports",
        headers=auth_header(token_b),
    )
    assert response_b.status_code == 200
    assert response_b.json()["total"] == 0

    # Account B cannot retrieve or delete Account A's report.
    detail_b = client.get(
        f"/reports/{report_id}",
        headers=auth_header(token_b),
    )
    assert detail_b.status_code == 404

    delete_b = client.delete(
        f"/reports/{report_id}",
        headers=auth_header(token_b),
    )
    assert delete_b.status_code == 404

    # The report still exists for Account A.
    still_visible = client.get(
        "/reports",
        headers=auth_header(token_a),
    )
    assert still_visible.status_code == 200
    assert still_visible.json()["total"] == 1

    # Account A, the owner, can delete it.
    delete_a = client.delete(
        f"/reports/{report_id}",
        headers=auth_header(token_a),
    )
    assert delete_a.status_code == 200
    assert delete_a.json()["success"] is True

    after_delete = client.get(
        "/reports",
        headers=auth_header(token_a),
    )
    assert after_delete.status_code == 200
    assert after_delete.json()["total"] == 0


def test_invalid_and_expired_tokens_are_rejected(client):
    invalid = client.get(
        "/auth/me",
        headers=auth_header("this-is-not-a-valid-token"),
    )
    assert invalid.status_code == 401

    expired_payload = {
        "sub": "1",
        "iat": datetime.now(timezone.utc) - timedelta(hours=2),
        "exp": datetime.now(timezone.utc) - timedelta(hours=1),
    }
    expired_token = jwt.encode(
        expired_payload,
        "prospectpilot-test-secret-key-at-least-32-chars",
        algorithm="HS256",
    )

    expired = client.get(
        "/auth/me",
        headers=auth_header(expired_token),
    )
    assert expired.status_code == 401


def test_duplicate_email_is_rejected(client):
    email = "duplicate@example.com"
    register_user(client, email)

    response = client.post(
        "/auth/register",
        json={
            "email": email,
            "password": "AnotherStrongPassword123!",
        },
    )
    assert response.status_code == 409


def test_analyze_rejects_user_without_credits(
    client,
    db_session,
):
    from app.database.models import User
    from app.services.security import (
        hash_password,
        create_access_token,
    )

    user = User(
        email="zero-credits@example.com",
        password_hash=hash_password("TestPassword123!"),
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    token = create_access_token(user.id)

    response = client.post(
        "/analyze",
        headers={
            "Authorization": f"Bearer {token}",
        },
        json={
            "business_name": "Test Business",
            "website": "https://example.com",
            "description": "A test business website.",
        },
    )

    assert response.status_code == 402
    assert "credits" in response.json()["detail"].lower()



def test_new_user_receives_starter_credits(
    client,
    db_session,
):
    email = "starter-test@example.com"

    response = client.post(
        "/auth/register",
        json={
            "email": email,
            "password": "StrongTestPassword123!",
        },
    )

    assert response.status_code == 201

    user_id = response.json()["user"]["id"]

    balance = db_session.query(
        func.coalesce(
            func.sum(CreditTransaction.credit_delta),
            0,
        )
    ).filter(
        CreditTransaction.user_id == user_id
    ).scalar()

    assert balance == 20

    transaction = db_session.query(
        CreditTransaction
    ).filter(
        CreditTransaction.user_id == user_id
    ).one()

    assert transaction.transaction_type == "signup_bonus"
    assert transaction.credit_delta == 20
    assert transaction.balance_after == 20
    assert transaction.reference_key.startswith("signup-")
    assert len(transaction.reference_key) > len("signup-")


def test_duplicate_registration_does_not_grant_extra_credits(
    client,
    db_session,
):
    email = "duplicate-starter@example.com"

    first_response = client.post(
        "/auth/register",
        json={
            "email": email,
            "password": "StrongTestPassword123!",
        },
    )

    assert first_response.status_code == 201

    user_id = first_response.json()["user"]["id"]

    second_response = client.post(
        "/auth/register",
        json={
            "email": email,
            "password": "AnotherStrongPassword123!",
        },
    )

    assert second_response.status_code == 409

    transactions = db_session.query(
        CreditTransaction
    ).filter(
        CreditTransaction.user_id == user_id
    ).all()

    assert len(transactions) == 1
    assert transactions[0].credit_delta == 20
