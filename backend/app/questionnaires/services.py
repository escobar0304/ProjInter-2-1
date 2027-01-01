"""Regras de negócio do módulo questionnaires (modelo de domínio, agregado Questionnaire).

- Cada recurso tem, no máximo, um questionário de diagnóstico e um final.
- Só se publica com pelo menos uma pergunta, e cada pergunta com pelo menos duas opções e
  exatamente uma correta. Um questionário publicado pode ser editado, mas uma alteração que
  o deixe inválido é recusada.
- Depois da primeira tentativa, as perguntas, as opções e a resposta correta não mudam, para
  as classificações continuarem comparáveis. O título, a descrição, o máximo de tentativas e
  o estado continuam editáveis.
- As perguntas e as opções têm posições seguidas, a começar em 1.
- Cada alteração fica no registo de auditoria, com quem a fez (RNF34).

Cada alteração bloqueia primeiro a linha do questionário (FOR UPDATE). Uma tentativa nova
também precisa dessa linha (chave estrangeira), por isso não pode ser gravada entre a
verificação das tentativas e a alteração das perguntas.
"""

from sqlalchemy import delete, func, select
from sqlalchemy.orm import selectinload

from app.content.services import (
    _apply_translations,
    _audit,
    _get_or_404,
    _status_codes,
    _status_ids,
    _texts,
)
from app.errors import ApiError
from app.extensions import db
from app.models import (
    AnswerOption,
    AnswerOptionTranslation,
    Attempt,
    Question,
    Questionnaire,
    QuestionnaireTranslation,
    QuestionTranslation,
    TrainingResource,
)
from app.questionnaires import schemas

MIN_OPTIONS = 2

STATUS_ACTIONS = {
    "draft": "questionnaire.unpublish",
    "published": "questionnaire.publish",
    "archived": "questionnaire.archive",
}


# --- Leitura --------------------------------------------------------------------------


def _full(query):
    """Junta à consulta as perguntas, as opções e os textos, sem um pedido por linha."""
    return query.options(
        selectinload(Questionnaire.translations),
        selectinload(Questionnaire.questions).options(
            selectinload(Question.translations),
            selectinload(Question.options).selectinload(AnswerOption.translations),
        ),
    ).execution_options(populate_existing=True)


def _attempt_count(questionnaire_id: int) -> int:
    return db.session.scalar(
        select(func.count(Attempt.id)).where(Attempt.questionnaire_id == questionnaire_id)
    )


def _publish_issues(questionnaire: Questionnaire) -> list[schemas.PublishIssue]:
    """O que impede a publicação, pela ordem das perguntas."""
    if not questionnaire.questions:
        return [
            schemas.PublishIssue(
                code="no_questions",
                message="O questionário precisa de pelo menos uma pergunta.",
                field="questions",
                question_id=None,
            )
        ]
    issues = []
    for index, question in enumerate(questionnaire.questions):
        if len(question.options) < MIN_OPTIONS:
            code = "too_few_options"
            message = f"A pergunta {index + 1} precisa de pelo menos duas opções de resposta."
        elif sum(option.is_correct for option in question.options) != 1:
            code = "no_correct_option"
            message = f"A pergunta {index + 1} não tem a resposta correta assinalada."
        else:
            continue
        issues.append(
            schemas.PublishIssue(
                code=code,
                message=message,
                field=f"questions.{index}.options",
                question_id=question.id,
            )
        )
    return issues


def _questionnaire_out(
    questionnaire: Questionnaire, codes: dict[int, str]
) -> schemas.Questionnaire:
    return schemas.Questionnaire(
        id=questionnaire.id,
        training_resource_id=questionnaire.training_resource_id,
        type=questionnaire.type,
        status=codes[questionnaire.content_status_id],
        max_attempts=questionnaire.max_attempts,
        translations=_texts(questionnaire.translations, schemas.QuestionnaireText),
        questions=[
            schemas.Question(
                id=question.id,
                position=question.position,
                translations=_texts(question.translations, schemas.QuestionText),
                options=[
                    schemas.Option(
                        id=option.id,
                        position=option.position,
                        is_correct=option.is_correct,
                        translations=_texts(option.translations, schemas.OptionText),
                    )
                    for option in question.options
                ],
            )
            for question in questionnaire.questions
        ],
        attempt_count=_attempt_count(questionnaire.id),
        publish_issues=_publish_issues(questionnaire),
    )


