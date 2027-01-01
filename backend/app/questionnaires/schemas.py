"""Pedidos e respostas do módulo questionnaires (pydantic).

Os textos seguem o módulo content: vêm por idioma, em "translations", com o português
obrigatório e o inglês opcional. Num PATCH, só os campos enviados mudam. Uma tradução
enviada substitui a desse idioma por inteiro, e null remove-a (o português não se remove).
"""

from typing import Literal

from pydantic import BaseModel, Field

from app.content.schemas import LanguageCode, StatusCode, _optional_text, _text, _Translations

QuestionnaireType = Literal["diagnostic", "final"]

MAX_OPTIONS = 10


# --- Textos ---------------------------------------------------------------------------


class QuestionnaireText(BaseModel):
    title: _text(150)
    description: _optional_text() = None


class QuestionText(BaseModel):
    statement: _text(1000)


class OptionText(BaseModel):
    text: _text(500)


# --- Pedidos --------------------------------------------------------------------------


class QuestionnaireCreate(_Translations):
    type: QuestionnaireType
    status: StatusCode = "draft"
    max_attempts: int = Field(default=2, ge=1, le=10)  # D01, D04
    translations: dict[LanguageCode, QuestionnaireText]


class QuestionnaireUpdate(_Translations):
    status: StatusCode | None = None
    max_attempts: int | None = Field(default=None, ge=1, le=10)
    translations: dict[LanguageCode, QuestionnaireText | None] | None = None


class OptionInput(_Translations):
    """Uma opção da pergunta. Com id, altera a opção existente; sem id, cria-a."""

    id: int | None = None
    is_correct: bool = False
    translations: dict[LanguageCode, OptionText | None]


class QuestionCreate(_Translations):
    translations: dict[LanguageCode, QuestionText]
    options: list[OptionInput] = Field(default=[], max_length=MAX_OPTIONS)


class QuestionUpdate(_Translations):
    """A lista de opções, se vier, substitui a atual: a ordem é a da lista e as opções que
    não vierem são apagadas."""

    position: int | None = Field(default=None, ge=1)
    translations: dict[LanguageCode, QuestionText | None] | None = None
    options: list[OptionInput] | None = Field(default=None, max_length=MAX_OPTIONS)


# --- Respostas ------------------------------------------------------------------------


class Option(BaseModel):
    id: int
    position: int
    is_correct: bool
    translations: dict[LanguageCode, OptionText]


class Question(BaseModel):
    id: int
    position: int
    translations: dict[LanguageCode, QuestionText]
    options: list[Option]


class PublishIssue(BaseModel):
    """O que falta para o questionário poder ser publicado (e em que pergunta)."""

    code: Literal["no_questions", "too_few_options", "no_correct_option"]
    message: str
    field: str
    question_id: int | None


class Questionnaire(BaseModel):
    id: int
    training_resource_id: int
    type: QuestionnaireType
    status: StatusCode
    max_attempts: int
    translations: dict[LanguageCode, QuestionnaireText]
    questions: list[Question]
    attempt_count: int
    publish_issues: list[PublishIssue]


class Removal(BaseModel):
    id: int
    result: Literal["deleted"] = "deleted"


# --- Leitura pelo aluno (US_C004) -------------------------------------------------------
#
# Modelos próprios, em vez dos do backoffice com um campo a menos: assim, um campo novo no
# backoffice não chega ao aluno por engano. Nenhum diz qual é a opção correta (T27 do STRIDE).


class ResourceName(BaseModel):
    name: str


class ResourceSummary(BaseModel):
    id: int
    translations: dict[LanguageCode, ResourceName]


class OptionToAnswer(BaseModel):
    id: int
    position: int
    translations: dict[LanguageCode, OptionText]


class QuestionToAnswer(BaseModel):
    id: int
    position: int
    translations: dict[LanguageCode, QuestionText]
    options: list[OptionToAnswer]


class QuestionnaireToAnswer(BaseModel):
    id: int
    type: QuestionnaireType
    max_attempts: int
    resource: ResourceSummary
    # Diagnóstico publicado do mesmo recurso, para a página do final poder ligar a ele.
    diagnostic_id: int | None
    translations: dict[LanguageCode, QuestionnaireText]
    questions: list[QuestionToAnswer]
