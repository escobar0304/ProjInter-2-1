# B020 — Ambiente de execução com Docker Compose

| | |
|---|---|
| User Story | US_B020 (extra) ([issue #59](https://github.com/escobar0304/ProjInter-2-1/issues/59)) |
| Branch | `feature/B020-Docker-Compose` |
| Responsável | Diogo Escobar |

## Objetivo

Arrancar a base de dados, a API e o frontend com um só comando, com as mesmas versões em todos os computadores e na apresentação, como decidido no [ADR-0002](../../docs/arquitetura/ADR-0002-contentores-docker.md).

## O que foi feito

- `docker-compose.yml` na raiz, com os serviços do ADR-0002:
  - `db`: PostgreSQL 18, com os dados no volume `db-data`; na primeira vez cria a base de dados a partir do `database/schema.sql` (US_B009);
  - `seed`: carrega os dados de exemplo (US_B016) e termina; só carrega se ainda não houver contas de demonstração, para não apagar o que se fez entretanto;
  - `api`: Flask com o gunicorn (`backend/Dockerfile`), utilizador sem privilégios e verificação de saúde em `/api/v1/health`;
  - `web`: Nginx com o export estático do Next.js (`frontend/Dockerfile`, em duas fases), que encaminha `/api` para a API na mesma origem (ADR-0003, ADR-0005), com compressão gzip e verificação de saúde.
- Volume `uploads` para os ficheiros multimédia, partilhado entre a API e o Nginx, com a localização interna `/protected-uploads/` para o envio por `X-Accel-Redirect` ([ADR-0004](../../docs/arquitetura/ADR-0004-armazenamento-ficheiros.md)).
- `.env.example` na raiz, sem segredos reais. Todas as variáveis têm valores por omissão de desenvolvimento, por isso o `.env` é opcional.
- Opção `--se-vazia` no `database/seed/dados_exemplo.py`, usada pelo serviço `seed`.
- Novo job no CI, «Docker Compose»: constrói as imagens, arranca o ambiente e confirma que o site e a API respondem.
- Instruções no README.
- Modelo C4 revisto ([`c4.md`](../../docs/arquitetura/c4.md), versão 1.1): o contentor da SPA passa a indicar o Next.js (ADR-0006) e há uma secção com o estado de cada contentor na Sprint B.

## Como usar

Com o Docker Desktop (ou o Docker Engine no Linux), na raiz do repositório:

```bash
docker compose up --build
```

A aplicação fica em <http://localhost:8080> e a API em <http://localhost:8080/api/v1/health>. As contas de demonstração estão em [B016-Dados-Exemplo](B016-Dados-Exemplo.md#contas-de-demonstração).

| Comando | Para quê |
|---|---|
| `docker compose up -d --build` | Arrancar em segundo plano, depois de alterar o código |
| `docker compose logs -f api` | Ver os registos da API |
| `docker compose down` | Parar (os dados ficam no volume) |
| `docker compose down -v` | Parar e apagar a base de dados e os ficheiros: o próximo `up` cria tudo de novo a partir do schema |
| `docker compose run --rm seed python dados_exemplo.py` | Carregar de novo os dados de exemplo (por exemplo, antes de uma demonstração, para as datas da agenda ficarem atuais) |

A base de dados fica acessível no computador em `localhost:5433` (variável `DB_PORT`), para usar o pgAdmin ou o `psql`. As portas só abrem em `127.0.0.1`.

## Decisões

- **Export estático servido pelo Nginx**, como no [ADR-0006](../../docs/arquitetura/ADR-0006-frontend-nextjs.md): o mesmo Nginx encaminha `/api`, por isso o browser vê uma só origem e o cookie da sessão funciona sem CORS.
- **Schema aplicado pelo próprio PostgreSQL** (`docker-entrypoint-initdb.d`) só com o volume vazio. Uma alteração ao schema obriga a `docker compose down -v`; as migrações ficam para quando houver dados reais.
- **Dados de exemplo num serviço à parte**, com só as dependências do gerador, para a imagem da API não levar o NumPy e o Faker.
- **gunicorn com `--preload`**: a aplicação é criada antes de os processos se dividirem, por isso todos usam a mesma `SECRET_KEY` gerada em desenvolvimento.
- **Porta 5433 para a base de dados**, para não chocar com um PostgreSQL instalado no computador.
- **`FLASK_ENV=development` por omissão**: sem HTTPS em `localhost`, o cookie `Secure` da produção não seria enviado.

## Como verificar

- `docker compose up --build` arranca os quatro serviços sem passos manuais; o `seed` termina com sucesso.
- <http://localhost:8080> abre a página inicial, com «API: online» no rodapé.
- Depois de `docker compose down` e `up`, os dados mantêm-se e o `seed` diz que já estão carregados.
- O job «Docker Compose» do CI passa.

## Pendente

- Configuração de produção (HTTPS, `FLASK_ENV=production` e `SECRET_KEY` fixa) para o servidor de demonstração.
- Endpoint da API que envia os ficheiros reservados com `X-Accel-Redirect`, com o backoffice (RF26).
