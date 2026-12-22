"""Envio de emails por SMTP (RNF26, US_C019), sem servidor real: o smtplib é simulado."""

import smtplib

import pytest

from app.email import public_url, send_email


class FakeSMTP:
    """Regista o que o send_email faz com a ligação SMTP."""

    instances: list["FakeSMTP"] = []
    fail_with: Exception | None = None

    def __init__(self, host, port, timeout):
        self.host, self.port, self.timeout = host, port, timeout
        self.calls: list[str] = []
        self.sent = []
        FakeSMTP.instances.append(self)

    def __enter__(self):
        if FakeSMTP.fail_with:
            raise FakeSMTP.fail_with
        return self

    def __exit__(self, *exc):
        return False

    def starttls(self, context):
        self.calls.append("starttls")

    def login(self, username, password):
        self.calls.append(f"login:{username}")

    def send_message(self, message):
        self.sent.append(message)


@pytest.fixture
def smtp(app, monkeypatch):
    FakeSMTP.instances = []
    FakeSMTP.fail_with = None
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    app.config.update(
        SMTP_HOST="mail.exemplo.invalid",
        SMTP_PORT=587,
        SMTP_STARTTLS=True,
        SMTP_USERNAME="",
        SMTP_PASSWORD="",
        MAIL_FROM="Literacia <nao-responder@literacia.invalid>",
    )
    return app


def test_sem_smtp_o_email_fica_no_log(app, caplog):
    with app.app_context(), caplog.at_level("INFO"):
        send_email("aluno@exemplo.invalid", "Assunto", "Texto do email")
    assert "Email simulado para aluno@exemplo.invalid | Assunto" in caplog.text
    assert "Texto do email" in caplog.text


def test_com_smtp_envia_a_mensagem(smtp):
    with smtp.app_context():
        send_email("aluno@exemplo.invalid", "Assunto", "Texto do email")

    [connection] = FakeSMTP.instances
    assert (connection.host, connection.port) == ("mail.exemplo.invalid", 587)
    assert connection.calls == ["starttls"]
    [message] = connection.sent
    assert message["To"] == "aluno@exemplo.invalid"
    assert message["Subject"] == "Assunto"
    assert message["From"] == "Literacia <nao-responder@literacia.invalid>"
    assert "@literacia.invalid>" in message["Message-ID"]
    assert message.get_content().strip() == "Texto do email"


def test_com_utilizador_faz_login_e_sem_starttls_nao_o_pede(smtp):
    smtp.config.update(SMTP_STARTTLS=False, SMTP_USERNAME="conta", SMTP_PASSWORD="segredo")
    with smtp.app_context():
        send_email("aluno@exemplo.invalid", "Assunto", "Texto")
    assert FakeSMTP.instances[0].calls == ["login:conta"]


def test_uma_falha_no_envio_fica_no_log_e_nao_interrompe(smtp, caplog):
    FakeSMTP.fail_with = OSError("ligação recusada")
    with smtp.app_context(), caplog.at_level("INFO"):
        send_email("aluno@exemplo.invalid", "Assunto", "Texto")
    assert "Não foi possível enviar o email para aluno@exemplo.invalid" in caplog.text


def test_public_url_junta_o_endereco_do_frontend(app):
    app.config["PUBLIC_URL"] = "https://literacia.exemplo/"
    with app.app_context():
        assert (
            public_url("/consentimento?token=x")
            == "https://literacia.exemplo/consentimento?token=x"
        )
