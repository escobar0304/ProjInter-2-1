# B013 — Utilizadores registados e ativos

| | |
|---|---|
| User Story | US_B013 ([issue #52](https://github.com/escobar0304/ProjInter-2-1/issues/52)) |
| Branch | `feature/B013-Stats-Utilizadores` |
| Responsável | Pedro Vale |

## Comportamento

`GET /api/v1/stats/users` exige sessão e a permissão `indicator.view` de Manager ou Administrator. Sem sessão devolve 401 e um User sem permissão recebe 403.

A resposta contém `at` (instante UTC de referência), `registered_users` e `active_users`. Conta as contas criadas até `at`. Dentro dessas contas, conta como ativo quem tem `last_login_at` entre `at − 30 dias` e `at`, com ambos os limites inclusivos. Um login vazio, antigo ou futuro fica fora da contagem de ativos.

Os contadores seguem as [definições das métricas](../../docs/metricas/metricas.md) e a [consulta SQL de referência](../../docs/metricas/consultas-metricas.sql). A atividade é definida pelo login recente. A contagem de registos inclui os vários estados de conta e Roles.

## Verificação

- Em `backend/`, executar `ruff check .`, `ruff format --check .` e `pytest` com uma base PostgreSQL descartável em `TEST_DATABASE_URL`.
- `tests/test_stats_users.py` verifica os limites de 30 dias, a data de criação, logins vazios e futuros, e a autorização dos endpoints.
- Comparar os totais com a contagem manual dos dados de exemplo da US_B016 usando o mesmo instante `at`.
