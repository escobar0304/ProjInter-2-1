"""Regras da submissão de uma tentativa (RF19, RF21) e do registo do resultado.

A ordem do recurso (modelo relacional, secção das regras):
1. o diagnóstico abre o conteúdo (US_C003);
2. o final só se responde depois do diagnóstico e de ver o conteúdo (todos os níveis
   publicados a 100% ou, num recurso sem níveis, enrollments.content_accessed_at);
3. cada questionário tem no máximo max_attempts tentativas (D01, D04).

A classificação é calculada aqui, no servidor, e a tentativa é gravada numa só transação
com as respostas (RNF08). Nada fica gravado quando a submissão é recusada.
"""

from datetime import UTC, datetime

from sqlalchemy import exists, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from app.attempts import schemas
from app.attempts.grading import grade
from app.errors import ApiError
from app.extensions import db
from app.models import (
    Attempt,
    AttemptAnswer,
    ContentStatus,
    Enrollment,
    Level,
    LevelProgress,
    Question,
    Questionnaire,
    TrainingResource,
    User,
)

BLOCKED = {
    "not_enrolled": "Inscreve-te no recurso para responder ao questionário.",
    "diagnostic_required": "Responde primeiro ao questionário de diagnóstico.",
    "content_required": "Vê o conteúdo do recurso antes do questionário final.",
    "no_attempts_left": "Já usaste todas as tentativas deste questionário.",
}
ATTEMPT_CONFLICT = (
    409,
    "attempt_conflict",
    "Esta tentativa já foi submetida. Atualiza a página para veres o resultado.",
)


def _published_id() -> int:
    return db.session.scalar(select(ContentStatus.id).where(ContentStatus.code == "published"))


def _questionnaire(questionnaire_id: int, lock: bool = False) -> Questionnaire:
    """Questionário publicado de um recurso publicado; 404 nos outros casos.

    Com lock, a linha fica partilhada (FOR SHARE) até ao fim da transação: o Manager não
    muda as perguntas nem a resposta correta entre a correção e a gravação (US_C002).
    """
    published = _published_id()
    query = (
        select(Questionnaire)
        .join(TrainingResource, TrainingResource.id == Questionnaire.training_resource_id)
        .where(
            Questionnaire.id == questionnaire_id,
            Questionnaire.content_status_id == published,
            TrainingResource.content_status_id == published,
        )
        .options(selectinload(Questionnaire.questions).selectinload(Question.options))
    )
    if lock:
        query = query.with_for_update(read=True, of=Questionnaire)
    questionnaire = db.session.scalar(query)
    if questionnaire is None:
        raise ApiError(404, "not_found", "O questionário não existe.")
    return questionnaire


def _enrollment(user_id: int, resource_id: int, lock: bool = False) -> Enrollment | None:
    query = select(Enrollment).where(
        Enrollment.user_id == user_id, Enrollment.training_resource_id == resource_id
    )
    if lock:
        # Duas submissões da mesma inscrição esperam uma pela outra.
        query = query.with_for_update()
    return db.session.scalar(query)


def _attempts(enrollment: Enrollment | None, questionnaire_id: int) -> list[Attempt]:
    if enrollment is None:
        return []
    return list(
        db.session.scalars(
            select(Attempt)
            .where(
                Attempt.enrollment_id == enrollment.id,
                Attempt.questionnaire_id == questionnaire_id,
            )
            .order_by(Attempt.attempt_number)
        )
    )


def _has_diagnostic_attempt(enrollment: Enrollment, resource_id: int) -> bool:
    """O final pede o diagnóstico, se o recurso tiver um diagnóstico publicado."""
    diagnostic_id = db.session.scalar(
        select(Questionnaire.id).where(
            Questionnaire.training_resource_id == resource_id,
            Questionnaire.type == "diagnostic",
            Questionnaire.content_status_id == _published_id(),
        )
    )
    if diagnostic_id is None:
        return True
    return db.session.scalar(
        select(
            exists().where(
                Attempt.enrollment_id == enrollment.id,
                Attempt.questionnaire_id == diagnostic_id,
            )
        )
    )


def _content_seen(enrollment: Enrollment, resource_id: int) -> bool:
    """Todos os níveis publicados vistos até ao fim ou, sem níveis, o conteúdo aberto."""
    levels = select(Level.id).where(
        Level.training_resource_id == resource_id,
        Level.content_status_id == _published_id(),
    )
    level_count = db.session.scalar(select(func.count()).select_from(levels.subquery()))
    if level_count == 0:
        return enrollment.content_accessed_at is not None
    finished = db.session.scalar(
        select(func.count()).where(
            LevelProgress.enrollment_id == enrollment.id,
            LevelProgress.level_id.in_(levels),
            LevelProgress.progress == 100,
        )
    )
    return finished == level_count


