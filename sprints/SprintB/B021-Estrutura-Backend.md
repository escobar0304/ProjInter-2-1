# B021 — Estrutura do backend Flask e ADR-0007

| | |
|---|---|
| User Story | US_B021 ([issue #60](https://github.com/escobar0304/ProjInter-2-1/issues/60)), extra |
| Branch | `feature/B021-Estrutura-Backend` |
| Responsável | Diogo Escobar |

## Objetivo

Decidir e documentar a organização interna da API Flask e criar a sua estrutura base, para que os endpoints de todos os membros (US_B010 a US_B015) sigam o mesmo padrão.

## O que foi feito

- [ADR-0007](../../docs/arquitetura/ADR-0007-backend-flask-modulos-sqlalchemy.md): organização por módulos, SQLAlchemy ORM a mapear o `schema.sql`, pydantic, erros em JSON e segurança do ADR-0003. O ADR-0006 (frontend em Next.js) passa a «Aceite», depois da aprovação do Pull Request da US_B004.
- API em [`backend/`](../../backend/README.md):
  - `create_app()` com a configuração lida das variáveis de ambiente (`.env.example`) e o ponto de entrada `wsgi.py`;
  - Flask-SQLAlchemy com o driver psycopg 3, e os modelos da área de conta e acesso (Language, Gender, SchoolYear, AccountStatus, Role, Permission, User, UserToken e ParentalConsent);
  - erros em JSON no formato comum (código, mensagem e campo), incluindo os da validação com pydantic, os do CSRF e os erros inesperados, sem detalhes técnicos;
  - sessão em cookie (`HttpOnly`, `SameSite=Lax`, `Secure` em produção), Flask-Login com a resposta 401 em JSON e proteção CSRF com o token num cookie legível pelo frontend;
  - Argon2id para as palavras-passe e tokens dos links guardados só como hash;
  - `GET /api/v1/health`, que confirma a ligação à base de dados;
  - módulos `auth`, `users` e `stats`, vazios, com o responsável e as US de cada um.
- 21 testes com pytest, contra uma base de dados criada a partir do `schema.sql`, incluindo um teste que confirma que os modelos coincidem com o schema.
- Frontend: o `apiFetch` envia o token CSRF no cabeçalho `X-CSRFToken` nos pedidos que alteram dados.
- Modelo C4: a tecnologia da API passa a incluir o SQLAlchemy.

## Decisões

- **SQLAlchemy ORM**, que a equipa usa nas aulas, mas sem que os modelos criem tabelas: o `schema.sql` continua a ser a fonte de verdade (ADR-0001) e o CI continua a validá-lo. O teste dos modelos garante a coerência entre os dois.
- **Módulos por área, e não por camadas,** para cada membro trabalhar sobretudo na sua pasta.
- **Só os modelos de conta e acesso nesta US,** que são os que o registo e o login (US_B010, US_B011) precisam já. Os restantes chegam com o schema v1.2 (US_B009).
- **Token CSRF num cookie legível**, devolvido no cabeçalho `X-CSRFToken`. É a forma de usar o CSRF numa SPA sem formulários HTML gerados pelo servidor.

## Como verificar

Na pasta `backend/`, com um PostgreSQL disponível:

- `pip install -r requirements-dev.txt` e `flask --app wsgi run`: `GET /api/v1/health` devolve `{"status": "ok"}` e os cookies `session` (`HttpOnly`) e `csrf_token`.
- `pytest` passa (21 testes); `ruff check .` e `ruff format --check .` não dão erros.
- Com o frontend em `npm run dev`, o rodapé mostra «API: online».
- Se um modelo ficar diferente do `schema.sql` (por exemplo, uma coluna opcional marcada como obrigatória), o teste dos modelos falha.

## Pendente

- Implementar o carregamento do User na sessão (`load_user`) com o login (US_B011).
- Modelos das áreas de formação, questionários e biblioteca virtual (US_B009).
- Dockerfile da API e serviço no Docker Compose (US_B020); jobs de lint e testes no CI (US_B022).
