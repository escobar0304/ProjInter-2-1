# ADR-0007: Backend Flask organizado por módulos, com SQLAlchemy ORM

| | |
|---|---|
| Estado | Proposta |
| Data | Sprint B (dezembro de 2026) |
| Requisitos | RNF06, RNF07, RNF17, RNF19, RNF23, RNF24 |

## Contexto

O [ADR-0005](ADR-0005-spa-react-api-rest.md) decidiu uma API REST em Flask e o [ADR-0003](ADR-0003-autenticacao-sessao-cookie.md) a sessão em cookie. Falta decidir a organização interna do backend: como se dividem as pastas, como a API acede ao PostgreSQL e como se validam os pedidos.

Três pessoas vão escrever endpoints ao mesmo tempo: registo e login (US_B010, US_B011), perfil (US_B012) e estatísticas (US_B013 a US_B015). O `database/schema.sql` é a fonte de verdade da base de dados ([ADR-0001](ADR-0001-sgbd-postgresql.md)) e é validado pelo CI em cada Pull Request.

## Decisão

- **Organização por módulos.** Uma pasta por área em `backend/app/` (`auth`, `users`, `stats`...), cada uma com um blueprint e três ficheiros: `routes.py` (endpoints), `services.py` (regras de negócio e transações) e `schemas.py` (formato dos pedidos e das respostas). Os módulos seguem os serviços de domínio do [modelo de domínio](../uml/modelo-dominio.md): `auth` corresponde a Registration e `stats` a Learning Indicators.
- **SQLAlchemy ORM, com Flask-SQLAlchemy**, que a equipa já usa nas aulas. Os modelos (`app/models/`) **mapeiam** as tabelas criadas pelo `schema.sql`: a aplicação nunca cria nem altera tabelas, e o teste `tests/test_models_schema.py` confirma, contra uma base de dados criada a partir do schema, que cada modelo tem as mesmas colunas, tipos, obrigatoriedade e chave primária.
- **Driver psycopg 3** (`postgresql+psycopg://...`).
- **pydantic** para validar os pedidos; um erro de validação chega ao frontend com o campo em causa.
- **Erros num formato JSON comum** (código, mensagem e campo), como pede o ADR-0005, em `app/errors.py`.
- **Endereços em `/api/v1/...`**, com `GET /api/v1/health` para o frontend e o Docker saberem se a API e a base de dados estão disponíveis.
- **Segurança do ADR-0003:** Flask-Login para a sessão, Flask-WTF para o CSRF (o token segue num cookie legível pelo frontend e volta no cabeçalho `X-CSRFToken`) e argon2-cffi para as palavras-passe (Argon2id).
- **Testes com pytest** contra um PostgreSQL de teste e **lint com ruff**; dependências com versões fixas em `requirements.txt`.

## Alternativas consideradas

| Alternativa | Vantagens | Porque não foi escolhida |
|---|---|---|
| Organização por camadas (`routes/`, `services/`, `repositories/`) | Clássica e conhecida | Cada endpoint mexe em três pastas partilhadas, por isso os três membros tocam sempre nos mesmos sítios e os conflitos aumentam. |
| SQL direto com psycopg | Reaproveita as consultas das métricas sem alterações | A equipa conhece o SQLAlchemy das aulas. Com o ORM, as consultas simples ficam em Python e, quando for preciso, as consultas das métricas correm na mesma com `text()`. |
| SQLAlchemy com migrações Alembic (os modelos como fonte de verdade) | Migrações automáticas | Retirava ao `schema.sql` o papel de fonte de verdade e obrigava a rever o CI, o dicionário de dados e os dados sintéticos da US_A016. Fica para reavaliar na Sprint C. |
| marshmallow em vez de pydantic | Integração tradicional com Flask | O pydantic gera erros por campo e usa os tipos do Python, como o zod no frontend. |

## Consequências

- Cada membro trabalha sobretudo no seu módulo: João Crasto em `auth`, Pedro Vale em `users` e `stats`. Os modelos em `app/models/` são partilhados.
- Qualquer alteração à base de dados faz-se primeiro no `schema.sql` e depois no modelo. Se ficarem diferentes, o teste dos modelos falha no CI.
- As restrições (`CHECK`, índices únicos parciais) ficam só no `schema.sql`. Os modelos não as repetem, por isso uma violação chega à API como erro da base de dados e tem de ser tratada no serviço.
- Os modelos da área de conta e acesso são criados nesta US; os de formação, questionários e biblioteca chegam com a US_B009.
- O frontend tem de enviar o token CSRF em todos os pedidos que alteram dados: o `apiFetch` trata disso.
