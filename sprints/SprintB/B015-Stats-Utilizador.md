# B015 — Recursos concluídos por utilizador

| | |
|---|---|
| User Story | US_B015 ([issue #54](https://github.com/escobar0304/ProjInter-2-1/issues/54)) |
| Branch | `feature/B015-Stats-Utilizador` |
| Responsável | Pedro Vale |

## Comportamento

`GET /api/v1/users/me/stats` devolve as conclusões do User da sessão. `GET /api/v1/users/{id}/stats` exige a permissão `indicator.view` de Manager ou Administrator.

A resposta contém `at` (instante UTC de referência), `user_id` e `completed_resources`. Conta inscrições desse utilizador com `enrolled_at <= at` e `completed_at <= at`. O Score e a atribuição de prémios são independentes da conclusão, conforme as [definições das métricas](../../docs/metricas/metricas.md).

Sem sessão, ambas as rotas devolvem 401. Um User que tenta consultar a rota por identificador recebe 403. Para uma consulta autorizada, um utilizador inexistente recebe 404 e uma conta sem conclusões recebe zero.

## Verificação

- Em `backend/`, executar `ruff check .`, `ruff format --check .` e `pytest` com uma base PostgreSQL descartável em `TEST_DATABASE_URL`.
- `tests/test_users_stats.py` verifica o isolamento entre contas, os dois perfis autorizados, a ausência de sessão e as conclusões com data passada, futura ou vazia.
- Comparar `completed_resources` com `COUNT(*)` em `enrollments` para o mesmo `user_id` e as mesmas datas de referência, após carregar os dados da US_B016.