def _blocked_reason(
    enrollment: Enrollment | None, questionnaire: Questionnaire, used: int
) -> str | None:
    if enrollment is None:
        return "not_enrolled"
    if used >= questionnaire.max_attempts:
        return "no_attempts_left"
    if questionnaire.type == "final":
        resource_id = questionnaire.training_resource_id
        if not _has_diagnostic_attempt(enrollment, resource_id):
            return "diagnostic_required"
        if not _content_seen(enrollment, resource_id):
            return "content_required"
    return None


def my_attempts(user_id: int, questionnaire_id: int) -> schemas.MyAttempts:
    questionnaire = _questionnaire(questionnaire_id)
    enrollment = _enrollment(user_id, questionnaire.training_resource_id)
    attempts = _attempts(enrollment, questionnaire.id)
    return schemas.MyAttempts(
        questionnaire_id=questionnaire.id,
        type=questionnaire.type,
        max_attempts=questionnaire.max_attempts,
        attempts=[
            schemas.AttemptSummary(
                attempt_number=item.attempt_number,
                score=item.score,
                submitted_at=item.submitted_at,
            )
            for item in attempts
        ],
        attempts_left=max(questionnaire.max_attempts - len(attempts), 0),
        blocked_reason=_blocked_reason(enrollment, questionnaire, len(attempts)),
    )


def _answers(questionnaire: Questionnaire, answers: list[schemas.AnswerInput]) -> dict[int, int]:
    """Valida as respostas: uma por pergunta, todas as perguntas, opções da própria pergunta."""
    options = {q.id: {option.id for option in q.options} for q in questionnaire.questions}
    chosen: dict[int, int] = {}
    for index, answer in enumerate(answers):
        field = f"answers.{index}"
        if answer.question_id not in options:
            raise ApiError(
                422,
                "validation_error",
                "Esta pergunta não é deste questionário.",
                field=f"{field}.question_id",
            )
        if answer.question_id in chosen:
            raise ApiError(
                422,
                "validation_error",
                "Há mais do que uma resposta para a mesma pergunta.",
                field=f"{field}.question_id",
            )
        if answer.answer_option_id not in options[answer.question_id]:
            raise ApiError(
                422,
                "validation_error",
                "Esta opção não é desta pergunta.",
                field=f"{field}.answer_option_id",
            )
        chosen[answer.question_id] = answer.answer_option_id
    if len(chosen) < len(options):
        raise ApiError(422, "validation_error", "Responde a todas as perguntas.", field="answers")
    return chosen


def submit_attempt(
    user: User, questionnaire_id: int, payload: schemas.AttemptCreate
) -> schemas.AttemptResult:
    questionnaire = _questionnaire(questionnaire_id, lock=True)
    resource_id = questionnaire.training_resource_id
    enrollment = _enrollment(user.id, resource_id, lock=True)
    used = len(_attempts(enrollment, questionnaire.id))

    if enrollment is not None and payload.attempt_number != used + 1:
        raise ApiError(*ATTEMPT_CONFLICT, field="attempt_number")
    reason = _blocked_reason(enrollment, questionnaire, used)
    if reason is not None:
        raise ApiError(409, reason, BLOCKED[reason])
    assert enrollment is not None

    chosen = _answers(questionnaire, payload.answers)
    correct_options = {
        question.id: next((o.id for o in question.options if o.is_correct), None)
        for question in questionnaire.questions
    }
    result = grade(correct_options, chosen)

    attempt = Attempt(
        enrollment_id=enrollment.id,
        questionnaire_id=questionnaire.id,
        training_resource_id=resource_id,
        school_year_id=user.school_year_id,
        attempt_number=used + 1,
        score=result.score,
    )
    db.session.add(attempt)
    db.session.flush()
    db.session.add_all(
        AttemptAnswer(attempt_id=attempt.id, question_id=question_id, answer_option_id=option_id)
        for question_id, option_id in chosen.items()
    )

    if questionnaire.type == "diagnostic" and enrollment.status == "not_started":
        enrollment.status = "in_progress"
    if questionnaire.type == "final" and enrollment.status != "completed":
        # A conclusão é a submissão do primeiro final, seja qual for a classificação (glossário).
        enrollment.status = "completed"
        enrollment.completed_at = datetime.now(UTC)
    # US_C008: o badge e o certificado atribuem-se aqui, na mesma transação, na primeira
    # tentativa do final com 85% ou mais (D04).

    try:
        db.session.commit()
    except IntegrityError:
        # A restrição UNIQUE (enrollment_id, questionnaire_id, attempt_number) apanha o que
        # o bloqueio da inscrição não apanhou.
        db.session.rollback()
        raise ApiError(*ATTEMPT_CONFLICT, field="attempt_number") from None

    return schemas.AttemptResult(
        id=attempt.id,
        questionnaire_id=questionnaire.id,
        type=questionnaire.type,
        attempt_number=attempt.attempt_number,
        score=attempt.score,
        submitted_at=attempt.submitted_at,
        correct=result.correct,
        total=result.total,
        attempts_left=questionnaire.max_attempts - attempt.attempt_number,
        resource_completed=enrollment.status == "completed",
    )
