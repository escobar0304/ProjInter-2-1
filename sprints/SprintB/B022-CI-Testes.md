# B022 — CI do backend e do frontend

| | |
|---|---|
| User Story | US_B022 ([issue #61](https://github.com/escobar0304/ProjInter-2-1/issues/61)), extra |
| Branch | `feature/B022-CI-Testes` |
| Responsável | Diogo Escobar |

## Objetivo

Verificar automaticamente o código do backend e do frontend em cada Pull Request (lint, testes e build), para que um PR não estrague o que já funciona. Continua a US_A012, que só validava a documentação e a base de dados.

## O que foi feito

No workflow [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml), três jobs novos:

- **Detetar alterações no código:** compara o Pull Request com o `main` e indica se mudou o backend (`backend/`, o `schema.sql` ou o workflow) e o frontend (`frontend/` ou o workflow). Fora de um Pull Request, indica as duas.
- **Backend (lint e testes):** instala as dependências de `requirements-dev.txt`, corre `ruff check`, `ruff format --check` e o `pytest`, contra um PostgreSQL 18 descartável. Os testes criam a base de dados a partir do `schema.sql`.
- **Frontend (lint, tipos e build):** `npm ci`, ESLint, TypeScript, Prettier e o build do Next.js, com a cache do npm.

O README tem a tabela dos jobs atualizada.

## Decisões

- **Só corre o que mudou.** Um PR de documentação não espera pelos testes do backend nem pelo build do frontend. No `main` corre sempre tudo. Um job ignorado conta como aprovado nos *status checks* obrigatórios.
- **Sem actions novas.** A deteção de alterações usa `git diff`, e o Python é o do runner, como no job dos dados sintéticos. Só se usam as actions já fixadas por SHA (`checkout` e `setup-node`), por isso não há código externo novo no CI.
- **O backend é testado contra o schema real.** Uma alteração ao `schema.sql` corre também os testes do backend, que confirmam que os modelos continuam a coincidir com o schema.
- **Permissões mínimas** (`contents: read`) e credenciais descartáveis, como no resto do workflow.

## Como verificar

- O workflow passa no `actionlint` sem erros.
- Neste Pull Request, os dois jobs novos correm (o workflow mudou) e passam.
- Num Pull Request que só mude documentação, os jobs do backend e do frontend aparecem como ignorados.
- Um teste a falhar ou um erro de lint deixa o PR vermelho.

## Pendente

- No ruleset do `main`, ativar *Require status checks to pass* com todos os jobs do CI. Fica a cargo do Diogo, nas definições do GitHub.
