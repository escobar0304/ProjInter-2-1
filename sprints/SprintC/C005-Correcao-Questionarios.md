# C005 — Correção automática, classificação e registo dos resultados

| | |
|---|---|
| User Story | US_C005 ([issue #96](https://github.com/escobar0304/ProjInter-2-1/issues/96)) |
| Branch | `feature/C005-Correcao-Questionarios` |
| Responsável | Diogo Escobar |

## Objetivo

Corrigir no servidor as respostas de um aluno a um questionário, calcular a classificação e gravar a tentativa com as respostas (RF19, RF21). É a base:

- das páginas dos questionários (US_C004);
- das métricas e do gráfico da evolução (US_C006, US_C007);
- do badge e do certificado (US_C008);
- do histórico (US_C009) e da exportação (US_C014).

## O que foi feito

### API

O módulo novo `backend/app/attempts/` segue a organização do ADR-0007. Os endpoints ficam em `/api/v1` e pedem sessão iniciada (`401` sem sessão).

| Pedido | Resposta |
|---|---|
| `POST /questionnaires/<id>/attempts` `{attempt_number, answers: [{question_id, answer_option_id}]}` | `201` com a classificação: `score`, `correct`, `total`, `attempt_number`, `attempts_left`, `resource_completed` |
| `GET /questionnaires/<id>/attempts` | As minhas tentativas (número, classificação e data), `max_attempts`, `attempts_left` e `blocked_reason`: porque é que não posso submeter agora (`null` se posso) |

Só existem os questionários publicados de recursos publicados. Os outros dão `404`.

### Correção

A correção é a função pura `grade()`, em `app/attempts/grading.py`, sem base de dados, para a US_C012 a poder validar com casos conhecidos. Segue a definição de `docs/metricas/metricas.md`:

- Score = 100 × corretas / total de perguntas, com o mesmo peso para todas;
- arredondado a duas casas decimais, a metade para cima (16,666… fica 16,67);
- uma pergunta sem resposta conta como errada.

### Regras

| Regra | Se falhar |
|---|---|
| O aluno está inscrito no recurso | `409 not_enrolled` |
| O final só depois de uma tentativa do diagnóstico (se o recurso tiver um diagnóstico publicado) | `409 diagnostic_required` |
| O final só depois de ver o conteúdo: todos os níveis publicados a 100% ou, num recurso sem níveis, o conteúdo aberto (`content_accessed_at`) | `409 content_required` |
| No máximo `max_attempts` tentativas por questionário (D01, D04) | `409 no_attempts_left` |
| `attempt_number` é o número da tentativa seguinte. Um duplo clique ou dois separadores enviam o mesmo número duas vezes, e a segunda é recusada | `409 attempt_conflict`, campo `attempt_number` |
| Uma resposta por pergunta, para todas as perguntas, com opções da própria pergunta | `422`, com o campo em causa (ex.: `answers.2.answer_option_id`) |

Quando a submissão é recusada, nada fica gravado.

**Gravação (RNF08):** a tentativa e as respostas gravam-se numa só transação, com:

- o número da tentativa;
- a classificação;
- a data;
- o ano de escolaridade do aluno nesse momento (`school_year_id`, RF39).

**Pedidos simultâneos:**

- a inscrição fica bloqueada durante a submissão, por isso duas submissões ao mesmo tempo gravam só uma;
- o questionário fica partilhado (`FOR SHARE`), como pediu a US_C002, por isso o Manager não muda as perguntas nem a resposta correta entre a correção e a gravação.

**Estado da inscrição:**

- a primeira tentativa do diagnóstico passa a inscrição a `in_progress`;
- a primeira tentativa do final conclui o recurso (`completed`, com `completed_at`), seja qual for a classificação (glossário, Completion). As tentativas seguintes não mudam a data de conclusão.

## Testes e CI

Há 28 testes novos, e a suite do backend passa de 305 para 333:

- `tests/test_grading.py` (10): os casos conhecidos da issue (0%, 100% e parcial), o arredondamento, o peso igual das perguntas, as perguntas sem resposta e um questionário sem perguntas;
- `tests/test_attempts.py` (18):
  - sessão e inscrição;
  - questionário ou recurso em rascunho;
  - classificação e registo das respostas e do ano de escolaridade;
  - conclusão do recurso;
  - ordem do recurso, com e sem níveis, e sem diagnóstico publicado;
  - máximo de tentativas;
  - duplo clique e duas submissões ao mesmo tempo;
  - cada resposta inválida;
  - o `GET` das minhas tentativas, passo a passo;
  - tentativas de outro aluno.

O CI já existente (`ruff` e `pytest`) corre os testes novos, sem passos novos.

## Decisões

- **O resultado não diz que perguntas estavam certas.** Com tentativas por fazer, isso dava as respostas da tentativa seguinte, e o badge passava a sair na segunda tentativa. Só se mostra a classificação e o número de certas.
- **`attempt_number` no pedido** para recusar submissões repetidas. O schema não tem um identificador de submissão, e comparar as respostas não distingue um duplo clique de uma segunda tentativa com as mesmas respostas.
- **Sem diagnóstico publicado, o final pede só o conteúdo.** Um recurso pode estar publicado sem questionários (US_C001, com aviso no editor), e o aluno não deve ficar preso.
- **Um módulo novo (`attempts`)** em vez do módulo das inscrições da US_C003, para não haver conflitos com o trabalho do Pedro. As inscrições dos testes criam-se diretamente na base de dados.

## Para as US seguintes

- **US_C004 (João Crasto):**
  - a página do questionário pede `GET /questionnaires/<id>/attempts` para saber se o aluno pode responder;
  - mostra a mensagem de `blocked_reason` e envia `attempt_number = número de tentativas + 1`;
  - depois da submissão, mostra `score` e `correct`/`total`;
  - com `409 attempt_conflict`, volta a pedir as tentativas.
- **US_C008 (Pedro Vale):** a atribuição do badge e do certificado entra em `submit_attempt()`, no sítio marcado com o comentário `US_C008`, na mesma transação: na primeira tentativa do final com 85% ou mais (D04), uma só vez por inscrição.
- **US_C003 (Pedro Vale):** a inscrição tem de preencher `content_accessed_at` (recurso sem níveis) ou `level_progress` (com níveis). É o que abre o final.

## Como verificar

1. Correr os testes:

   ```bash
   cd backend && pytest tests/test_attempts.py tests/test_grading.py
   ```

2. Com a API a correr, a sessão de um aluno inscrito e o token CSRF, submeter um diagnóstico:

   ```bash
   curl -b cookies -H "X-CSRFToken: <token>" -H "Content-Type: application/json" \
     -d '{"attempt_number": 1, "answers": [{"question_id": 1, "answer_option_id": 2}]}' \
     http://localhost:5000/api/v1/questionnaires/1/attempts
   ```

## Pendente

- **Badge e certificado:** na US_C008.
- **Página para responder:** na US_C004.
