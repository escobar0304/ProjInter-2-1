# C019 — Eliminação dos dados do menor e tarefas diárias

| | |
|---|---|
| User Story | US_C019 ([issue #110](https://github.com/escobar0304/ProjInter-2-1/issues/110)), pendentes da US |
| Requisitos | RF49, RNF43, D12 |
| Branch | `feature/C019-Eliminacao-Dados` |
| Responsável | Diogo Escobar |

## Objetivo

Fechar dois pendentes da US_C019:

- **RF49:** quando o encarregado retira a autorização, os dados do menor são eliminados ao fim de 30 dias, se não houver uma nova autorização. Pelo link de revogação, o encarregado pode pedir a eliminação imediata.
- **RNF43:** as regras com prazo correm todos os dias, sem ninguém as lançar. A maioridade (D12) já tinha o comando `flask auth maioridade`, mas não estava agendado.

## O que foi feito

### Eliminação ao fim de 30 dias

O comando novo `flask --app wsgi auth eliminar-dados` elimina a conta de um menor quando o último pedido de consentimento cumpre estas condições:

- está **revogado** há mais de 30 dias e a conta continua suspensa;
- ou está **recusado** há mais de 30 dias e a conta continua desativada. É a mesma regra para a recusa (P4 em [`consentimento-direitos.md`](../../docs/seguranca/consentimento-direitos.md#4-estados-e-consequências)).

A conta não é eliminada se houver um pedido novo, pendente ou aceite (por exemplo, reenviado pelo Administrador na US_C011), nem se o Administrador já tiver mudado o estado da conta.

Eliminar o User apaga em cascata, na base de dados:

- os pedidos de consentimento e os tokens;
- as inscrições, as tentativas, os badges e os certificados.

Fica só um registo `consent.erase` em `audit_events`, com o id do User e sem dados pessoais (RNF34). O ator é `system` (prazo) ou `guardian` (pedido do encarregado).

### Eliminação imediata pelo encarregado

- `POST /api/v1/auth/consent/erase {token}` usa o token do link de revogação e responde `204`.
- Só funciona depois de retirar a autorização; antes disso dá `409 consent_not_revoked`. Depois de o aluno fazer 18 anos, dá `409 user_is_adult`, porque o encarregado deixa de ter papel na conta (D12).
- Depois da eliminação, o link deixa de existir (`400 invalid_token`).
- As respostas da consulta dos links (`lookup`) têm o campo novo `erase_at`: a data em que os dados vão ser eliminados, ou `null`.

Na página `/consentimento/revogar`, depois de retirar a autorização, o encarregado vê:

- a data da eliminação;
- o botão «Eliminar os dados agora», com confirmação. Os textos estão em português e em inglês.

### Tarefas diárias no Docker Compose

O serviço novo `tasks` usa a mesma imagem e as mesmas variáveis da API (âncora `&api-environment`). Ao arrancar, e depois a cada 24 horas, corre:

1. `flask auth maioridade` (D12);
2. `flask auth eliminar-dados` (RF49).

O healthcheck da imagem é o da API, por isso está desligado neste serviço.

## Testes e CI

- `backend/tests/test_auth_consent.py` tem mais 8 testes (22 no total):
  - eliminação aos 30 dias e não aos 29, depois de revogar e depois de recusar;
  - o registo de auditoria sem dados pessoais;
  - sem eliminação com um pedido novo, com a conta reativada, nem com a autorização aceite;
  - eliminação imediata só depois de revogar e só antes dos 18 anos;
  - o link do pedido não elimina;
  - o comando diário.
- No CI, o job «Docker Compose» tem um passo novo, «Tarefas diárias (RNF43)», que confirma que o serviço `tasks` correu os dois comandos.
- No browser (Chromium), com a API e o frontend locais, fiz o fluxo completo:
  1. registo de um menor e autorização do encarregado;
  2. retirar a autorização, com a data da eliminação no ecrã;
  3. «Eliminar os dados agora»: a conta deixa de existir, o login falha e o link passa a «Link inválido»;
  4. sem erros na consola, além das respostas `401` e `400` esperadas.

## Decisões

- **O prazo conta a partir da revogação ou da recusa**, e não da última atividade do aluno. É o que dizem o RF49 e a tabela de estados.
- **O prazo aplica-se mesmo que o aluno faça 18 anos durante os 30 dias.** A conta foi suspensa quando era menor. Para a manter, o Administrador reativa-a, e assim deixa de ser eliminada.
- **A eliminação é da conta inteira**, como no direito ao apagamento (artigo 17.º do RGPD). Os indicadores agregados já calculados não mudam, mas as tentativas deixam de contar nos cálculos seguintes.
- **Um serviço com um ciclo `sleep`** em vez de `cron` no contentor: não precisa de outra imagem nem de privilégios de root, e corre logo ao arrancar.

## Como verificar

1. Correr os testes:

   ```bash
   cd backend && pytest tests/test_auth_consent.py
   ```

2. Com o Docker Compose a correr, ver as tarefas diárias:

   ```bash
   docker compose logs tasks
   ```

3. Num menor com a autorização aceite, abrir o link de revogação do email no Mailpit (<http://localhost:8025>) e retirar a autorização. A página mostra a data da eliminação e o botão «Eliminar os dados agora».

## Pendente

- **Pedido expirado (P5):** sem resposta e sem reenvio, os dados ficam. O reenvio pelo aluno ainda não existe, por isso a regra dos 30 dias para um pedido expirado fica para quando existir.
- **Ficheiros:** ainda não há ficheiros por utilizador (fotografia, certificados em PDF: RNF38). Quando houver, a eliminação tem de os apagar também.