def list_questionnaires(resource_id: int) -> list[schemas.Questionnaire]:
    _get_or_404(TrainingResource, resource_id, "O recurso não existe.")
    query = (
        select(Questionnaire)
        .where(Questionnaire.training_resource_id == resource_id)
        .order_by(Questionnaire.type)  # diagnostic, final
    )
    codes = _status_codes()
    return [_questionnaire_out(item, codes) for item in db.session.scalars(_full(query))]


def get_questionnaire(questionnaire_id: int) -> schemas.Questionnaire:
    questionnaire = db.session.scalar(
        _full(select(Questionnaire).where(Questionnaire.id == questionnaire_id))
    )
    if questionnaire is None:
        raise _not_found()
    return _questionnaire_out(questionnaire, _status_codes())


# --- Verificações antes de alterar ------------------------------------------------------


def _not_found() -> ApiError:
    return ApiError(404, "not_found", "O questionário não existe.")


def _lock(questionnaire_id: int) -> Questionnaire:
    """Questionário completo, com a linha bloqueada até ao fim da transação."""
    # Primeiro o bloqueio e só depois a leitura, para ver as alterações de quem o tinha antes.
    locked = db.session.scalar(
        select(Questionnaire.id).where(Questionnaire.id == questionnaire_id).with_for_update()
    )
    if locked is None:
        raise _not_found()
    return db.session.scalar(
        _full(select(Questionnaire).where(Questionnaire.id == questionnaire_id))
    )


def _lock_by_question(question_id: int) -> tuple[Questionnaire, Question]:
    questionnaire_id = db.session.scalar(
        select(Question.questionnaire_id).where(Question.id == question_id)
    )
    if questionnaire_id is not None:
        questionnaire = _lock(questionnaire_id)
        for question in questionnaire.questions:
            if question.id == question_id:
                return questionnaire, question
    raise ApiError(404, "not_found", "A pergunta não existe.")


def _check_no_attempts(questionnaire: Questionnaire, message: str) -> None:
    if _attempt_count(questionnaire.id):
        raise ApiError(409, "questionnaire_has_attempts", message)


def _check_questions_editable(questionnaire: Questionnaire) -> None:
    _check_no_attempts(
        questionnaire,
        "Este questionário já tem tentativas: não podes acrescentar nem apagar perguntas, "
        "para os resultados continuarem comparáveis. Só os textos se podem corrigir.",
    )


def _check_publishable(questionnaire: Questionnaire) -> None:
    issues = _publish_issues(questionnaire)
    if issues:
        first = issues[0]
        raise ApiError(409, first.code, first.message, field=first.field)


def _finish_questions(questionnaire: Questionnaire) -> schemas.Questionnaire:
    """Confirma que um questionário publicado continua válido e grava."""
    db.session.flush()
    if questionnaire.content_status_id == _status_ids()["published"]:
        db.session.expire_all()
        _check_publishable(questionnaire)
    db.session.commit()
    return get_questionnaire(questionnaire.id)


# --- Questionários --------------------------------------------------------------------


def create_questionnaire(
    resource_id: int, payload: schemas.QuestionnaireCreate
) -> schemas.Questionnaire:
    # Bloqueia o recurso: dois pedidos ao mesmo tempo não criam o mesmo tipo duas vezes.
    resource = db.session.scalar(
        select(TrainingResource)
        .where(TrainingResource.id == resource_id)
        .with_for_update(key_share=True)
    )
    if resource is None:
        raise ApiError(404, "not_found", "O recurso não existe.")
    exists = db.session.scalar(
        select(Questionnaire.id).where(
            Questionnaire.training_resource_id == resource_id, Questionnaire.type == payload.type
        )
    )
    if exists:
        raise ApiError(
            409,
            "questionnaire_exists",
            "Este recurso já tem um questionário deste tipo.",
            field="type",
        )
    questionnaire = Questionnaire(
        training_resource_id=resource_id,
        type=payload.type,
        max_attempts=payload.max_attempts,
        content_status_id=_status_ids()[payload.status],
    )
    if payload.status == "published":  # ainda sem perguntas
        _check_publishable(questionnaire)
    db.session.add(questionnaire)
    db.session.flush()
    _apply_translations(
        questionnaire.translations,
        QuestionnaireTranslation,
        {"questionnaire_id": questionnaire.id},
        payload.translations,
    )
    _audit(
        "questionnaire.create",
        "questionnaire",
        questionnaire.id,
        {"training_resource_id": resource_id, "type": payload.type},
    )
    db.session.commit()
    return get_questionnaire(questionnaire.id)


