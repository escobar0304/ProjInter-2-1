"""Carrega os dados de exemplo para desenvolvimento e demonstração (US_B016).

Junta duas cargas, que podem ser repetidas sem duplicar dados:

1. os dados sintéticos da US_A016 (`gerar_dados.py`): Users, recursos, questionários,
   tentativas, badges e certificados, usados pelas estatísticas (US_B013 a US_B015);
2. contas de demonstração de cada perfil e conteúdos da biblioteca pública (US_B007):
   áreas de saúde, notícias, atividades, publicações e destaques da semana.

As contas usam palavras-passe conhecidas e servem só para o ambiente local.
"""

from __future__ import annotations

import argparse
import hashlib
import os
from collections import Counter
from datetime import UTC, date, datetime, time, timedelta

import psycopg
from argon2 import PasswordHasher

from gerar_dados import create_legal_documents, load_seed

DEMO_PASSWORD = "Literacia2026"
DEMO_DOMAIN = "exemplo.invalid"
DEMO_AUTHOR = "Equipa do projeto"
# Emails dos Users sintéticos da US_A016 (gerar_dados.py).
SYNTHETIC_EMAILS = "seed-a016-%@dados.invalid"

# Iguais aos mocks do frontend (frontend/src/mocks/biblioteca), com a tradução em inglês.
HEALTH_AREAS = {
    "alimentacao": (
        (
            "Alimentação",
            "Explora a alimentação no dia a dia",
            "Um espaço para conhecer os temas de alimentação abordados nas atividades da plataforma.",
        ),
        (
            "Nutrition",
            "Explore everyday nutrition",
            "A space to learn about the nutrition topics covered in the platform's activities.",
        ),
    ),
    "saude-mental": (
        (
            "Saúde mental",
            "Conversar, compreender e pedir apoio",
            "Descobre os temas das sessões sobre bem-estar, relações e apoio na escola.",
        ),
        (
            "Mental health",
            "Talk, understand and ask for support",
            "Discover the session topics on well-being, relationships and support at school.",
        ),
    ),
    "atividade-fisica": (
        (
            "Atividade física",
            "Movimento dentro e fora da escola",
            "Conhece as atividades dedicadas ao movimento e à participação dos jovens.",
        ),
        (
            "Physical activity",
            "Movement in and out of school",
            "Learn about the activities dedicated to movement and youth participation.",
        ),
    ),
}

NEWS = (
    {
        "date": date(2026, 12, 1),
        "area": None,
        "status": "published",
        "pt": (
            "Biblioteca aberta à comunidade",
            (
                "A biblioteca reúne áreas de saúde, notícias e uma agenda que podes consultar "
                "sem criar conta.\n\nEsta notícia faz parte dos conteúdos de demonstração da "
                "plataforma."
            ),
        ),
        "en": (
            "Library open to the community",
            (
                "The library brings together health areas, news and a calendar you can browse "
                "without an account.\n\nThis news item is part of the platform's demo content."
            ),
        ),
    },
    {
        "date": date(2026, 12, 2),
        "area": "saude-mental",
        "status": "published",
        "pt": (
            "Uma conversa sobre bem-estar na escola",
            (
                "A agenda de demonstração inclui uma sessão para conhecer o espaço de conversa "
                "sobre bem-estar na escola.\n\nConsulta a agenda para veres a data e os detalhes "
                "da atividade."
            ),
        ),
        "en": (
            "A conversation about well-being at school",
            (
                "The demo calendar includes a session about the well-being conversation space "
                "at school.\n\nCheck the calendar for the date and details."
            ),
        ),
    },
    {
        "date": date(2026, 12, 3),
        "area": None,
        "status": "published",
        "pt": (
            "Novas atividades para explorar",
            (
                "Os cartões da biblioteca ajudam-te a descobrir os temas e as próximas "
                "atividades.\n\nOs conteúdos apresentados são exemplos para demonstrar a "
                "navegação."
            ),
        ),
        "en": (
            "New activities to explore",
            (
                "The library cards help you discover the topics and upcoming activities.\n\n"
                "The content shown is an example to demonstrate navigation."
            ),
        ),
    },
    {
        # Rascunho: não pode aparecer na API pública.
        "date": date(2026, 12, 4),
        "area": "alimentacao",
        "status": "draft",
        "pt": (
            "Rascunho: lanches para levar para a escola",
            "Notícia em rascunho, para confirmar que a API só devolve conteúdo publicado.",
        ),
        "en": (
            "Draft: snacks to take to school",
            "Draft news item, to check that the API only returns published content.",
        ),
    },
)

