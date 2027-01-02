"""Cálculo das métricas de aprendizagem: funções puras, sem base de dados.

Convenções de docs/metricas/metricas.md:
- pré e pós são as classificações da primeira tentativa do diagnóstico e do final;
- o ganho só existe com os dois (par completo); uma inscrição sem final não conta como zero;
- ganho absoluto = pós − pré, em pontos percentuais;
- ganho normalizado = (pós − pré) / (100 − pré), sem valor com pré = 100 (D07);
- a média do ganho normalizado é a média dos ganhos individuais;
- média, mediana, mínimo e máximo sem valor com n = 0; desvio-padrão amostral (n − 1),
  sem valor com n < 2.
"""

import statistics
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

HUNDRED = Decimal(100)
# Classificações e ganhos absolutos com duas casas (como attempts.score); o ganho
# normalizado é adimensional e fica com quatro (0,6667 em vez de 0,67).
SCORE_PLACES = Decimal("0.01")
RATIO_PLACES = Decimal("0.0001")
# Grupos com menos Users não mostram valores (RNF45).
MIN_GROUP_USERS = 5


def _round(value: Decimal, places: Decimal) -> Decimal:
    return value.quantize(places, rounding=ROUND_HALF_UP)


def absolute_gain(pre: Decimal | None, post: Decimal | None) -> Decimal | None:
    """Pós − pré, em pontos percentuais; sem valor se faltar um dos dois."""
    if pre is None or post is None:
        return None
    return _round(post - pre, SCORE_PLACES)


def normalized_gain(pre: Decimal | None, post: Decimal | None) -> Decimal | None:
    """(pós − pré) / (100 − pré). Pode ser negativo; sem valor com pré = 100 (D07)."""
    if pre is None or post is None or pre == HUNDRED:
        return None
    return _round((post - pre) / (HUNDRED - pre), RATIO_PLACES)


@dataclass(frozen=True)
class Summary:
    n: int
    mean: Decimal | None
    median: Decimal | None
    stddev: Decimal | None
    minimum: Decimal | None
    maximum: Decimal | None


def describe(values: Iterable[Decimal], places: Decimal = SCORE_PLACES) -> Summary:
    """Estatísticas descritivas, sempre com o n."""
    data: Sequence[Decimal] = list(values)
    n = len(data)
    if n == 0:
        return Summary(n=0, mean=None, median=None, stddev=None, minimum=None, maximum=None)
    return Summary(
        n=n,
        mean=_round(sum(data, Decimal(0)) / n, places),
        median=_round(statistics.median(data), places),
        stddev=_round(statistics.stdev(data), places) if n >= 2 else None,
        minimum=_round(min(data), places),
        maximum=_round(max(data), places),
    )


@dataclass(frozen=True)
class Observation:
    """Uma inscrição: o User e as classificações das primeiras tentativas (ou None)."""

    user_id: int
    pre: Decimal | None
    post: Decimal | None


@dataclass(frozen=True)
class GroupSummary:
    enrollments: int
    users: int
    complete_pairs: int
    normalized_gains: int
    suppressed: bool
    pre: Summary | None
    post: Summary | None
    absolute_gain: Summary | None
    normalized_gain: Summary | None


def summarize(
    observations: Iterable[Observation], min_users: int = MIN_GROUP_USERS
) -> GroupSummary:
    """Resumo de um grupo de inscrições (recurso, área de saúde ou ano de escolaridade).

    O pré descreve todos os diagnósticos, mesmo sem final, e o pós todos os finais; os ganhos
    só os pares completos. Cada inscrição tem o mesmo peso. Com menos de `min_users` Users,
    os valores não se mostram (RNF45), só as contagens.
    """
    rows = list(observations)
    pairs = [row for row in rows if row.pre is not None and row.post is not None]
    absolute = [absolute_gain(row.pre, row.post) for row in pairs]
    normalized = [
        gain for gain in (normalized_gain(row.pre, row.post) for row in pairs) if gain is not None
    ]
    users = len({row.user_id for row in rows})
    suppressed = users < min_users
    return GroupSummary(
        enrollments=len(rows),
        users=users,
        complete_pairs=len(pairs),
        normalized_gains=len(normalized),
        suppressed=suppressed,
        pre=None if suppressed else describe(row.pre for row in rows if row.pre is not None),
        post=None if suppressed else describe(row.post for row in rows if row.post is not None),
        absolute_gain=None if suppressed else describe(g for g in absolute if g is not None),
        normalized_gain=None if suppressed else describe(normalized, RATIO_PLACES),
    )
