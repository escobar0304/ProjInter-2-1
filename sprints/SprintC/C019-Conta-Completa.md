# C019 — Conta completa: consentimento parental, recuperação da palavra-passe e interface PT/EN

| | |
|---|---|
| User Story | US_C019, extra ([issue #110](https://github.com/escobar0304/ProjInter-2-1/issues/110)) |
| Branches | `feature/C019-Interface-PT-EN`, `feature/C019-Consentimento-Parental` e `feature/C019-Recuperacao-Palavra-Passe` |
| Responsável | Diogo Escobar |

## Objetivo

Fechar o ciclo da conta, que na Sprint B ficou a meio:

- toda a interface funciona em português e em inglês (RF31, RNF05);
- o encarregado de educação recebe um email real e aceita ou recusa o pedido (UC05), e pode retirar a autorização mais tarde (UC06; RF04, RF45);
- quem se esquece da palavra-passe pede um link por email (UC08, RF06).

A US é entregue em três Pull Requests, um por funcionalidade, que entram no `main` por esta ordem (cada um parte do anterior):

1. interface em português e inglês;
2. consentimento parental, com o envio de emails;
3. recuperação da palavra-passe.

## 1. Interface em português e inglês

- **Seletor PT/EN no cabeçalho**, também no telemóvel.
- **Idioma:** com sessão, o idioma é o do perfil, e mudar no seletor grava-o no perfil. Sem sessão, vale o escolhido neste browser ou, se nunca foi escolhido, o idioma do browser. Mudar o idioma no perfil muda logo a interface.
- **Tudo traduzido:** as páginas públicas, o registo e o login, o perfil, o backoffice, os títulos dos separadores, as mensagens de validação e as mensagens de erro da API.
- **Datas** no formato do idioma.
- **Conteúdos:** as áreas de saúde pedem-se com `?lang=` no idioma da interface (pendente da US_C001).

As traduções estão em `frontend/src/lib/i18n/en.ts`. O português é o texto de origem, escrito no próprio componente com `t("…")`. O `t()` só aceita frases que existam no ficheiro inglês: **uma frase sem tradução faz falhar o `npm run typecheck`**, e portanto o CI. As regras ficaram no `frontend/README.md`.

Não há alterações ao backend: o idioma do perfil (`preferred_language`) já existia (US_B008).

**Verificação no browser** (Playwright, com a API e os dados de exemplo, num browser em inglês):

- a interface abre em inglês; o seletor muda para português e a escolha fica guardada;
- com sessão, mudar para EN grava o perfil, e o idioma do perfil vence o do browser;
- mudar o idioma no perfil muda a interface;
- uma mensagem de erro da API (login errado) aparece em inglês;
- o backoffice e as áreas de saúde em inglês;
- no telemóvel (375 px), sem scroll horizontal.

## 2. Consentimento parental

### Emails

`backend/app/email.py` envia os emails por SMTP quando há `SMTP_HOST` e, sem ele, escreve-os no log (como nos testes). Uma falha no envio fica no log e não faz falhar o pedido.

- No Docker Compose, os emails vão para o **Mailpit**, um servidor SMTP de testes que os mostra em <http://localhost:8025>. Nenhum email sai para a internet.
- Para enviar a sério (por exemplo, numa demonstração com o Gmail), basta definir `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD` e `MAIL_FROM` no `.env` (ver `.env.example`). As credenciais ficam só no `.env`, que não entra no repositório.
- `PUBLIC_URL` é o endereço do frontend usado nos links dos emails.
- Os textos estão em `backend/app/auth/emails.py`, em português e em inglês. Cada email sai no idioma preferido do aluno.

### Pedido e decisão

Os links levam um token de uso único; a base de dados guarda só o hash (como na verificação do email). O encarregado de educação não tem conta (D11).

| Pedido (`/api/v1/auth`) | Resposta |
|---|---|
| `POST /consent/lookup` `{token}` | O pedido: estado, nome do aluno, prazos e texto legal |
| `POST /consent/decide` `{token, decision}` | `accept` ativa a conta e envia ao encarregado o link para retirar a autorização; `refuse` desativa a conta |
| `POST /consent/revocation/lookup` `{token}` | A autorização que se pode retirar |
| `POST /consent/revoke` `{token}` | Retira a autorização e suspende a conta; avisa o aluno por email |

Erros: `400 invalid_token`, `409 consent_already_decided` (a decisão só se toma uma vez), `410 consent_expired` (passaram os 7 dias), `409 consent_not_active` e `409 user_is_adult`. Cada decisão fica no registo de auditoria, com o encarregado como autor.

| Página | O que faz |
|---|---|
| `/consentimento?token=` | O encarregado lê o pedido e o texto legal e aceita ou recusa. Recusar pede confirmação. Depois de respondido, o mesmo link mostra o resultado. |
| `/consentimento/revogar?token=` | Retirar a autorização, com confirmação |

O código do frontend está em `components/account/`, `hooks/use-account.ts` e `lib/account.ts`. Como os links abrem num browser que pode nunca ter falado com a API, cada pedido garante primeiro o cookie CSRF.

### Maioridade (D12)

Quando o aluno faz 18 anos, o encarregado de educação sai da conta:

- um pedido pendente passa a `expired` e a conta fica ativa;
- uma autorização dada passa a `expired` e o link para a retirar deixa de funcionar;
- o aluno e, se tinha dado a autorização, o encarregado recebem um email a avisar.

A regra aplica-se quando o aluno entra, quando o encarregado abre um dos links e no comando diário `flask --app wsgi auth maioridade` (no Docker: `docker compose exec api flask --app wsgi auth maioridade`).

**Verificação no browser:**

- registo de um aluno com 14 anos, confirmação do email e pedido ao encarregado (em PT e EN);
- «Recusar» pede confirmação; aceitar ativa a conta, e o aluno entra;
- retirar a autorização suspende a conta, e o login mostra «A tua conta está suspensa»;
- link inválido;
- no telemóvel, sem scroll horizontal.

## 3. Recuperação da palavra-passe

| Pedido (`/api/v1/auth`) | Resposta |
|---|---|
| `POST /password-reset` `{email}` | `202` com a mesma mensagem, exista ou não a conta (RNF32). Só uma conta ativa recebe o link, válido durante 1 hora. Um pedido novo anula o link anterior. |
| `POST /password-reset/confirm` `{token, password}` | `204`. A palavra-passe segue as regras do registo. O link só serve uma vez, as outras sessões terminam (`session_version`) e o aluno recebe um email a avisar. |

O pedido tem limites, contados no registo de auditoria: 3 por email e 10 por IP, por hora (`429 too_many_attempts`, com `Retry-After`).

| Página | O que faz |
|---|---|
| `/recuperar-palavra-passe` | Pedido do link (substitui a página em construção). Abre a partir de «Esqueceste-te da palavra-passe?», no login. |
| `/recuperar-palavra-passe/nova?token=` | Palavra-passe nova, com confirmação |

**Verificação no browser:** validação, sucesso, o link não serve duas vezes, e o login entra com a palavra-passe nova. Também em inglês.

## Testes e CI

| Ficheiro | Testes | O que cobrem |
|---|---|---|
| `backend/tests/test_auth_consent.py` | 14 | Aceitar, recusar, decidir uma só vez, prazo expirado, retirar a autorização (e a sessão que termina), maioridade no login, nos links e no comando diário |
| `backend/tests/test_auth_password_reset.py` | 9 | Resposta igual com e sem conta, link de uso único e com prazo, pedido novo anula o anterior, sessões terminadas, conta inativa, limites por email e por IP |
| `backend/tests/test_email.py` | 5 | SMTP simulado: envio, STARTTLS, login, falha no envio e envio sem SMTP |

A suite do backend passa de 193 para 221 testes. O CI já existente cobre tudo, sem passos novos: `ruff` e `pytest` no backend; `lint`, `typecheck` e `build` no frontend; e o Docker Compose, que já arranca com o Mailpit.

## Decisões

- **D02: a idade-limite é 18 anos.** A lei portuguesa (Lei 58/2019, art. 16.º) permite o consentimento próprio a partir dos 13 anos nos serviços da sociedade da informação. A equipa escolheu os 18 por ser a opção mais protetora para o público-alvo, e por já ser o pressuposto das Sprints A e B.
- **D12: aos 18 anos, o encarregado sai da conta**, como descrito em «Maioridade». A regra aplica-se no momento (login e links) e no comando diário, por isso não depende de uma tarefa agendada para estar certa.
- **Recusar desativa a conta e retirar a autorização suspende-a.** Uma conta recusada ou suspensa não volta a ficar ativa aos 18 anos sozinha: quem a reativa é o Administrator (US_C011).
- **Os limites do pedido de recuperação contam-se no registo de auditoria**, como os do login, sem tabela nova.
- **Sem alterações ao schema.** Os estados, os tokens e a auditoria já existiam desde a Sprint B (`parental_consents`, `user_tokens`, `audit_events`).

## Como verificar

1. `npm run dev` no `frontend/` (com a API) ou `docker compose up --build`.
2. Abrir a página num browser em inglês: a interface aparece em inglês. Trocar PT/EN no cabeçalho e recarregar: a escolha mantém-se.
3. Entrar como `marta.ferreira@exemplo.invalid`, mudar para EN e abrir `/perfil` e `/admin`: o idioma preferido passou a inglês.
4. Apagar uma tradução de `en.ts` e correr `npm run typecheck`: falha.
5. Com o Docker Compose, registar um aluno com menos de 18 anos. No Mailpit (<http://localhost:8025>) estão os dois emails: a confirmação do email e o pedido ao encarregado.
6. Abrir o link do encarregado, ler o pedido e aceitar. Chega um email com o link para retirar a autorização. O aluno já entra.
7. Abrir o link para retirar a autorização e confirmar. A conta fica suspensa.
8. No login, «Esqueceste-te da palavra-passe?» com `ana.silva@exemplo.invalid`. Abrir o link no Mailpit, escolher uma palavra-passe nova e entrar com ela. O mesmo link já não funciona.
9. `cd backend && pytest tests/test_auth_consent.py tests/test_auth_password_reset.py tests/test_email.py`.

## Pendente

- **Notícias e agenda:** os textos são mocks em português, à espera da API da biblioteca.
- ~~**RF49.**~~ A eliminação dos dados 30 dias depois de uma revogação, e a eliminação imediata pelo encarregado, estão feitas ([`C019-Eliminacao-Dados.md`](C019-Eliminacao-Dados.md)).
- ~~**Texto legal em inglês.**~~ Os dados de exemplo passaram a ter a política de privacidade e o consentimento também em inglês ([`C019-Consentimento-Ingles.md`](C019-Consentimento-Ingles.md)).
- ~~**Agendamento.**~~ O serviço `tasks` do Docker Compose corre `flask auth maioridade` e `flask auth eliminar-dados` todos os dias ([`C019-Eliminacao-Dados.md`](C019-Eliminacao-Dados.md)).
