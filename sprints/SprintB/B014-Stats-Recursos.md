# B014 — Recursos publicados e inscrições

| | |
|---|---|
| User Story | US_B014 ([issue #53](https://github.com/escobar0304/ProjInter-2-1/issues/53)) |
| Branch | `feature/B014-Stats-Recursos` |
| Responsável | Pedro Vale |

## Comportamento

`GET /api/v1/stats/resources` exige sessão e a permissão `indicator.view`, atribuída a Manager e Administrator. Sem sessão devolve 401 e sem permissão devolve 403.

A resposta contém `at` (instante UTC de referência), `published_resources` e `enrollments`. Conta recursos no estado atual `published` criados até esse instante e inscrições efetuadas até esse instante, incluindo inscrições de recursos entretanto arquivados. Uma base sem resultados devolve contadores a zero.

As consultas SQLAlchemy usam contagens independentes para evitar a multiplicação de linhas. Seguem as [definições das métricas](../../docs/metricas/metricas.md) e a [consulta SQL de referência](../../docs/metricas/consultas-metricas.sql).

## Verificação

- Em `backend/`, executar `ruff check .`, `ruff format --check .` e `pytest`, com as dependências de `requirements-dev.txt`.
- Usar uma base de dados de teste descartável em `TEST_DATABASE_URL`, porque os testes recriam o schema.
- `tests/test_stats_resources.py` verifica os dois perfis autorizados, a ausência de sessão, a recusa de um User, os estados de publicação e a exclusão de datas futuras.
- Comparar os contadores com as consultas de referência após carregar os dados de exemplo da US_B016.
