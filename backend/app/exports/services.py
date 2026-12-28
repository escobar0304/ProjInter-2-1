"""O CSV dos resultados do User (US_C014).

- Uma linha por resposta: recurso, questionário, tentativa, classificação, data, pergunta,
  resposta escolhida e se estava certa.
- Os textos e os cabeçalhos vêm no idioma do User (ou em português, se faltar a tradução).
  Em português o separador é `;` e a vírgula decimal, como o Excel português espera; em
  inglês, `,` e o ponto.
- UTF-8 com BOM, para o Excel abrir os acentos certos.
- «Correta» só se preenche quando já não há tentativas desse questionário. Com tentativas por
  fazer, dizer que respostas estavam certas dava as respostas da tentativa seguinte (a mesma
  regra da US_C005).
- Um texto começado por `=`, `+`, `-`, `@`, tabulação ou mudança de linha leva um `'` à frente,
  para a folha de cálculo não o executar como fórmula (OWASP, CSV injection).
"""

import csv
import io
from collections import Counter
from datetime import UTC

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import (
    AnswerOption,
    AnswerOptionTranslation,
    Attempt,
    Enrollment,
    Question,
    Questionnaire,
    QuestionnaireTranslation,
    QuestionTranslation,
    TrainingResourceTranslation,
    User,
)

DEFAULT_LANGUAGE = "pt"
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r", "\n")

HEADERS = {
    "pt": [
        "Recurso",
        "Questionário",
        "Tentativa",
        "Classificação (%)",
        "Data (UTC)",
        "Pergunta",
        "Resposta",
        "Correta",
    ],
    "en": [
        "Resource",
        "Questionnaire",
        "Attempt",
        "Score (%)",
        "Date (UTC)",
        "Question",
        "Answer",
        "Correct",
    ],
}
TYPES = {
    "pt": {"diagnostic": "Diagnóstico", "final": "Final"},
    "en": {"diagnostic": "Diagnostic", "final": "Final"},
}
YES_NO = {"pt": ("Sim", "Não"), "en": ("Yes", "No")}
FILENAMES = {"pt": "os-meus-resultados.csv", "en": "my-results.csv"}


def results_csv(user: User) -> tuple[str, str]:
    """O conteúdo do CSV (com o BOM) e o nome do ficheiro."""
    language = user.preferred_language if user.preferred_language in HEADERS else "pt"
    attempts = db.session.scalars(
        select(Attempt)
        .join(Enrollment, Enrollment.id == Attempt.enrollment_id)
        .where(Enrollment.user_id == user.id)
        .options(selectinload(Attempt.answers))
        .order_by(Attempt.submitted_at, Attempt.id)
    ).all()

    answers = [answer for attempt in attempts for answer in attempt.answers]
    questionnaires = _by_id(Questionnaire, {a.questionnaire_id for a in attempts})
    questions = _by_id(Question, {a.question_id for a in answers})
    options = _by_id(AnswerOption, {a.answer_option_id for a in answers})
    texts = _Texts(language)
    resource_names = texts.load(
        TrainingResourceTranslation,
        TrainingResourceTranslation.training_resource_id,
        TrainingResourceTranslation.name,
        {a.training_resource_id for a in attempts},
    )
    questionnaire_titles = texts.load(
        QuestionnaireTranslation,
        QuestionnaireTranslation.questionnaire_id,
        QuestionnaireTranslation.title,
        questionnaires,
    )
    statements = texts.load(
        QuestionTranslation,
        QuestionTranslation.question_id,
        QuestionTranslation.statement,
        questions,
    )
    option_texts = texts.load(
        AnswerOptionTranslation,
        AnswerOptionTranslation.answer_option_id,
        AnswerOptionTranslation.text,
        options,
    )

    used = Counter((a.enrollment_id, a.questionnaire_id) for a in attempts)
    yes, no = YES_NO[language]
    separator, decimal = (";", ",") if language == "pt" else (",", ".")

    out = io.StringIO()
    writer = csv.writer(out, delimiter=separator, lineterminator="\r\n")
    writer.writerow(HEADERS[language])
    for attempt in attempts:
        questionnaire = questionnaires[attempt.questionnaire_id]
        finished = used[(attempt.enrollment_id, questionnaire.id)] >= questionnaire.max_attempts
        title = questionnaire_titles.get(questionnaire.id) or TYPES[language][questionnaire.type]
        for answer in sorted(attempt.answers, key=lambda a: questions[a.question_id].position):
            option = options[answer.answer_option_id]
            writer.writerow(
                [
                    _safe(resource_names.get(attempt.training_resource_id, "")),
                    _safe(title),
                    attempt.attempt_number,
                    f"{attempt.score:.2f}".replace(".", decimal),
                    attempt.submitted_at.astimezone(UTC).strftime("%Y-%m-%d %H:%M"),
                    _safe(statements.get(answer.question_id, "")),
                    _safe(option_texts.get(option.id, "")),
                    (yes if option.is_correct else no) if finished else "",
                ]
            )
    return "\ufeff" + out.getvalue(), FILENAMES[language]


def _safe(value: str) -> str:
    """Neutraliza um texto que a folha de cálculo leria como fórmula."""
    return f"'{value}" if value.startswith(FORMULA_PREFIXES) else value


def _by_id(model, ids: set[int]) -> dict:
    if not ids:
        return {}
    return {row.id: row for row in db.session.scalars(select(model).where(model.id.in_(ids)))}


class _Texts:
    """Os textos no idioma do User, com o português quando falta a tradução."""

    def __init__(self, language: str) -> None:
        self.languages = list(dict.fromkeys([language, DEFAULT_LANGUAGE]))

    def load(self, model, key, column, ids) -> dict[int, str]:
        if not ids:
            return {}
        rows = db.session.execute(
            select(key, model.language_code, column).where(
                key.in_(list(ids)), model.language_code.in_(self.languages)
            )
        ).all()
        found: dict[int, str] = {}
        for language in reversed(self.languages):
            found.update({row[0]: row[2] for row in rows if row[1] == language})
        return found
