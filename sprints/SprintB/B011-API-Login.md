# B011 — API: início e fim de sessão

| | |
|---|---|
| User Story | US_B011 ([issue #50](https://github.com/escobar0304/ProjInter-2-1/issues/50)) |
| Branch | `feature/B011-API-Login` |
| Responsável | Diogo Escobar |

## Objetivo

Permitir o início e o fim de sessão de forma segura e só para contas ativas (UC07), com a sessão em cookie do [ADR-0003](../../docs/arquitetura/ADR-0003-autenticacao-sessao-cookie.md). A página de login (US_B006) passa a usar a API em vez do serviço simulado.

## O que foi feito

Endpoints em `backend/app/auth/`, com o contrato que o frontend já usava (`src/lib/auth.ts` e `src/lib/auth-codes.ts`):

| Pedido | Resposta |
|---|---|
| `POST /api/v1/auth/login` com `email` e `password` | `200` com `{"user": {id, name, email, role, preferred_language}}` e o cookie da sessão |
| `POST /api/v1/auth/logout` | `204`, mesmo sem sessão iniciada |
| `GET /api/v1/auth/me` | `200` com o User da sessão, ou `401` |

Erros do login, no formato comum (código, mensagem e campo):

| Situação | Estado | Código |
|---|---|---|
| Email ou palavra-passe errados (a mesma resposta, exista ou não a conta) | 401 | `invalid_credentials` |
| Palavra-passe certa, mas o email ainda não foi confirmado | 403 | `email_not_verified` |
| Palavra-passe certa, à espera do consentimento parental | 403 | `consent_pending` |
| Palavra-passe certa, conta suspensa ou desativada | 403 | `account_suspended`, `account_deactivated` |
| Limite de tentativas atingido, com o cabeçalho `Retry-After` | 429 | `too_many_attempts` |

Segurança:

- **Limite de tentativas (RNF29):**
  - 5 falhas na mesma conta e no mesmo IP em 15 minutos bloqueiam essa conta nesse IP durante 15 minutos;
  - 20 falhas no mesmo IP, em qualquer conta, bloqueiam o IP;
  - as falhas seguidas na mesma conta, de qualquer IP, obrigam a esperar 1, 2, 4… até 30 segundos antes da tentativa seguinte, e um início de sessão com sucesso põe o atraso a zero. A conta nunca fica bloqueada para todos os IPs.
- **Registo de auditoria (RNF34):** cada tentativa fica em `audit_events` (`auth.login`), com o resultado, o motivo e o IP. O email escrito fica só como hash SHA-256 e a palavra-passe nunca é guardada. As falhas contam-se a partir deste registo, por isso não foi preciso nenhuma tabela nova.
- **Sessão (RNF33):**
  - o início de sessão começa uma sessão nova, sem nada da anterior;
  - a sessão expira depois de 30 minutos sem pedidos e ao fim de 12 horas;
  - em cada pedido, a API confirma que a conta continua ativa e que a palavra-passe não mudou (`session_version`). Uma conta suspensa perde o acesso no pedido seguinte.
- **Tempo de resposta igual** com e sem conta: sem conta, a API verifica a palavra-passe contra um hash fictício.
- **Hash atualizado:** um hash Argon2 com parâmetros antigos é recalculado no início de sessão.
- **IP real atrás do Nginx:** `TRUSTED_PROXIES=1` no Docker. Fora do Docker, o valor é 0 e o cabeçalho `X-Forwarded-For` é ignorado, para não se poder falsificar o IP.

Para as US seguintes:

- **`@permission_required("<código>")`** em `app/security/permissions.py` (RNF24): sem sessão responde 401 e, sem a permissão no Role do User, 403. As permissões de cada Role vêm da tabela `role_permissions`; os endpoints das estatísticas (US_B013 a US_B015) usam `indicator.view`, que o Manager e o Administrator têm.
- **Fixture `login_as(role)`** no `tests/conftest.py`: devolve um cliente de testes com sessão iniciada por um User ativo com esse Role, e o cabeçalho CSRF em `client.csrf_headers`.

Também:

- 30 testes novos em `backend/tests/test_auth_login.py` e `backend/tests/test_permissions.py`;
- no job «Docker Compose» do CI, o ambiente inicia sessão com a conta `admin@exemplo.invalid` dos dados de exemplo (US_B016).

## Decisões

- **O atraso progressivo responde logo com 429 e `Retry-After`,** em vez de atrasar a resposta no servidor. Assim um atacante não ocupa os workers do gunicorn a fazer esperar pedidos.
- **O motivo de uma conta não ativa só aparece com a palavra-passe certa**, para não revelar que um email está registado.
- **As tentativas recusadas pelo limite ficam no registo, mas não contam como falhas.** Assim o bloqueio dura 15 minutos a contar da 5.ª falha, sem se prolongar.
- **Mensagens no mesmo registo que o frontend** (por «tu»), iguais às do serviço simulado da US_B006.

## Como verificar

- Na pasta `backend/`: `pytest` passa; `ruff check .` e `ruff format --check .` não dão erros.
- Com o Docker (`docker compose up --build`), em <http://localhost:8080/entrar>:
  - `ines.rocha@exemplo.invalid` com `Literacia2026` entra, e o cabeçalho mostra o nome e «Sair»;
  - `beatriz.lopes@exemplo.invalid` mostra que falta a autorização do encarregado de educação, e `rui.costa@exemplo.invalid` que a conta está suspensa;
  - uma palavra-passe errada mostra a mensagem genérica, e uma nova tentativa logo a seguir pede para esperar.

## Pendente

- Terminar as outras sessões ao alterar ou recuperar a palavra-passe: a verificação já existe (`session_version`); falta incrementá-la na recuperação da palavra-passe (Sprint C).
