"""Envio de emails simulado (US_B010), até existir o Email Service (RNF26, Sprint C).

send_email() escreve no log da aplicação o destinatário, o assunto e o texto, com o link,
para se poder seguir o registo em desenvolvimento (docker compose logs api).
Quem chama nunca passa palavras-passe: só links com tokens de uso único.
"""

import logging

from flask import current_app


def send_email(to: str, subject: str, body: str) -> None:
    # Filho do logger do Flask, com nível próprio: sob o gunicorn, o logger da aplicação
    # só mostra avisos e erros.
    logger = current_app.logger.getChild("email")
    logger.setLevel(logging.INFO)
    logger.info("Email simulado para %s | %s\n%s", to, subject, body)
