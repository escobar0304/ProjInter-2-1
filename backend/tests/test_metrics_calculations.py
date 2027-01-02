"""Métricas de aprendizagem (US_C006): funções puras, com os casos de docs/metricas/metricas.md."""

from decimal import Decimal

import pytest

from app.metrics.calculations import (
    Observation,
    absolute_gain,
    describe,
    normalized_gain,
    summarize,
)


def d(value):
    return Decimal(str(value))


@pytest.mark.parametrize(
    ("pre", "post", "absolute", "normalized"),
    [
        # Casos da secção 5 de metricas.md.
        (40, 85, "45.00", "0.7500"),
        (80, 60, "-20.00", "-1.0000"),  # negativo: não se trunca a zero
        (100, 90, "-10.00", None),  # pré = 100: normalizado sem valor (D07)
        (100, 100, "0.00", None),
        (40, 80, "40.00", "0.6667"),
        (0, 100, "100.00", "1.0000"),
        (33.33, 66.67, "33.34", "0.5001"),
    ],
)
def test_gains(pre, post, absolute, normalized):
    assert absolute_gain(d(pre), d(post)) == Decimal(absolute)
    expected = None if normalized is None else Decimal(normalized)
    assert normalized_gain(d(pre), d(post)) == expected


@pytest.mark.parametrize(("pre", "post"), [(None, 80), (40, None), (None, None)])
def test_no_gain_without_a_complete_pair(pre, post):
    pre = None if pre is None else d(pre)
    post = None if post is None else d(post)
    assert absolute_gain(pre, post) is None
    assert normalized_gain(pre, post) is None


def test_describe_without_observations():
    summary = describe([])
    assert summary.n == 0
    assert (summary.mean, summary.median, summary.stddev) == (None, None, None)
    assert (summary.minimum, summary.maximum) == (None, None)


def test_describe_one_observation_has_no_stddev():
    summary = describe([d(50)])
    assert summary.n == 1
    assert summary.mean == summary.median == summary.minimum == summary.maximum == d("50.00")
    assert summary.stddev is None


def test_describe_uses_the_sample_stddev():
    # Média 25; soma dos quadrados dos desvios 500; 500 / (4 − 1) = 166,67; raiz = 12,91.
    summary = describe([d(10), d(20), d(30), d(40)])
    assert (summary.n, summary.mean, summary.median) == (4, d("25.00"), d("25.00"))
    assert summary.stddev == d("12.91")
    assert (summary.minimum, summary.maximum) == (d("10.00"), d("40.00"))


def test_median_of_an_odd_number_of_values():
    assert describe([d(90), d(10), d(50)]).median == d("50.00")


def _cohort():
    """Seis diagnósticos, cinco finais e cinco pares completos, um deles com pré = 100."""
    pairs = [(40, 85), (80, 60), (100, 90), (40, 80), (50, None), (60, 70)]
    return [
        Observation(user_id=user, pre=d(pre), post=None if post is None else d(post))
        for user, (pre, post) in enumerate(pairs, start=1)
    ]


def test_summarize_counts_and_values():
    summary = summarize(_cohort())
    assert (summary.enrollments, summary.users) == (6, 6)
    assert (summary.complete_pairs, summary.normalized_gains) == (5, 4)
    assert summary.suppressed is False
    assert (summary.pre.n, summary.pre.mean, summary.pre.median) == (6, d("61.67"), d("55.00"))
    assert (summary.post.n, summary.post.mean, summary.post.median) == (5, d("77.00"), d("80.00"))
    gain = summary.absolute_gain
    assert (gain.n, gain.mean, gain.median) == (5, d("13.00"), d("10.00"))
    assert (gain.minimum, gain.maximum) == (d("-20.00"), d("45.00"))
    # Média dos ganhos individuais (0,75 − 1 + 0,6667 + 0,25) / 4, sem o pré = 100.
    normalized = summary.normalized_gain
    assert (normalized.n, normalized.mean, normalized.median) == (4, d("0.1667"), d("0.4584"))


def test_an_enrollment_without_final_is_not_a_zero():
    summary = summarize([Observation(user_id=n, pre=d(50), post=None) for n in range(1, 6)])
    assert summary.complete_pairs == 0
    assert summary.absolute_gain.n == 0 and summary.absolute_gain.mean is None
    assert summary.post.n == 0


def test_small_groups_only_show_counts():
    summary = summarize(_cohort()[:4])
    assert summary.suppressed is True
    assert (summary.enrollments, summary.users, summary.complete_pairs) == (4, 4, 4)
    assert summary.pre is summary.post is summary.absolute_gain is summary.normalized_gain is None


def test_a_user_counts_once_in_the_group_size():
    # Cinco inscrições do mesmo User são 1 User: grupo demasiado pequeno (RNF45).
    summary = summarize([Observation(user_id=1, pre=d(50), post=d(60)) for _ in range(5)])
    assert (summary.enrollments, summary.users, summary.suppressed) == (5, 1, True)
