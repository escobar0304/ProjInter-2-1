# B010 — API: registo de utilizadores

| | |
|---|---|
| User Story | US_B010 ([issue #49](https://github.com/escobar0304/ProjInter-2-1/issues/49)) |
| Branch | `feature/B010-API-Registo` |
| Responsável | João Crasto |

## Objetivo

Criar contas novas de forma segura, com a validação dos dados e o pedido de consentimento parental para os menores (UC01 a UC04), segundo o [fluxograma do registo](../../docs/bpmn/registo-utilizador.md). A página de registo (US_B005) passa a usar a API em vez do serviço simulado.

## O que foi feito

Endpoints em `backend/app/auth/`, com o contrato que o frontend já usava (`registerRequestSchema` e `registerResponseSchema` em `src/lib/auth.ts`):

| Pedido | Resposta |
|---|---|
| `POST /api/v1/auth/register` com `name`, `email`, `password`, `birth_date` (AAAA-MM-DD), `school_year` (7 a 12), `gender` (ou `null`), `preferred_language` (`pt` ou `en`), `guardian_email` (ou `null`) e `privacy_accepted` (`true`) | `201` com `{email, account_status: "pending_verification", is_minor, guardian_email}` |
| `POST /api/v1/auth/verify-email` com `token` | `200` com `{account_status}`: `active`, ou `pending_consent` para um menor sem o consentimento aceite |

Erros, no formato comum (código, mensagem e campo):

| Situação | Estado | Código | Campo |
|---|---|---|---|
| Campo em falta ou inválido: nome vazio, email inválido, palavra-passe fraca, data no futuro ou antes de 1900, ano fora de 7 a 12, política não aceite | 422 | `validation_error` | o campo em causa |
| Menor sem o email do encarregado de educação | 422 | `guardian_email_required` | `guardian_email` |
| Email do encarregado de educação igual ao do menor (P7) | 422 | `validation_error` | `guardian_email` |
| Email já registado, escrito com maiúsculas ou minúsculas | 409 | `email_in_use` | `email` |
| Link de verificação inventado, já usado ou expirado | 400 | `invalid_token` | — |

Registo:

- **Validações iguais às do formulário:** palavra-passe de 8 a 128 caracteres, com pelo menos uma letra e um número; email em minúsculas, sem espaços e com a mesma expressão do `z.email()` do frontend. Os campos a mais no pedido são ignorados (RNF37), por isso o Role e o estado da conta não vêm do pedido.
- **Menor** é quem tem menos de 18 anos no dia do registo (D02). Para um adulto, o `guardian_email` é ignorado e a resposta devolve `null`.
- **Conta criada numa só transação:**
  - o User fica em `pending_verification`, com o Role `registered_user` e a palavra-passe só em hash Argon2id (RNF23);
  - `privacy_accepted_at` e `privacy_policy_id` guardam a data e a versão aceite da política de privacidade, no idioma escolhido, ou em português se não houver tradução (RNF22, RNF35);
  - o token de verificação vale 24 horas (P1) e na base de dados fica só o hash, em `user_tokens`;
  - para um menor, cria também o pedido em `parental_consents`, `pending`, com o texto do consentimento em vigor e válido 7 dias.
- **Emails simulados** (`app/email.py`): enquanto não houver Email Service (Sprint C), o email de confirmação e o pedido ao encarregado de educação são escritos no log da API, com o destinatário, o assunto e o link (`/verificar-email?token=...` e `/consentimento?token=...`). A palavra-passe nunca vai para o log.

Verificação do email:

- o link serve uma só vez, dentro do prazo, e só para uma conta em `pending_verification`;
- grava `email_verified_at` no User, `used_at` no token e a data da mudança de estado (`status_changed_at`);
- um adulto fica `active` e já pode iniciar sessão. Um menor fica `pending_consent` até o encarregado de educação aceitar, ou `active` se este já tiver aceitado.

Também 38 testes novos em `backend/tests/test_auth_register.py`.

## Frontend: página de verificação do email (fim do fluxo da US_B005)

O link do email de confirmação abre `/verificar-email?token=...`. A página (`src/app/verificar-email/page.tsx` e `src/components/auth/verify-email.tsx`) é o último passo do fluxo da [página de registo](B005-Pagina-Registo.md) e não aparece na navegação.

- Pede a verificação à API uma só vez, ao abrir. O token só pode ser usado uma vez, por isso uma `ref` impede que o React StrictMode envie o pedido duas vezes em desenvolvimento.
- Mostra o estado do pedido e o resultado:

| Resposta | Mensagem |
|---|---|
| A aguardar a API | «A confirmar o teu email…» |
| `active` | «Email confirmado. Já podes entrar.», com o botão «Entrar» |
| `pending_consent` | «Email confirmado. Falta a autorização do teu encarregado de educação: enviámos-lhe um pedido por email.» |
| `invalid_token`, ou endereço sem token | «O link não é válido ou já expirou.», com a ligação para criar conta |
| Sem ligação à API | «Verifica a ligação à internet e tenta novamente.», com o botão «Tentar novamente» |

- O resultado fica numa região `role="status"`, anunciada pelos leitores de ecrã, e o foco passa para o título.
- O link costuma abrir-se num browser que ainda não falou com a API e não tem o cookie CSRF. Nesse caso, `verifyEmail` (em `src/lib/auth.ts`) faz primeiro um pedido GET, que cria o cookie, e só depois o POST.
- Em desenvolvimento, o serviço simulado responde conforme o token: `token-invalido`, `token-menor` ou qualquer outro (ver `src/mocks/auth/README.md`).

## Decisões

- **Email validado com a expressão do zod, e não com o `EmailStr` do pydantic.** O `EmailStr` recusa domínios reservados, como os `@exemplo.invalid` dos dados de exemplo, que o formulário aceita. Assim o frontend e a API aceitam os mesmos emails.
- **As regras que dependem de vários campos ficam no serviço.** O pydantic valida cada campo; a idade, o email do encarregado de educação e o email repetido são verificados em `services.py`, pela ordem do fluxograma: primeiro os dados, depois o email repetido.
- **Na verificação, um menor é quem tem um pedido de consentimento.** A idade conta à data do registo (D02), por isso não se calcula de novo: um menor que faça 18 anos antes de verificar o email continua a precisar do consentimento.
- **Dois registos com o mesmo email ao mesmo tempo** dão `409 email_in_use` ao segundo, pela restrição `UNIQUE` da tabela `users`.
- **Os emails só são enviados depois de a conta ficar gravada**, para não haver emails de contas que não chegaram a ser criadas.

## Como verificar

- Na pasta `backend/`: `pytest` passa; `ruff check .` e `ruff format --check .` não dão erros.
- Com o Docker (`docker compose up --build`), em <http://localhost:8080/registo>:
  - criar uma conta de adulto e outra de menor (com o email do encarregado de educação);
  - em `docker compose logs api`, aparecem os emails simulados com os links;
  - abrir o link do adulto em `http://localhost:8080/verificar-email?token=...`: aparece «Email confirmado» e a conta entra em <http://localhost:8080/entrar>;
  - abrir o link do menor: aparece que falta a autorização do encarregado de educação; abrir de novo um dos links: aparece que o link não é válido.
- Na pasta `frontend/`: `npm run lint`, `npm run typecheck`, `npm run format:check` e `npm run build` passam sem erros. Com `npm run dev`, `/verificar-email?token=x`, `?token=token-menor` e `?token=token-invalido` mostram os três resultados.

## Pendente

- Decisão do encarregado de educação (UC05): aceitar ou recusar o pedido pelo link `/consentimento`.
- Email Service real (RNF26), na Sprint C, com os textos no idioma do User, o endereço completo nos links, as novas tentativas de envio (P6) e o reenvio dos links (E4, E7).
