# C011 — Área restrita do Administrador: gestão de utilizadores

| | |
|---|---|
| User Story | US_C011 ([issue #102](https://github.com/escobar0304/ProjInter-2-1/issues/102)) |
| Branch | `feature/C011-Admin-Utilizadores` |
| Responsável | Diogo Escobar |

## Objetivo

Dar ao Administrador uma página no backoffice para gerir as contas da plataforma (UC46, UC47):

- ver a lista, com pesquisa e filtros;
- mudar o perfil de acesso (RF33) e o estado da conta (RF35);
- corrigir a data de nascimento (RF48).

Tudo com as salvaguardas do RF47 e com registo na auditoria (RNF34).

## O que foi feito

### API

O módulo novo `backend/app/accounts/` segue a organização do ADR-0007. Os endpoints ficam em `/api/v1/admin` e exigem a permissão `user.manage`, que só o Administrador tem. Sem sessão a API responde `401`; com sessão, mas sem a permissão, responde `403`.

| Pedido | Resposta |
|---|---|
| `GET /users?search=&role=&status=&page=` | Lista de 20 contas por página, da mais recente para a mais antiga, com `total`, `page` e `page_size`. A pesquisa procura no nome e no email. |
| `PATCH /users/<id>` `{role?, status?, birth_date?, guardian_email?}` | Aplica as alterações enviadas numa só transação e devolve a conta atualizada |

Cada conta mostra:

- os dados: nome, email, perfil, estado, data de nascimento, se é menor e ano de escolaridade;
- se o email está confirmado;
- o estado do último pedido de consentimento;
- as datas de criação, do último início de sessão e da última mudança de estado.

Nunca mostra o hash da palavra-passe nem tokens (matriz de permissões, secção 4).

**Regras:**

- **RF47:**
  - o Administrador não altera a própria conta (`409 own_account`);
  - tem de ficar sempre pelo menos um Administrador ativo (`409 last_administrator`). Para isso, as contas de Administrador ativas ficam bloqueadas durante a verificação. Assim, dois Administradores não conseguem retirar o acesso um ao outro ao mesmo tempo.
- **Estados (RF35):** o Administrador escolhe entre `active`, `suspended` e `deactivated`. Os estados pendentes resultam do registo e do consentimento, por isso não se escolhem. Uma conta só fica ativa:
  - com o email confirmado (`409 email_not_verified`);
  - se for de um menor, com a autorização aceite (`409 consent_required`). O Administrador não substitui o encarregado de educação.
- **Sessão:** uma conta que deixa de estar ativa perde a sessão no pedido seguinte. A `session_version` também muda, por isso essa sessão não volta a valer se a conta for reativada.
- **Data de nascimento (RF48):**
  - se a data nova fizer do aluno um menor sem pedido em aberto nem autorização aceite, o Administrador indica o email do encarregado (`422 guardian_email_required`). O encarregado recebe o pedido por email e uma conta ativa passa a `pending_consent`;
  - se a data nova fizer do aluno adulto, aplica-se a maioridade da US_C019 (D12): o pedido em aberto expira e uma conta à espera do encarregado fica ativa.
- **Auditoria:** cada alteração fica em `audit_events`, com o autor e a data. As ações são `user.role_change`, `user.status_change` e `user.birth_date_change`. Na data de nascimento, a auditoria guarda só se passou a menor e se foi enviado um pedido, e não guarda a data.

Para criar o pedido de consentimento, `app/auth/consent.py` ganhou `create_request` e `open_consent`, que reutilizam as regras do registo (prazo de 7 dias, texto legal no idioma do aluno).

### Página `/admin/utilizadores`

- **Acesso:** a entrada «Utilizadores» aparece no menu do backoffice e no início da administração (com o total de contas), só para o Administrador. Um gestor de conteúdos que abra o endereço vê «Só para administradores», e a API recusa os pedidos.
- **Lista:**
  - pesquisa por nome ou email, filtros por perfil e por estado, e paginação;
  - cada conta mostra o estado com texto e cor, o perfil, a data de nascimento (e se é menor), o ano, o consentimento e a última entrada;
  - a conta do próprio Administrador aparece marcada «(a tua conta)» e sem o botão «Alterar».
- **«Alterar»** abre o formulário da conta com o perfil, o estado e a data de nascimento. Se a data nova fizer do aluno um menor, aparece o campo do email do encarregado.
- **Confirmação:** «Guardar alterações» abre uma janela com o resumo do que vai mudar. Por exemplo, «O perfil passa a Gestor de conteúdos», «A sessão aberta desta conta termina» ou o aviso do pedido ao encarregado.
- **Erros:** os erros da API aparecem junto do campo em causa.
- **Idiomas:** português e inglês, como o resto da interface (US_C019).

O código está em:

- `components/admin/users-admin.tsx`;
- `lib/accounts.ts`;
- os hooks `useAccounts` e `useUpdateAccount`, em `hooks/use-admin.ts`.

### Testes e CI

Os 26 testes estão em `backend/tests/test_admin_users.py`, e a suite do backend passa de 221 para 247. Cobrem:

- **autorização:** visitante, utilizador registado, gestor e Administrador;
- **lista:** pesquisa, filtros, paginação e filtros inválidos;
- **perfil e estado:** mudança de perfil com auditoria, a própria conta, outro Administrador e o último Administrador ativo;
- **sessão:** a suspensão termina a sessão, que não volta com a reativação;
- **ativação:** estados pendentes, email por confirmar e menor sem autorização;
- **data de nascimento:** passar a menor, com o pedido e o email ao encarregado; passar a adulto, com a maioridade; data inválida.

O CI já existente cobre tudo, sem passos novos:

- **backend:** `ruff` e `pytest`;
- **frontend:** `lint`, `typecheck` e `build`. O `typecheck` verifica também que as frases novas têm tradução inglesa.

### Verificação no browser

Corri os fluxos com o Playwright, contra a API e os dados de exemplo:

- o Administrador vê «Utilizadores» no menu e no início, com o total de contas;
- a própria conta aparece sem ações;
- pesquisa por nome e por email e filtro por perfil;
- mudar o perfil da Ana para gestora, com a confirmação;
- suspender a conta da Ana termina a sessão que ela tinha aberta noutro browser;
- uma data de nascimento de menor mostra o campo do encarregado, e sem o email a API recusa;
- repor a conta da Ana;
- a página em inglês;
- no telemóvel (375 px), sem scroll horizontal;
- a gestora (Marta) não vê a entrada e, no endereço, vê «Só para administradores». A API responde `403`.

Passou tudo, sem erros na consola. As contas de exemplo ficaram como estavam.

## Decisões

- **Um módulo novo (`accounts`)** em vez de crescer o `users`, que é o perfil do próprio utilizador (US_B012, US_B015). Assim, as rotas de administração ficam separadas das do perfil.
- **Os estados pendentes não se escolhem.** Resultam do registo (confirmação do email) e do consentimento (encarregado). Deixar o Administrador ativar uma conta sem email confirmado, ou de um menor sem autorização, passaria por cima do RF02 e do RF04.
- **Uma conta recusada ou suspensa por um encarregado pode ser reativada quando o aluno já é adulto.** É o caso previsto na US_C019: aos 18 anos, a conta deixa de depender da autorização.
- **A data de nascimento corrigida aplica as regras do registo e da maioridade**, em vez de regras próprias. O resultado é o mesmo que o registo daria com a data certa.
- **O ecrã usa o perfil do utilizador (`administrator`) para mostrar a página.** Quem decide é a API, com a permissão `user.manage`. Quando houver a gestão das permissões (UC48), o ecrã pode passar a perguntar as permissões à API.

## Como verificar

1. `docker compose up --build` e abrir <http://localhost:8080/entrar>.
2. Entrar como `admin@exemplo.invalid` (palavra-passe `Literacia2026`) e abrir «Administração» → «Utilizadores».
3. Pesquisar «ana», abrir «Alterar» na conta da Ana Silva e mudar o perfil ou o estado. Confirmar na janela.
4. Noutro browser, entrar como a Ana antes de a suspender: depois da suspensão, a sessão dela termina.
5. Mudar a data de nascimento para a de um menor e ver o campo do encarregado. Com um email, o pedido chega ao Mailpit (<http://localhost:8025>).
6. Entrar como `marta.ferreira@exemplo.invalid`: a entrada «Utilizadores» não aparece.
7. Correr os testes:

   ```bash
   cd backend && pytest tests/test_admin_users.py
   ```

## Pendente

- **Criar contas pelo Administrador (RF32)** e **gerir as permissões de cada perfil (UC48, RF34):** ficaram fora do âmbito da issue.
- **Consultar a auditoria no backoffice:** as alterações ficam registadas, mas ainda não há uma página para as ver.
- **Testes do frontend:** entram na US_C013.
