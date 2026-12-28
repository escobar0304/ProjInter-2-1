"""Correção de uma tentativa (US_C005): a função pura grade(), com casos conhecidos."""

from decimal import Decimal

import pytest

from app.attempts.grading import grade

# Três perguntas: a correta é a opção 11, 21 e 31.
CORRECT = {1: 11, 2: 21, 3: 31}


@pytest.mark.parametrize(
    ("answers", "correct", "score"),
    [
        ({1: 12, 2: 22, 3: 32}, 0, "0.00"),
        ({1: 11, 2: 21, 3: 31}, 3, "100.00"),
        ({1: 11, 2: 22, 3: 32}, 1, "33.33"),
        ({1: 11, 2: 21, 3: 32}, 2, "66.67"),
    ],
)
def test_known_cases(answers, correct, score):
    result = grade(CORRECT, answers)
    assert result.correct == correct
    assert result.total == 3
    assert result.score == Decimal(score)


def test_score_is_rounded_half_up_to_two_places():
    eight = {n: n for n in range(1, 9)}
    one_right = {1: 1} | {n: 0 for n in range(2, 9)}
    assert grade(eight, one_right).score == Decimal("12.50")
    six = {n: n for n in range(1, 7)}
    assert grade(six, {1: 1}).score == Decimal("16.67")  # 16,666… arredonda para cima
    assert grade(six, {1: 1, 2: 2, 3: 3, 4: 4, 5: 5}).score == Decimal("83.33")


def test_every_question_weighs_the_same():
    assert grade({1: 1, 2: 2}, {1: 1}).score == Decimal("50.00")


def test_unanswered_question_counts_as_wrong():
    assert grade(CORRECT, {1: 11}).correct == 1


def test_question_without_correct_option_is_never_right():
    assert grade({1: None, 2: 21}, {1: 11, 2: 21}).score == Decimal("50.00")


def test_answers_to_other_questions_are_ignored():
    assert grade(CORRECT, {1: 11, 99: 991}).correct == 1


def test_questionnaire_without_questions_is_an_error():
    with pytest.raises(ValueError):
        grade({}, {})
