"""Registo, verificação do email, consentimento parental e sessão (serviço de domínio Registration).

User Stories: US_B010 (João Crasto), US_B011 e US_C019 (Diogo Escobar).

Organização do módulo (ADR-0007):
- routes.py: endpoints HTTP; validam o pedido e chamam o serviço;
- services.py: regras de negócio e transações do registo e da sessão;
- consent.py e recovery.py: consentimento parental e recuperação da palavra-passe (US_C019);
- emails.py: textos dos emails, em português e em inglês;
- schemas.py: formato dos pedidos e das respostas (pydantic).
"""

from flask import Blueprint

bp = Blueprint("auth", __name__)

from app.auth import routes  # noqa: E402, F401


@bp.cli.command("maioridade")
def majority_command():
    """D12: aplica a maioridade aos Users que fizeram 18 anos (correr uma vez por dia)."""
    from app.auth.consent import apply_majority_to_all

    print(f"Contas atualizadas: {apply_majority_to_all()}")


@bp.cli.command("eliminar-dados")
def erase_command():
    """RF49, RNF43: elimina os Minors com a autorização retirada ou recusada há mais de 30 dias
    (correr uma vez por dia)."""
    from app.auth.consent import erase_expired

    print(f"Contas eliminadas: {erase_expired()}")