ACTIVITIES = (
    {
        # Já passou: não aparece na agenda.
        "days_from_today": -14,
        "area": "atividade-fisica",
        "url": None,
        "pt": (
            "Caminhada pela escola",
            "Atividade de demonstração que já decorreu. Local: pavilhão da escola.",
        ),
        "en": (
            "School walk",
            "Demo activity that has already taken place. Location: school gym.",
        ),
    },
    {
        "days_from_today": 14,
        "area": "alimentacao",
        "url": None,
        "pt": (
            "À descoberta da alimentação",
            (
                "Atividade de demonstração. Local: biblioteca da escola. Uma sessão para "
                "conhecer os temas da plataforma."
            ),
        ),
        "en": (
            "Discovering nutrition",
            (
                "Demo activity. Location: school library. A session to get to know the "
                "platform's topics."
            ),
        ),
    },
    {
        "days_from_today": 21,
        "area": "saude-mental",
        "url": "https://example.org/atividade-demonstracao",
        "pt": (
            "Conversas sobre bem-estar",
            "Atividade online de demonstração. O endereço apresentado é um exemplo.",
        ),
        "en": (
            "Conversations about well-being",
            "Online demo activity. The address shown is an example.",
        ),
    },
)

CATEGORIES = {
    "guias": ("Guias", "Guides"),
    "artigos": ("Artigos", "Articles"),
}

PUBLICATIONS = (
    {
        "area": "alimentacao",
        "category": "guias",
        "url": "https://example.org/guia-alimentacao",
        "pt": (
            "Guia de lanches equilibrados",
            "Ideias simples para lanches na escola.",
        ),
        "en": ("Balanced snacks guide", "Simple ideas for school snacks."),
    },
    {
        "area": "saude-mental",
        "category": "artigos",
        "url": "https://example.org/pedir-apoio",
        "pt": (
            "Como pedir apoio na escola",
            "A quem recorrer e como começar a conversa.",
        ),
        "en": (
            "How to ask for support at school",
            "Who to turn to and how to start talking.",
        ),
    },
    {
        "area": "atividade-fisica",
        "category": "guias",
        "url": "https://example.org/pausas-ativas",
        "pt": (
            "Pausas ativas entre aulas",
            "Exercícios curtos para fazer no intervalo.",
        ),
        "en": ("Active breaks between classes", "Short exercises for the break."),
    },
)


# Contas de cada perfil e estado, com os mesmos nomes dos mocks de autenticação.
ACCOUNTS = (
    {
        "local": "admin",
        "name": "Administrador de Exemplo",
        "birth": date(1980, 1, 15),
        "year": None,
        "role": "administrator",
        "status": "active",
        "consent": None,
    },
    {
        "local": "marta.ferreira",
        "name": "Marta Ferreira",
        "birth": date(1984, 11, 8),
        "year": None,
        "role": "manager",
        "status": "active",
        "consent": None,
    },
    {
        "local": "ana.silva",
        "name": "Ana Silva",
        "birth": date(2008, 3, 2),
        "year": 12,
        "role": "registered_user",
        "status": "active",
        "consent": None,
    },
    {
        "local": "ines.rocha",
        "name": "Inês Rocha",
        "birth": date(2012, 6, 9),
        "year": 9,
        "role": "registered_user",
        "status": "active",
        "consent": "accepted",
    },
    {
        "local": "beatriz.lopes",
        "name": "Beatriz Lopes",
        "birth": date(2010, 5, 14),
        "year": 11,
        "role": "registered_user",
        "status": "pending_consent",
        "consent": "pending",
    },
    {
        "local": "tiago.martins",
        "name": "Tiago Martins",
        "birth": date(2013, 9, 21),
        "year": 8,
        "role": "registered_user",
        "status": "pending_verification",
        "consent": None,
    },
    {
        "local": "rui.costa",
        "name": "Rui Costa",
        "birth": date(2011, 1, 30),
        "year": 10,
        "role": "registered_user",
        "status": "suspended",
        "consent": "accepted",
    },
)

