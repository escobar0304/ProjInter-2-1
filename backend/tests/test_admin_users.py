"""Gestão das contas pelo Administrator (US_C011): UC46, UC47, RF33, RF35, RF47 e RF48."""

import logging
from datetime import UTC, date, datetime

import pytest
from sqlalchemy import delete, select

from app.accounts import schemas, services
from app.extensions import db
from app.models import (
    AccountStatus,
    AuditEvent,
    LegalDocument,
    ParentalConsent,
    Role,
    User,
)
from app.security.passwords import hash_password
from tests.conftest import TEST_PASSWORD

USERS = "/api/v1/admin/users"
TODAY = date.today()
ADULT_BIRTH = date(TODAY.year - 20, 1, 1)
MINOR_BIRTH = date(TODAY.year - 14, 1, 1)
GUARDIAN = "pai.bruno@exemplo.invalid"


@pytest.fixture
def make_user(app):
    """Cria contas com o Role e o estado indicados; apaga-as no fim do teste."""
    created: list[int] = []
    password_hash = hash_password(TEST_PASSWORD)

    def make(email, role="registered_user", status="active", birth_date=ADULT_BIRTH, **fields):
        with app.app_context():
            user = User(
                name=fields.pop("name", "Bruno Costa"),
                email=email,
                password_hash=password_hash,
                birth_date=birth_date,
                role_id=db.session.scalar(select(Role.id).where(Role.code == role)),
                account_status_id=db.session.scalar(
                    select(AccountStatus.id).where(AccountStatus.code == status)
                ),
                email_verified_at=fields.pop("email_verified_at", datetime.now(UTC)),
                **fields,
            )
            db.session.add(user)
            db.session.commit()
            created.append(user.id)
            return user.id

    yield make

    with app.app_context():
        db.session.execute(delete(AuditEvent).where(AuditEvent.target_id.in_(created)))
        db.session.execute(delete(User).where(User.id.in_(created)))
        db.session.commit()


@pytest.fixture
def legal_document(app):
    with app.app_context():
        document = LegalDocument(
            kind="parental_consent", version="c011", language_code="pt", content="Texto legal."
        )
        db.session.add(document)
        db.session.commit()
        document_id = document.id
    yield
    with app.app_context():
        db.session.execute(delete(ParentalConsent))
        db.session.execute(delete(LegalDocument).where(LegalDocument.id == document_id))
        db.session.commit()


@pytest.fixture
def admin(login_as):
    return login_as("administrator")


def _patch(client, user_id, body):
    return client.patch(f"{USERS}/{user_id}", json=body, headers=client.csrf_headers)


def _user(app, user_id):
    with app.app_context():
        user = db.session.get(User, user_id)
        return {
            "role": user.role.code,
            "status": user.account_status.code,
            "birth_date": user.birth_date,
        }


def _audits(app, user_id):
    with app.app_context():
        return [
            (event.action, event.details, event.actor_user_id)
            for event in db.session.scalars(
                select(AuditEvent)
                .where(
                    AuditEvent.target_type == "user",
                    AuditEvent.target_id == user_id,
                    AuditEvent.action.like("user.%"),
                )
                .order_by(AuditEvent.id)
            )
        ]


def _login(app, email):
    client = app.test_client()
    client.get("/api/v1/health")
    headers = {"X-CSRFToken": client.get_cookie("csrf_token").value}
    response = client.post(
        "/api/v1/auth/login", json={"email": email, "password": TEST_PASSWORD}, headers=headers
    )
    assert response.status_code == 200, response.get_json()
    return client


# --- Autorização --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("role", "expected"),
    [(None, 401), ("registered_user", 403), ("manager", 403), ("administrator", 200)],
)
def test_so_o_administrador_gere_contas(app, login_as, role, expected):
    client = login_as(role) if role else app.test_client()
    assert client.get(USERS).status_code == expected


def test_manager_nao_altera_contas(login_as, make_user):
    target = make_user("bruno@exemplo.invalid")
    manager = login_as("manager")
    assert _patch(manager, target, {"role": "manager"}).status_code == 403


# --- Lista ----------------------------------------------------------------------------------