def update_questionnaire(
    questionnaire_id: int, payload: schemas.QuestionnaireUpdate
) -> schemas.Questionnaire:
    questionnaire = _lock(questionnaire_id)
    status_id = _status_ids()[payload.status] if payload.status else None
    action = "questionnaire.update"
    if status_id and status_id != questionnaire.content_status_id:
        if payload.status == "published":
            _check_publishable(questionnaire)
        questionnaire.content_status_id = status_id
        action = STATUS_ACTIONS[payload.status]
    if payload.max_attempts is not None:
        questionnaire.max_attempts = payload.max_attempts
    _apply_translations(
        questionnaire.translations,
        QuestionnaireTranslation,
        {"questionnaire_id": questionnaire.id},
        payload.translations,
    )
    _audit(action, "questionnaire", questionnaire.id, {"fields": sorted(payload.model_fields_set)})
    db.session.commit()
    return get_questionnaire(questionnaire_id)


def remove_questionnaire(questionnaire_id: int) -> schemas.Removal:
    questionnaire = _lock(questionnaire_id)
    _check_no_attempts(
        questionnaire,
        "Este questionário já tem tentativas e não pode ser apagado. Arquiva-o em vez disso.",
    )
    # A base de dados apaga as perguntas, as opções e os textos (ON DELETE CASCADE).
    details = {
        "training_resource_id": questionnaire.training_resource_id,
        "type": questionnaire.type,
    }
    db.session.expunge_all()
    db.session.execute(delete(Questionnaire).where(Questionnaire.id == questionnaire_id))
    _audit("questionnaire.delete", "questionnaire", questionnaire_id, details)
    db.session.commit()
    return schemas.Removal(id=questionnaire_id)


# --- Perguntas e opções ----------------------------------------------------------------


def _set_positions(items: list) -> None:
    """Numera a lista de 1 em diante. A posição é única na base de dados, por isso passa
    primeiro por posições livres."""
    free = max((item.position for item in items), default=0) + len(items)
    for index, item in enumerate(items, start=1):
        item.position = free + index
    db.session.flush()
    for index, item in enumerate(items, start=1):
        item.position = index
    db.session.flush()


def _save_options(question: Question, values: list[schemas.OptionInput]) -> None:
    """Deixa a pergunta com as opções da lista, por essa ordem."""
    current = {option.id: option for option in question.options}
    seen: set[int] = set()
    for index, value in enumerate(values):
        if value.id is None:
            continue
        if value.id not in current or value.id in seen:
            raise ApiError(
                422,
                "validation_error",
                "Uma das opções já não existe. Cancela e volta a abrir a pergunta.",
                field=f"options.{index}.id",
            )
        seen.add(value.id)
    if sum(value.is_correct for value in values) > 1:
        raise ApiError(422, "validation_error", "Só uma opção pode ser a correta.", field="options")

    db.session.execute(
        delete(AnswerOption).where(
            AnswerOption.question_id == question.id, AnswerOption.id.not_in(seen)
        )
    )
    # Há no máximo uma correta por pergunta (índice único): retira-a antes de a dar a outra.
    for option_id in seen:
        current[option_id].is_correct = False
    db.session.flush()

    last = max((option.position for option in current.values()), default=0)
    options = []
    for index, value in enumerate(values, start=1):
        option = current.get(value.id)
        if option is None:
            option = AnswerOption(question_id=question.id, position=last + index, is_correct=False)
            db.session.add(option)
            db.session.flush()
        _apply_translations(
            option.translations,
            AnswerOptionTranslation,
            {"answer_option_id": option.id},
            value.translations,
        )
        options.append(option)
    _set_positions(options)
    for option, value in zip(options, values, strict=True):
        option.is_correct = value.is_correct
    db.session.flush()


def create_question(
    questionnaire_id: int, payload: schemas.QuestionCreate
) -> schemas.Questionnaire:
    questionnaire = _lock(questionnaire_id)
    _check_questions_editable(questionnaire)
    question = Question(
        questionnaire_id=questionnaire.id,
        position=max((item.position for item in questionnaire.questions), default=0) + 1,
    )
    db.session.add(question)
    db.session.flush()
    _apply_translations(
        question.translations,
        QuestionTranslation,
        {"question_id": question.id},
        payload.translations,
    )
    _save_options(question, payload.options)
    _audit("question.create", "question", question.id, {"questionnaire_id": questionnaire.id})
    return _finish_questions(questionnaire)


