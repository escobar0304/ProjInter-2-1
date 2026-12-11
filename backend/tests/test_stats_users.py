"""Utilizadores registados e ativos nos últimos 30 dias (US_B013)."""

from datetime import date, timedelta

import pytest
from sqlalchemy import func, select

from app.extensions import db
from app.models import AccountStatus, Role, User
from app.stats.services import get_user_totals


def test_activity_window_and_registration(app):
    with app.app_context():
        before = get_user_totals()
        at = db.session.scalar(select(func.now()))
        role = db.session.scalar(select(Role.id).where(Role.code == "registered_user"))
        active_status = db.session.scalar(
            select(AccountStatus.id).where(AccountStatus.code == "active")
        )
        # Os extremos contam; login vazio, antigo ou futuro fica de fora.
        logins = [
            at - timedelta(days=30),
            at,
            None,
            at - timedelta(days=31),
            at + timedelta(seconds=1),
            at,
        ]
        for index, last_login in enumerate(logins):
            db.session.add(
                User(
                    name="Teste contagens",
                    email=f"contagem-{index}@teste.invalid",
                    password_hash="hash",
                    birth_date=date(2000, 1, 1),
                    role_id=role,
                    account_status_id=active_status,
                    last_login_at=last_login,
                    created_at=at + timedelta(days=1) if index == 5 else at - timedelta(days=40),
                )
            )
        db.session.flush()
        try:
            result = get_user_totals()
            assert result.at == at
            assert result.registered_users == before.registered_users + 5
            assert result.active_users == before.active_users + 2
        finally:
            db.session.rollback()


@pytest.mark.parametrize("role", ["manager", "administrator"])
def test_authorized_role(login_as, role):
    response = login_as(role).get("/api/v1/stats/users")
    assert response.status_code == 200
    body = response.get_json()
    assert set(body) == {"at", "registered_users", "active_users"}
    assert body["registered_users"] >= body["active_users"] >= 1


def test_no_session(client):
    assert client.get("/api/v1/stats/users").status_code == 401


def test_no_permission(login_as):
    assert login_as().get("/api/v1/stats/users").status_code == 403
