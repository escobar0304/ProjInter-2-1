# Backend

API REST da Plataforma de Literacia em Saúde para Jovens, em Python com Flask. A organização está no [ADR-0007](../docs/arquitetura/ADR-0007-backend-flask-modulos-sqlalchemy.md).

## Stack

| Peça | Para quê |
|---|---|
| Flask 3 | API REST em `/api/v1` |
| Flask-SQLAlchemy (SQLAlchemy 2) e psycopg 3 | Acesso ao PostgreSQL com modelos ORM |
| pydantic | Validação dos pedidos |
| Flask-Login e Flask-WTF | Sessão em cookie e proteção CSRF (ADR-0003) |
| argon2-cffi | Palavras-passe com Argon2id (RNF23) |
| pytest e ruff | Testes e lint |

## Arrancar

Precisa de Python 3.12 ou superior e de um PostgreSQL com a base de dados criada a partir do [`database/schema.sql`](../database/schema.sql).

```bash
python -m venv .venv
```

```bash
.venv/bin/pip install -r requirements-dev.txt
```

No Windows, o executável fica em `.venv\Scripts\` em vez de `.venv/bin/`.

Copiar o `.env.example` para `.env` e ajustar o endereço da base de dados. Depois:

```bash
.venv/bin/flask --app wsgi run --debug
```

A API fica em <http://localhost:5000>. Para confirmar: <http://localhost:5000/api/v1/health> devolve `{"status": "ok"}`. O frontend (`npm run dev`) encaminha `/api` para este endereço.

## Comandos

| Comando | O que faz |
|---|---|
| `.venv/bin/pytest` | Testes. Usam a base de dados de `TEST_DATABASE_URL`, que é apagada e criada de novo a partir do schema. |
| `.venv/bin/ruff check .` | Lint |
| `.venv/bin/ruff format .` | Formata o código |

## Estrutura

```
app/
  __init__.py        # create_app(): configuração, extensões e blueprints
  config.py          # configuração lida das variáveis de ambiente
  extensions.py      # db, login_manager, csrf
  errors.py          # ApiError e erros em JSON (código, mensagem, campo)
  validation.py      # parse_body(): validação do pedido com pydantic
  models/            # modelos SQLAlchemy, que mapeiam o schema.sql (account, content, training, library)
  security/          # palavras-passe, tokens, cookie CSRF e permissões
  health/            # GET /api/v1/health
  auth/              # registo e consentimento (João Crasto); início de sessão (Diogo Escobar)
  users/             # perfil (Diogo Escobar) e recursos concluídos (Pedro Vale)
  stats/             # indicadores (Pedro Vale)
  content/           # backoffice e leitura pública dos conteúdos (Diogo Escobar)
  accounts/          # gestão das contas pelo Administrador (Diogo Escobar)
  questionnaires/    # questionários de diagnóstico e final: backoffice e leitura pelo aluno (João Crasto)
  attempts/          # submissão e correção dos questionários (Diogo Escobar)
  exports/           # exportação dos meus resultados em CSV (Diogo Escobar)
  metrics/           # métricas de aprendizagem: ganhos e estatísticas (Diogo Escobar)
tests/               # pytest
wsgi.py              # ponto de entrada (flask run, gunicorn)
```

## Regras

- **Um módulo por área.** Cada módulo tem `routes.py` (endpoints), `services.py` (regras de negócio e transações) e `schemas.py` (pydantic). As rotas validam o pedido com `parse_body()` e chamam o serviço; as regras não ficam nas rotas.
- **O `schema.sql` é a fonte de verdade.** Os modelos só mapeiam as tabelas: nunca se usa `db.create_all()`. Para mudar a base de dados, muda-se primeiro o `schema.sql` e depois o modelo. O teste `test_models_schema.py` falha se ficarem diferentes.
- **Erros:** `raise ApiError(status, código, mensagem, campo)`. Chegam ao frontend no formato comum do ADR-0005. Nunca se devolvem detalhes técnicos ao utilizador. Os pedidos fora do normal tratam-se num só sítio: um id no endereço maior do que um `bigint` dá `404`; um texto com o carácter nulo (no corpo ou no endereço) ou um número que a base de dados não aceita dá `422`.
- **Permissões verificadas na API** em todos os pedidos (RNF24): `@login_required` quando basta ter sessão, e `@permission_required("<código>")` (de `app.security.permissions`) quando é preciso uma permissão do Role, por exemplo `indicator.view` nas estatísticas.
- **Palavras-passe e tokens:** `app.security.passwords` e `app.security.tokens`. Só os hashes vão para a base de dados.
- **Testes:** cada endpoint tem testes em `tests/`, com os casos válidos e os inválidos. A fixture `login_as("manager")` devolve um cliente com sessão iniciada por um User com esse Role.