# As datas das contas, da agenda e dos destaques são relativas ao dia da carga, para a
# demonstração funcionar em qualquer dia: há sempre atividades futuras, um destaque na
# semana atual, Users ativos nos últimos 30 dias e um pedido de consentimento por expirar.
ACTIVITY_HOUR = time(17)


def token_hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def lookup(cursor, query: str) -> dict:
    cursor.execute(query)
    return dict(cursor.fetchall())


def clear_previous_demo(cursor) -> None:
    """Apaga só o que esta carga criou, identificado pelo domínio dos emails e pelos títulos."""
    cursor.execute("DELETE FROM users WHERE email LIKE %s", (f"%@{DEMO_DOMAIN}",))

    publication_titles = [item["pt"][0] for item in PUBLICATIONS]
    news_titles = [item["pt"][0] for item in NEWS]
    activity_titles = [item["pt"][0] for item in ACTIVITIES]
    category_names = [names[0] for names in CATEGORIES.values()]
    area_titles = [texts[0][0] for texts in HEALTH_AREAS.values()]

    # Os destaques da semana são apagados em cascata com o conteúdo.
    cursor.execute(
        """
        DELETE FROM publications WHERE id IN (
            SELECT publication_id FROM publication_translations
            WHERE language_code = 'pt' AND title = ANY(%s))
        """,
        (publication_titles,),
    )
    cursor.execute(
        """
        DELETE FROM news_items WHERE id IN (
            SELECT news_item_id FROM news_item_translations
            WHERE language_code = 'pt' AND title = ANY(%s))
        """,
        (news_titles,),
    )
    cursor.execute(
        """
        DELETE FROM activities WHERE id IN (
            SELECT activity_id FROM activity_translations
            WHERE language_code = 'pt' AND title = ANY(%s))
        """,
        (activity_titles,),
    )
    cursor.execute(
        """
        DELETE FROM categories WHERE id IN (
            SELECT category_id FROM category_translations
            WHERE language_code = 'pt' AND name = ANY(%s))
        """,
        (category_names,),
    )
    cursor.execute(
        """
        DELETE FROM health_areas WHERE id IN (
            SELECT health_area_id FROM health_area_translations
            WHERE language_code = 'pt' AND title = ANY(%s))
        """,
        (area_titles,),
    )


def create_accounts(cursor, legal_documents: dict[str, int], now: datetime) -> int:
    roles = lookup(cursor, "SELECT code, id FROM roles")
    statuses = lookup(cursor, "SELECT code, id FROM account_statuses")
    school_years = lookup(cursor, "SELECT year, id FROM school_years")
    hasher = PasswordHasher()
    registered_at = now - timedelta(days=30)
    admin_id = None

    for account in ACCOUNTS:
        verified = account["status"] != "pending_verification"
        active = account["status"] == "active"
        cursor.execute(
            """
            INSERT INTO users (
                name, email, password_hash, birth_date, school_year_id, preferred_language,
                role_id, account_status_id, status_changed_at, privacy_accepted_at,
                privacy_policy_id, email_verified_at, last_login_at, created_at, updated_at
            ) VALUES (%s, %s, %s, %s, %s, 'pt', %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                account["name"],
                f"{account['local']}@{DEMO_DOMAIN}",
                hasher.hash(DEMO_PASSWORD),
                account["birth"],
                school_years.get(account["year"]),
                roles[account["role"]],
                statuses[account["status"]],
                registered_at + timedelta(days=1),
                registered_at,
                legal_documents["privacy_policy"],
                registered_at + timedelta(hours=1) if verified else None,
                now - timedelta(days=2) if active else None,
                registered_at,
                registered_at,
            ),
        )
        user_id = cursor.fetchone()[0]
        if account["role"] == "administrator":
            admin_id = user_id

        if account["consent"]:
            accepted = account["consent"] == "accepted"
            # Um pedido pendente foi feito ontem e ainda está dentro do prazo de 7 dias.
            requested_at = (
                registered_at + timedelta(hours=1)
                if accepted
                else now - timedelta(days=1)
            )
            cursor.execute(
                """
                INSERT INTO parental_consents (
                    user_id, guardian_email, consent_document_id, token_hash,
                    revocation_token_hash, status, requested_at, expires_at, decided_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    user_id,
                    f"encarregado.{account['local']}@{DEMO_DOMAIN}",
                    legal_documents["parental_consent"],
                    token_hash(f"b016-consent-{account['local']}"),
                    token_hash(f"b016-revocation-{account['local']}")
                    if accepted
                    else None,
                    account["consent"],
                    requested_at,
                    requested_at + timedelta(days=7),
                    requested_at + timedelta(days=1) if accepted else None,
                ),
            )
    return admin_id


