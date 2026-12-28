"""Correção de uma tentativa: uma função pura, sem base de dados.

Definição em docs/metricas/metricas.md: Score = 100 × corretas / total de perguntas,
com o mesmo peso para todas as perguntas, arredondado a duas casas decimais.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

HUNDREDTH = Decimal("0.01")


@dataclass(frozen=True)
class Grade:
    correct: int
    total: int
    score: Decimal


def grade(correct_options: Mapping[int, int | None], answers: Mapping[int, int]) -> Grade:
    """Corrige as respostas.

    correct_options: a opção correta de cada pergunta ({question_id: answer_option_id}).
    answers: a opção escolhida em cada pergunta ({question_id: answer_option_id}).

    Uma pergunta sem resposta conta como errada. Uma resposta a uma pergunta que não é
    do questionário é ignorada (o serviço recusa-as antes de chegar aqui).
    """
    total = len(correct_options)
    if total == 0:
        raise ValueError("Um questionário sem perguntas não se corrige.")
    correct = sum(
        1
        for question_id, option_id in correct_options.items()
        if answers.get(question_id) == option_id
    )
    score = (Decimal(100) * correct / total).quantize(HUNDREDTH, rounding=ROUND_HALF_UP)
    return Grade(correct=correct, total=total, score=score)