def test_lista_pesquisa_e_filtros(admin, make_user):
    make_user("bruno@exemplo.invalid", name="Bruno Costa")
    make_user("carla@exemplo.invalid", name="Carla Dias", role="manager")
    make_user("duarte@exemplo.invalid", name="Duarte Reis", status="suspended")

    body = admin.get(USERS).get_json()
    assert body["page"] == 1 and body["page_size"] == schemas.PAGE_SIZE
    assert body["total"] == len(body["items"]) == 4  # mais o Administrator da sessão
    assert "password_hash" not in body["items"][0]
    # Da conta mais recente para a mais antiga.
    assert body["items"][0]["email"] == "duarte@exemplo.invalid"

    by_name = admin.get(f"{USERS}?search=carla").get_json()["items"]
    assert [item["email"] for item in by_name] == ["carla@exemplo.invalid"]
    by_email = admin.get(f"{USERS}?search=BRUNO@").get_json()["items"]
    assert [item["name"] for item in by_email] == ["Bruno Costa"]
    managers = admin.get(f"{USERS}?role=manager").get_json()["items"]
    assert [item["email"] for item in managers] == ["carla@exemplo.invalid"]
    suspended = admin.get(f"{USERS}?status=suspended").get_json()["items"]
    assert [item["email"] for item in suspended] == ["duarte@exemplo.invalid"]


def test_lista_paginada(admin, make_user):
    for index in range(schemas.PAGE_SIZE + 2):
        make_user(f"aluno{index}@exemplo.invalid")
    first = admin.get(USERS).get_json()
    second = admin.get(f"{USERS}?page=2").get_json()
    assert first["total"] == second["total"] == schemas.PAGE_SIZE + 3
    assert len(first["items"]) == schemas.PAGE_SIZE and len(second["items"]) == 3
    assert not {i["id"] for i in first["items"]} & {i["id"] for i in second["items"]}


@pytest.mark.parametrize("query", ["role=root", "status=banned", "page=0", "page=x"])
def test_filtros_invalidos(admin, query):
    response = admin.get(f"{USERS}?{query}")
    assert response.status_code == 422
    assert response.get_json()["field"] == query.split("=")[0]


# --- Role -----------------------------------------------------------------------------------


def test_muda_o_perfil_e_fica_auditado(app, admin, make_user):
    target = make_user("bruno@exemplo.invalid")
    session = _login(app, "bruno@exemplo.invalid")

    response = _patch(admin, target, {"role": "manager"})

    assert response.status_code == 200
    assert response.get_json()["role"] == "manager"
    # O Role novo vale logo no pedido seguinte do User.
    assert session.get("/api/v1/auth/me").get_json()["user"]["role"] == "manager"
    action, details, actor = _audits(app, target)[-1]
    assert action == "user.role_change"
    assert details == {"from": "registered_user", "to": "manager"}
    assert actor is not None


def test_nao_altera_a_propria_conta(app, admin):
    me = admin.get("/api/v1/auth/me").get_json()["user"]["id"]
    for body in ({"role": "manager"}, {"status": "suspended"}, {"birth_date": "2000-01-01"}):
        response = _patch(admin, me, body)
        assert response.status_code == 409
        assert response.get_json()["code"] == "own_account"
    assert _user(app, me)["role"] == "administrator"


def test_pode_retirar_outro_administrador(app, admin, make_user):
    other = make_user("chefe@exemplo.invalid", role="administrator")
    assert _patch(admin, other, {"role": "manager"}).status_code == 200
    assert _patch(admin, other, {"role": "administrator"}).status_code == 200
    assert _patch(admin, other, {"status": "suspended"}).status_code == 200


def test_fica_sempre_um_administrador_ativo(app, make_user):
    """Só acontece se dois Administrators se alterarem ao mesmo tempo: o serviço recebe um
    autor que já deixou de ser Administrator ativo."""
    last = make_user("ultimo@exemplo.invalid", role="administrator")
    former = make_user("antigo@exemplo.invalid", role="manager")
    with app.app_context():
        actor = db.session.get(User, former)
        for change in ({"role": "manager"}, {"status": "suspended"}):
            with pytest.raises(services.ApiError) as error:
                services.update_account(actor, last, schemas.AccountUpdate(**change))
            assert error.value.code == "last_administrator"
            db.session.rollback()
    info = _user(app, last)
    assert (info["role"], info["status"]) == ("administrator", "active")


# --- Estado ---------------------------------------------------------------------------------


def test_suspender_termina_a_sessao(app, admin, make_user):
    target = make_user("bruno@exemplo.invalid")
    session = _login(app, "bruno@exemplo.invalid")
    assert session.get("/api/v1/auth/me").status_code == 200

    response = _patch(admin, target, {"status": "suspended"})

    assert response.status_code == 200
    assert response.get_json()["status"] == "suspended"
    assert session.get("/api/v1/auth/me").status_code == 401
    # Reativar não faz voltar a sessão antiga (session_version).
    assert _patch(admin, target, {"status": "active"}).status_code == 200
    assert session.get("/api/v1/auth/me").status_code == 401
    assert [a[1] for a in _audits(app, target)] == [
        {"from": "active", "to": "suspended"},
        {"from": "suspended", "to": "active"},
    ]


def test_estados_pendentes_nao_se_escolhem(admin, make_user):
    target = make_user("bruno@exemplo.invalid")
    response = _patch(admin, target, {"status": "pending_consent"})
    assert response.status_code == 422
    assert response.get_json()["field"] == "status"


