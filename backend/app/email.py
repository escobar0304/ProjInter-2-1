"""Envio de emails (RNF26, US_C019).

Com SMTP_HOST definido, os emails saem por SMTP: em desenvolvimento para o Mailpit do
Docker Compose (http://localhost:8025), noutro ambiente para o servidor indicado no .env.
Sem SMTP_HOST (por exemplo, nos testes), o email é só escrito no log da aplicação, com o
destinatário, o assunto e o texto.

Quem chama nunca passa palavras-passe: só links com tokens de uso único.
"""

import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import make_msgid

from flask import current_app


def public_url(path: str) -> str:
    """Endereço completo de uma página do frontend, para os links dos emails."""
    return current_app.config["PUBLIC_URL"].rstrip("/") + path


def send_email(to: str, subject: str, body: str) -> None:
    """Envia um email de texto. Uma falha no envio fica no log e não interrompe o pedido:
    o que o originou (registo, decisão, recuperação) já está gravado."""
    config = current_app.config
    logger = current_app.logger.getChild("email")
    # Nível próprio: sob o gunicorn, o logger da aplicação só mostra avisos e erros.
    logger.setLevel(logging.INFO)

    if not config.get("SMTP_HOST"):
        logger.info("Email simulado para %s | %s\n%s", to, subject, body)
        return

    message = EmailMessage()
    message["From"] = config["MAIL_FROM"]
    message["To"] = to
    message["Subject"] = subject
    message["Message-ID"] = make_msgid(domain=config["MAIL_FROM"].rpartition("@")[2] or None)
    message.set_content(body)

    try:
        with smtplib.SMTP(config["SMTP_HOST"], config["SMTP_PORT"], timeout=10) as smtp:
            if config["SMTP_STARTTLS"]:
                smtp.starttls(context=ssl.create_default_context())
            if config.get("SMTP_USERNAME"):
                smtp.login(config["SMTP_USERNAME"], config["SMTP_PASSWORD"])
            smtp.send_message(message)
        logger.info("Email enviado para %s | %s", to, subject)
    except (OSError, smtplib.SMTPException):
        logger.exception("Não foi possível enviar o email para %s | %s", to, subject)