def _check_texts_only(question: Question, payload: schemas.QuestionUpdate) -> None:
    """Com tentativas, só os textos mudam: a ordem, as opções e a correta ficam iguais."""
    same_position = payload.position is None or payload.position == question.position
    same_options = payload.options is None or [
        (value.id, value.is_correct) for value in payload.options
    ] == [(option.id, option.is_correct) for option in question.options]
    if not (same_position and same_options):
        raise ApiError(
            409,
            "questionnaire_has_attempts",
            "Este questionário já tem tentativas: só podes corrigir os textos. A ordem, as "
            "opções e a resposta correta não podem mudar, para os resultados continuarem "
            "comparáveis.",
        )


def update_question(question_id: int, payload: schemas.QuestionUpdate) -> schemas.Questionnaire:
    questionnaire, question = _lock_by_question(question_id)
    answered = _attempt_count(questionnaire.id) > 0
    if answered:
        _check_texts_only(question, payload)
        if payload.options is not None:
            for option, value in zip(question.options, payload.options, strict=True):
                _apply_translations(
                    option.translations,
                    AnswerOptionTranslation,
                    {"answer_option_id": option.id},
                    value.translations,
                )
        _apply_translations(
            question.translations,
            QuestionTranslation,
            {"question_id": question.id},
            payload.translations,
        )
        _audit(
            "question.text_fix",
            "question",
            question.id,
            {"questionnaire_id": questionnaire.id, "fields": sorted(payload.model_fields_set)},
        )
        return _finish_questions(questionnaire)
    _apply_translations(
        question.translations,
        QuestionTranslation,
        {"question_id": question.id},
        payload.translations,
    )
    if payload.options is not None:
        _save_options(question, payload.options)
    if payload.position is not None:
        # Muda a pergunta de lugar e renumera as outras. Depois da última, fica no fim.
        order = [item for item in questionnaire.questions if item.id != question.id]
        order.insert(min(payload.position - 1, len(order)), question)
        _set_positions(order)
    _audit(
        "question.update",
        "question",
        question.id,
        {"questionnaire_id": questionnaire.id, "fields": sorted(payload.model_fields_set)},
    )
    return _finish_questions(questionnaire)


def remove_question(question_id: int) -> schemas.Questionnaire:
    questionnaire, question = _lock_by_question(question_id)
    _check_questions_editable(questionnaire)
    remaining = [item for item in questionnaire.questions if item.id != question.id]
    db.session.execute(delete(Question).where(Question.id == question_id))
    _set_positions(remaining)
    _audit("question.delete", "question", question_id, {"questionnaire_id": questionnaire.id})
    return _finish_questions(questionnaire)


# --- Leitura pelo aluno (US_C004) -------------------------------------------------------


def questionnaire_to_answer(questionnaire_id: int) -> schemas.QuestionnaireToAnswer:
    """Questionário publicado de um recurso publicado, sem a opção correta; 404 nos outros
    casos. Se o aluno pode responder agora, diz o módulo attempts (US_C005)."""
    published = _status_ids()["published"]
    questionnaire = db.session.scalar(
        _full(
            select(Questionnaire)
            .join(TrainingResource, TrainingResource.id == Questionnaire.training_resource_id)
            .where(
                Questionnaire.id == questionnaire_id,
                Questionnaire.content_status_id == published,
                TrainingResource.content_status_id == published,
            )
        )
    )
    if questionnaire is None:
        raise _not_found()
    resource = db.session.get(TrainingResource, questionnaire.training_resource_id)
    diagnostic_id = db.session.scalar(
        select(Questionnaire.id).where(
            Questionnaire.training_resource_id == resource.id,
            Questionnaire.type == "diagnostic",
            Questionnaire.content_status_id == published,
        )
    )
    return schemas.QuestionnaireToAnswer(
        id=questionnaire.id,
        type=questionnaire.type,
        max_attempts=questionnaire.max_attempts,
        resource=schemas.ResourceSummary(
            id=resource.id,
            translations=_texts(resource.translations, schemas.ResourceName),
        ),
        diagnostic_id=diagnostic_id,
        translations=_texts(questionnaire.translations, schemas.QuestionnaireText),
        questions=[
            schemas.QuestionToAnswer(
                id=question.id,
                position=question.position,
                translations=_texts(question.translations, schemas.QuestionText),
                options=[
                    schemas.OptionToAnswer(
                        id=option.id,
                        position=option.position,
                        translations=_texts(option.translations, schemas.OptionText),
                    )
                    for option in question.options
                ],
            )
            for question in questionnaire.questions
        ],
    )