def create_library(cursor, admin_id: int, today: date, counts: Counter) -> None:
    content_statuses = lookup(cursor, "SELECT code, id FROM content_statuses")
    published = content_statuses["published"]

    area_ids = {}
    for key, (pt, en) in HEALTH_AREAS.items():
        cursor.execute(
            "INSERT INTO health_areas (content_status_id) VALUES (%s) RETURNING id",
            (published,),
        )
        area_ids[key] = cursor.fetchone()[0]
        for language, (title, subtitle, description) in (("pt", pt), ("en", en)):
            cursor.execute(
                """
                INSERT INTO health_area_translations
                    (health_area_id, language_code, title, subtitle, description)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (area_ids[key], language, title, subtitle, description),
            )
        counts["áreas de saúde (biblioteca)"] += 1

    news_ids = []
    for item in NEWS:
        cursor.execute(
            """
            INSERT INTO news_items (health_area_id, author, news_date, content_status_id)
            VALUES (%s, %s, %s, %s) RETURNING id
            """,
            (
                area_ids.get(item["area"]),
                DEMO_AUTHOR,
                item["date"],
                content_statuses[item["status"]],
            ),
        )
        news_id = cursor.fetchone()[0]
        news_ids.append(news_id)
        for language in ("pt", "en"):
            title, body = item[language]
            cursor.execute(
                """
                INSERT INTO news_item_translations (news_item_id, language_code, title, body)
                VALUES (%s, %s, %s, %s)
                """,
                (news_id, language, title, body),
            )
        counts["notícias"] += 1

    activity_ids = []
    for item in ACTIVITIES:
        cursor.execute(
            """
            INSERT INTO activities (health_area_id, starts_at, url, content_status_id)
            VALUES (%s, %s, %s, %s) RETURNING id
            """,
            (
                area_ids[item["area"]],
                datetime.combine(
                    today + timedelta(days=item["days_from_today"]), ACTIVITY_HOUR, UTC
                ),
                item["url"],
                published,
            ),
        )
        activity_id = cursor.fetchone()[0]
        activity_ids.append(activity_id)
        for language in ("pt", "en"):
            title, description = item[language]
            cursor.execute(
                """
                INSERT INTO activity_translations
                    (activity_id, language_code, title, description)
                VALUES (%s, %s, %s, %s)
                """,
                (activity_id, language, title, description),
            )
        counts["atividades"] += 1

    category_ids = {}
    for key, names in CATEGORIES.items():
        cursor.execute(
            "INSERT INTO categories (content_status_id) VALUES (%s) RETURNING id",
            (published,),
        )
        category_ids[key] = cursor.fetchone()[0]
        for language, name in zip(("pt", "en"), names):
            cursor.execute(
                """
                INSERT INTO category_translations (category_id, language_code, name)
                VALUES (%s, %s, %s)
                """,
                (category_ids[key], language, name),
            )
        counts["categorias"] += 1

    publication_ids = []
    for item in PUBLICATIONS:
        cursor.execute(
            """
            INSERT INTO publications
                (health_area_id, category_id, author, url, content_status_id)
            VALUES (%s, %s, %s, %s, %s) RETURNING id
            """,
            (
                area_ids[item["area"]],
                category_ids[item["category"]],
                DEMO_AUTHOR,
                item["url"],
                published,
            ),
        )
        publication_id = cursor.fetchone()[0]
        publication_ids.append(publication_id)
        for language in ("pt", "en"):
            title, description = item[language]
            cursor.execute(
                """
                INSERT INTO publication_translations
                    (publication_id, language_code, title, description)
                VALUES (%s, %s, %s, %s)
                """,
                (publication_id, language, title, description),
            )
        counts["publicações"] += 1

    # Semana atual, de segunda a domingo.
    start = today - timedelta(days=today.weekday())
    end = start + timedelta(days=6)
    highlights = (
        ("news_item_id", news_ids[2]),
        ("activity_id", activity_ids[1]),
        ("publication_id", publication_ids[0]),
    )
    for position, (column, content_id) in enumerate(highlights, start=1):
        cursor.execute(
            f"""
            INSERT INTO weekly_highlights
                (start_date, end_date, position, {column}, created_by)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (start, end, position, content_id, admin_id),
        )
        counts["destaques da semana"] += 1