def test_so_ativa_com_o_email_confirmado(admin, make_user):
    target = make_user(
        "bruno@exemplo.invalid", status="pending_verification", email_verified_at=None
    )
    response = _patch(admin, target, {"status": "active"})
    assert response.status_code == 409
    assert response.get_json()["code"] == "email_not_verified"
    assert _patch(admin, target, {"status": "deactivated"}).status_code == 200


def test_menor_so_fica_ativo_com_autorizacao(app, admin, make_user, legal_document):
    target = make_user("rita@exemplo.invalid", status="deactivated", birth_date=MINOR_BIRTH)
    with app.app_context():
        document = db.session.scalar(select(LegalDocument.id))
        db.session.add(
            ParentalConsent(
                user_id=target,
                guardian_email=GUARDIAN,
                consent_document_id=document,
                token_hash="recusado",
                status="refused",
                expires_at=datetime(2100, 1, 1, tzinfo=UTC),
                decided_at=datetime.now(UTC),
            )
        )
        db.session.commit()

    response = _patch(admin, target, {"status": "active"})
    assert response.status_code == 409
    assert response.get_json()["code"] == "consent_required"

    # Depois dos 18 anos (data corrigida), a conta recusada pode ser reativada.
    response = _patch(admin, target, {"birth_date": ADULT_BIRTH.isoformat(), "status": "active"})
    assert response.status_code == 200
    assert response.get_json()["status"] == "active"
    assert response.get_json()["consent_status"] == "refused"


# --- Data de nascimento (RF48) ----------------------------------------------------------


def test_data_que_torna_menor_pede_autorizacao(app, admin, make_user, legal_document, caplog):
    caplog.set_level(logging.INFO)
    target = make_user("bruno@exemplo.invalid")
    session = _login(app, "bruno@exemplo.invalid")
    body = {"birth_date": MINOR_BIRTH.isoformat()}

    missing = _patch(admin, target, body)
    assert missing.status_code == 422
    assert missing.get_json()["code"] == "guardian_email_required"
    same = _patch(admin, target, body | {"guardian_email": "bruno@exemplo.invalid"})
    assert same.get_json()["field"] == "guardian_email"
    assert _user(app, target)["birth_date"] == ADULT_BIRTH  # nada mudou

    response = _patch(admin, target, body | {"guardian_email": GUARDIAN})

    assert response.status_code == 200
    account = response.get_json()
    assert account["status"] == "pending_consent"
    assert account["is_minor"] is True and account["consent_status"] == "pending"
    assert session.get("/api/v1/auth/me").status_code == 401
    assert any(
        f"Email simulado para {GUARDIAN} " in record.getMessage()
        and "/consentimento?token=" in record.getMessage()
        for record in caplog.records
    )
    action, details, _ = _audits(app, target)[-1]
    assert action == "user.birth_date_change"
    assert details == {"is_minor": True, "consent_requested": True}


def test_data_que_torna_adulto_aplica_a_maioridade(app, admin, make_user, legal_document):
    target = make_user("bruno@exemplo.invalid")
    _patch(admin, target, {"birth_date": MINOR_BIRTH.isoformat(), "guardian_email": GUARDIAN})
    assert _user(app, target)["status"] == "pending_consent"

    response = _patch(admin, target, {"birth_date": ADULT_BIRTH.isoformat()})

    assert response.status_code == 200
    assert response.get_json()["status"] == "active"
    assert response.get_json()["consent_status"] == "expired"


def test_menor_com_pedido_aberto_nao_recebe_outro(app, admin, make_user, legal_document):
    target = make_user("bruno@exemplo.invalid")
    _patch(admin, target, {"birth_date": MINOR_BIRTH.isoformat(), "guardian_email": GUARDIAN})
    response = _patch(admin, target, {"birth_date": date(TODAY.year - 15, 6, 1).isoformat()})
    assert response.status_code == 200
    with app.app_context():
        assert db.session.query(ParentalConsent).filter_by(user_id=target).count() == 1


@pytest.mark.parametrize("birth_date", ["2999-01-01", "1850-01-01", "ontem"])
def test_data_invalida(admin, make_user, birth_date):
    target = make_user("bruno@exemplo.invalid")
    response = _patch(admin, target, {"birth_date": birth_date})
    assert response.status_code == 422
    assert response.get_json()["field"] == "birth_date"


# --- Pedidos inválidos ------------------------------------------------------------------


def test_pedido_vazio_e_conta_inexistente(admin, make_user):
    target = make_user("bruno@exemplo.invalid")
    assert _patch(admin, target, {}).status_code == 422
    response = _patch(admin, 999_999_999, {"role": "manager"})
    assert response.status_code == 404
    assert response.get_json()["code"] == "user_not_found"
