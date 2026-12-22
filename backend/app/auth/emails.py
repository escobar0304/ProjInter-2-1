"""Textos dos emails da conta, em português e em inglês (US_C019).

Cada email segue no idioma preferido do User; o do Guardian, no idioma do Minor.
Os links levam tokens de uso único e nunca palavras-passe.
"""

from app.email import public_url, send_email
from app.models import User

TEXTS = {
    "verify_email": {
        "pt": (
            "Confirma o teu email",
            "Olá, {name}!\n\n"
            "Para ativares a tua conta na Plataforma de Literacia em Saúde, abre este link "
            "nas próximas 24 horas:\n{link}\n\n"
            "Se não criaste esta conta, ignora este email.",
        ),
        "en": (
            "Confirm your email",
            "Hi, {name}!\n\n"
            "To activate your Health Literacy Platform account, open this link within the "
            "next 24 hours:\n{link}\n\n"
            "If you did not create this account, please ignore this email.",
        ),
    },
    "consent_request": {
        "pt": (
            "Pedido de autorização para a conta de um menor",
            "{name} criou uma conta na Plataforma de Literacia em Saúde e indicou este email "
            "como o do encarregado de educação.\n\n"
            "Para ler a informação e autorizar ou recusar, abra este link nos próximos 7 dias:"
            "\n{link}\n\n"
            "Se não conhece este pedido, pode recusá-lo no mesmo link ou ignorar este email.",
        ),
        "en": (
            "Permission request for a minor's account",
            "{name} created an account on the Health Literacy Platform and gave this email "
            "as their parent or guardian's.\n\n"
            "To read the information and allow or refuse, open this link within the next "
            "7 days:\n{link}\n\n"
            "If you do not recognise this request, you can refuse it at the same link or "
            "ignore this email.",
        ),
    },
    "consent_accepted": {
        "pt": (
            "Autorização registada",
            "Obrigado. A conta de {name} na Plataforma de Literacia em Saúde está autorizada.\n\n"
            "Pode retirar a autorização em qualquer momento, até {name} fazer 18 anos, neste "
            "link (guarde este email):\n{link}\n\n"
            "Ao retirar a autorização, a conta fica suspensa.",
        ),
        "en": (
            "Permission recorded",
            "Thank you. {name}'s Health Literacy Platform account is now allowed.\n\n"
            "You can withdraw your permission at any time, until {name} turns 18, at this "
            "link (please keep this email):\n{link}\n\n"
            "If you withdraw it, the account is suspended.",
        ),
    },
    "consent_revoked": {
        "pt": (
            "A tua conta foi suspensa",
            "Olá, {name}.\n\n"
            "O teu encarregado de educação retirou a autorização para usares a Plataforma de "
            "Literacia em Saúde, por isso a tua conta foi suspensa.\n"
            "Se achas que é um engano, fala com o teu encarregado de educação.",
        ),
        "en": (
            "Your account has been suspended",
            "Hi, {name}.\n\n"
            "Your parent or guardian withdrew their permission for you to use the Health "
            "Literacy Platform, so your account has been suspended.\n"
            "If you think this is a mistake, please talk to your parent or guardian.",
        ),
    },
    "majority_user": {
        "pt": (
            "Fizeste 18 anos: a tua conta é só tua",
            "Parabéns, {name}!\n\n"
            "Como já fizeste 18 anos, a tua conta deixa de depender da autorização do "
            "encarregado de educação. Continuas a usar a plataforma como até aqui.",
        ),
        "en": (
            "You are 18: your account is now fully yours",
            "Happy birthday, {name}!\n\n"
            "Now that you are 18, your account no longer depends on your parent or "
            "guardian's permission. You can keep using the platform as before.",
        ),
    },
    "majority_guardian": {
        "pt": (
            "A autorização deixou de ser necessária",
            "{name} fez 18 anos. A conta na Plataforma de Literacia em Saúde deixa de "
            "depender da sua autorização e o link para a retirar deixou de funcionar.\n\n"
            "Obrigado por ter acompanhado {name} na plataforma.",
        ),
        "en": (
            "Your permission is no longer needed",
            "{name} has turned 18. Their Health Literacy Platform account no longer depends "
            "on your permission, and the link to withdraw it no longer works.\n\n"
            "Thank you for supporting {name} on the platform.",
        ),
    },
    "password_reset": {
        "pt": (
            "Recuperar a palavra-passe",
            "Olá, {name}!\n\n"
            "Pediste para definir uma nova palavra-passe. Abre este link na próxima hora:\n"
            "{link}\n\n"
            "O link só funciona uma vez. Se não foste tu, ignora este email: a tua "
            "palavra-passe não muda.",
        ),
        "en": (
            "Reset your password",
            "Hi, {name}!\n\n"
            "You asked to set a new password. Open this link within the next hour:\n{link}\n\n"
            "The link only works once. If this was not you, please ignore this email: your "
            "password will not change.",
        ),
    },
    "password_changed": {
        "pt": (
            "A tua palavra-passe foi alterada",
            "Olá, {name}.\n\n"
            "A palavra-passe da tua conta foi alterada e as outras sessões terminaram.\n"
            "Se não foste tu, pede já uma nova palavra-passe em {link}",
        ),
        "en": (
            "Your password was changed",
            "Hi, {name}.\n\n"
            "Your account password was changed and your other sessions were signed out.\n"
            "If this was not you, request a new password now at {link}",
        ),
    },
}


def send(kind: str, user: User, to: str | None = None, path: str | None = None) -> None:
    """Envia o email `kind` sobre o `user`, para `to` (por omissão, o próprio User)."""
    language = user.preferred_language if user.preferred_language in ("pt", "en") else "pt"
    subject, body = TEXTS[kind][language]
    link = public_url(path) if path else ""
    send_email(to or user.email, subject, body.format(name=user.name, link=link))