def refresh_synthetic_logins(cursor, now: datetime) -> None:
    """Desloca o último login dos Users da US_A016 para os dias antes da carga.

    O gerador da US_A016 usa datas fixas (18 a 24/11/2026), para o notebook das métricas
    dar sempre os mesmos resultados; o notebook não usa o last_login_at. Sem esta
    deslocação, ao fim de 30 dias esses Users deixariam de contar como ativos (D06) e o
    indicador da US_B013 mostraria quase só as contas de demonstração. Mantém-se a
    distribuição: o login mais recente fica um dia antes da carga.
    """
    cursor.execute(
        """
        UPDATE users
        SET last_login_at = last_login_at + (
            %(latest)s - (SELECT max(last_login_at) FROM users WHERE email LIKE %(emails)s)
        )
        WHERE email LIKE %(emails)s AND last_login_at IS NOT NULL
        """,
        {"latest": now - timedelta(days=1), "emails": SYNTHETIC_EMAILS},
    )


def load_demo(dsn: str) -> Counter:
    counts = Counter()
    now = datetime.now(UTC)
    with (
        psycopg.connect(dsn) as connection,
        connection.transaction(),
        connection.cursor() as cursor,
    ):
        clear_previous_demo(cursor)
        legal_documents = create_legal_documents(cursor)
        admin_id = create_accounts(cursor, legal_documents, now)
        counts["contas de demonstração"] = len(ACCOUNTS)
        create_library(cursor, admin_id, now.date(), counts)
        refresh_synthetic_logins(cursor, now)
    return counts


def demo_loaded(dsn: str) -> bool:
    with psycopg.connect(dsn) as connection, connection.cursor() as cursor:
        cursor.execute(
            "SELECT EXISTS (SELECT 1 FROM users WHERE email LIKE %s)",
            (f"%@{DEMO_DOMAIN}",),
        )
        return cursor.fetchone()[0]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Carrega os dados de exemplo para desenvolvimento (US_B016)."
    )
    parser.add_argument(
        "--dsn",
        default=os.environ.get("DATABASE_URL"),
        help="DSN PostgreSQL; por omissão usa a variável DATABASE_URL.",
    )
    parser.add_argument(
        "--sem-sinteticos",
        action="store_true",
        help="Não carrega os dados sintéticos da US_A016 (só contas e biblioteca).",
    )
    parser.add_argument(
        "--se-vazia",
        action="store_true",
        help="Só carrega se ainda não houver contas de demonstração (usado no Docker).",
    )
    arguments = parser.parse_args()
    if not arguments.dsn:
        parser.error("indica --dsn ou define DATABASE_URL")
    # As contas têm palavras-passe conhecidas: nunca podem chegar a um servidor real.
    if os.environ.get("FLASK_ENV") == "production":
        parser.error("os dados de exemplo não podem ser carregados em produção")

    if arguments.se_vazia and demo_loaded(arguments.dsn):
        print("Os dados de exemplo já estão carregados.")
        return

    counts = Counter()
    if not arguments.sem_sinteticos:
        counts.update(load_seed(arguments.dsn))
    counts.update(load_demo(arguments.dsn))

    print("Dados de exemplo carregados:")
    for name, count in sorted(counts.items()):
        print(f"- {name}: {count}")
    print(
        f"Contas de demonstração: <nome>@{DEMO_DOMAIN}, palavra-passe {DEMO_PASSWORD}"
    )


if __name__ == "__main__":
    main()
