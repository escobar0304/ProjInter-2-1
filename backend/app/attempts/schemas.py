"""Formato dos pedidos e das respostas do módulo attempts."""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

QuestionnaireType = Literal["diagnostic", "final"]
BlockedReason = Literal[
    "not_enrolled", "diagnostic_required", "content_required", "no_attempts_left"
]


class AnswerInput(BaseModel):
    question_id: int
    answer_option_id: int


class AttemptCreate(BaseModel):
    """attempt_number é o número da tentativa que o aluno julga estar a submeter (1, 2, ...).
    Se outra submissão já o usou (duplo clique, dois separadores), a API recusa sem gravar."""

    attempt_number: int = Field(ge=1, le=100)
    answers: list[AnswerInput] = Field(max_length=200)


class AttemptSummary(BaseModel):
    attempt_number: int
    score: Decimal
    submitted_at: datetime


class AttemptResult(AttemptSummary):
    """Resultado de uma submissão. Não diz que perguntas estavam certas: com tentativas por
    fazer, isso dava as respostas da tentativa seguinte."""

    id: int
    questionnaire_id: int
    type: QuestionnaireType
    correct: int
    total: int
    attempts_left: int
    resource_completed: bool


class MyAttempts(BaseModel):
    questionnaire_id: int
    type: QuestionnaireType
    max_attempts: int
    attempts: list[AttemptSummary]
    attempts_left: int
    # Porque é que não pode submeter agora (None: pode).
    blocked_reason: BlockedReason | None
