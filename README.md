# ProjInter-2-1 — Plataforma de Literacia em Saúde para Jovens

[![CI](https://github.com/escobar0304/ProjInter-2-1/actions/workflows/ci.yml/badge.svg)](https://github.com/escobar0304/ProjInter-2-1/actions/workflows/ci.yml)

Projeto interdisciplinar do 1.º semestre do 2.º ano da Licenciatura em Engenharia Informática do **ISTEC Porto**, no ano letivo 2026/2027.

## Sobre o projeto

Aplicação web que disponibiliza *webinars* e *workshops* sobre várias áreas da saúde, pensada para jovens do 3.º ciclo e do ensino secundário. As atividades são dinamizadas por professores e profissionais de saúde.

Cada recurso formativo é acompanhado por um questionário de diagnóstico, respondido antes, e por um questionário final, respondido depois. A comparação entre os dois mede o progresso de aprendizagem de cada utilizador. A plataforma inclui ainda:

- gamificação, com *badges* e certificados pela conclusão dos recursos;
- uma biblioteca virtual com publicações, notícias, agenda de atividades e destaques da semana;
- uma área de administração (backoffice) para gerir conteúdos, questionários e utilizadores, e para consultar indicadores de utilização e de aprendizagem.

## Stack

| Camada | Tecnologia |
|---|---|
| Frontend | React, com Next.js (export estático), Tailwind CSS e shadcn/ui |
| Backend | Python com Flask e SQLAlchemy |
| Base de dados | PostgreSQL |
| Contentores | Docker e Docker Compose (a partir da Sprint B) |

## Equipa

| Nome | GitHub | Papel |
|---|---|---|
| Diogo Escobar | [escobar0304](https://github.com/escobar0304) | Team leader |
| João Crasto | [crastoo](https://github.com/crastoo) | Membro da equipa |
| Pedro Vale | [QuakeXIV](https://github.com/QuakeXIV) | Membro da equipa |

## Orientação

| Nome | GitHub | Papel |
|---|---|---|
| Helder Rodrigo Pinto | [helderspinto](https://github.com/helderspinto) | Docente |

## Sprints

| Sprint | Período | Peso | Objetivos |
|---|---|---|---|
| [A](sprints/SprintA/README.md) | 31/10/2026 – 28/11/2026 | 25% | Engenharia de requisitos, modelos UML e planeamento do projeto |
| [B](sprints/SprintB/README.md) | 21/11/2026 – 18/12/2026 | 25% | Estudo de UI/UX, estrutura base do frontend e implementação da base de dados |
| C | 19/12/2026 – 16/01/2027 | 50% | Funcionalidades gerais da plataforma, validação e testes |

O planeamento e o estado de cada User Story estão no [quadro do GitHub Projects](https://github.com/users/escobar0304/projects/2/views/1). Cada User Story é uma issue, com prioridade (P1 a P4), estimativa (S, M, L), sprint e área.

## Estrutura do repositório

```
docs/                  # ficheiros dos artefactos (.drawio, imagens, Gantt, PDFs), por tipo
  requisitos/          #   levantamento de requisitos (FURPS+)
  uml/                 #   use cases e modelo de domínio
  bpmn/                #   fluxogramas
  base-de-dados/       #   modelo relacional e dicionário de dados
  metricas/            #   métricas de aprendizagem
  arquitetura/         #   decisões de arquitetura (ADR) e modelo C4
  seguranca/           #   privacidade, permissões e ameaças
  planeamento/         #   mapas de Gantt
  entregas/            #   relatórios e apresentações de cada sprint
sprints/               # um README por sprint e um .md por feature
frontend/              # aplicação React (Next.js)
backend/               # API em Python/Flask
database/              # scripts SQL (PostgreSQL) e dados de teste
.github/               # template de Pull Request e workflows
```

## Executar com Docker

Com o Docker Desktop (ou o Docker Engine no Linux), na raiz do repositório:

```bash
docker compose up --build
```

A aplicação fica em <http://localhost:8080>, com a base de dados criada a partir do schema e os dados de exemplo carregados. Os emails da plataforma (confirmação, consentimento parental, recuperação da palavra-passe) ficam no Mailpit, em <http://localhost:8025>; para os enviar a sério, define o servidor SMTP no `.env` (ver [`sprints/SprintC/C019-Conta-Completa.md`](sprints/SprintC/C019-Conta-Completa.md)). Para apagar a base de dados e começar de novo: `docker compose down -v`. A configuração está em [`.env.example`](.env.example) e os detalhes em [`sprints/SprintB/B020-Docker-Compose.md`](sprints/SprintB/B020-Docker-Compose.md).

## Regras de trabalho

### Branches

- O `main` está protegido: nada entra sem um Pull Request aprovado.
- Cada funcionalidade é desenvolvida numa branch com o nome `feature/<US>-<Descrição>`, por exemplo `feature/A006-Repo-Config`. Um ruleset do repositório recusa branches com outros nomes.

### Commits

- Commits regulares e pequenos, um por cada passo lógico. Nunca um único commit por branch.
- Mensagens em português, curtas e descritivas, no formato `<âmbito>: <o que mudou>` (ex.: `README: regras de trabalho`).

### Pull Requests

- Cada Pull Request corresponde a uma User Story e leva `Closes #N` na descrição, para fechar a issue e atualizar o quadro.
- Antes do merge, é revisto e aprovado por, pelo menos, outro elemento da equipa.
- Segue o template em [`.github/pull_request_template.md`](.github/pull_request_template.md).

### Documentação

- Cada feature é documentada em `sprints/Sprint<X>/<nome-da-branch-sem-feature/>.md`, por exemplo [`sprints/SprintA/A006-Repo-Config.md`](sprints/SprintA/A006-Repo-Config.md).
- Os diagramas ficam em `docs/`, sempre com a fonte editável (`.drawio`) e uma imagem exportada.

### Entregas

- Em cada entrega, cria-se uma tag no `main` (`sprint-a`, `sprint-b`, `sprint-c`), que identifica exatamente o que foi entregue.

### O que não entra no repositório

O repositório é público. Por isso, não se commitam:

- materiais fornecidos pelos docentes (enunciados, diagramas de partida);
- credenciais, tokens e ficheiros `.env`.

## Integração contínua (CI)

Cada Pull Request para o `main` é verificado automaticamente pelo workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml):

| Job | O que verifica |
|---|---|
| Lint de Markdown | A formatação dos ficheiros `.md`, com a configuração em [`.markdownlint-cli2.jsonc`](.markdownlint-cli2.jsonc) |
| Links internos | Os links entre ficheiros e para secções |
| Schema PostgreSQL | Que o `database/schema.sql` cria a base de dados sem erros (só corre quando o ficheiro existir) |
| Dados sintéticos e métricas | Que o gerador de dados sintéticos e o protótipo das métricas correm sobre o schema |
| Backend (lint e testes) | ruff e pytest da API, contra um PostgreSQL criado a partir do schema |
| Frontend (lint, tipos e build) | ESLint, TypeScript, Prettier e o build do Next.js |
| Docker Compose | Que as imagens são construídas e que o site e a API respondem com `docker compose up` |
| Testes funcionais (Playwright) | O percurso do aluno no browser, contra o ambiente do `docker compose up` ([plano de testes](docs/testes/plano-testes-funcionais.md)) |

Os jobs do backend, do frontend, do Docker Compose e dos testes funcionais só correm num Pull Request quando há alterações nessas pastas (no schema e no workflow, no caso do backend; no código, na base de dados e no `docker-compose.yml`, no caso do Docker e dos testes funcionais). No `main` correm sempre.

Para correr o lint localmente, na raiz do repositório:

```bash
npx markdownlint-cli2@0.24.0
```

Os comandos do backend e do frontend estão nos READMEs de [`backend/`](backend/README.md) e de [`frontend/`](frontend/README.md). Os detalhes e as decisões estão em [`sprints/SprintA/A012-CI.md`](sprints/SprintA/A012-CI.md) e em [`sprints/SprintB/B022-CI-Testes.md`](sprints/SprintB/B022-CI-Testes.md).

## Uso de IA generativa

O uso de IA generativa é declarado nesta secção e sujeito à revisão e validação da equipa.

| Ferramenta | Utilização |
|---|---|
| Codex (OpenAI) | Apoio na elaboração do guia de estilo (US_B003), no cálculo dos rácios de contraste e na aplicação do tema. Apoio na implementação das páginas públicas da biblioteca (US_B007), nos mocks do contrato da API e na verificação da navegação e da apresentação em desktop e telemóvel. Apoio no endpoint de utilizadores registados e ativos (US_B013) e nos testes da janela de 30 dias. Apoio no endpoint de recursos publicados e inscrições (US_B014) e nos testes de autorização e contagem. Apoio nas estatísticas de conclusões por utilizador (US_B015) e nos testes de autorização por objeto. Apoio na página de perfil (US_B008), na integração com a sessão e a API e na verificação de gravação e validação. Apoio na US_C003, na pesquisa, inscrição, controlo de acesso, registo de progresso, interface PT/EN, testes e documentação. |
| Claude (Anthropic) | Apoio à organização do projeto: descrição das User Stories e configuração do repositório (README, `.gitignore`, template de Pull Request e pipeline de CI). Apoio na revisão do relatório da Sprint A (US_A013) e do cronograma, a partir dos documentos de cada User Story, com revisão de toda a equipa. Configuração inicial do frontend (US_B004) e do backend (US_B021), modelos ORM e schema v1.2 (US_B009), dados de exemplo (US_B016), início de sessão e perfil na API (US_B011, US_B012), Docker Compose (US_B020) e CI do código (US_B022): estrutura dos projetos Next.js e Flask, layout, modelos, alterações ao schema, dados de exemplo, sessão e limite de tentativas, contentores, testes, pipeline e documentação, com revisão da equipa. Mapa de Gantt da Sprint B (US_B017), a partir das datas dos Pull Requests e do planeamento da equipa. Área de administração (US_C001), conta completa (US_C019), gestão de utilizadores (US_C011), correção dos questionários (US_C005) e exportação dos resultados em CSV (US_C014) e métricas de aprendizagem (US_C006) e testes com casos conhecidos (US_C012): endpoints, páginas, envio de emails, interface em português e inglês, testes e documentação, com revisão da equipa. |
| Claude (Anthropic) · João Crasto | Apoio na redação das personas (US_B002), na construção do protótipo no Figma a partir do guia de estilo (US_B001) e na implementação e verificação das páginas de registo e de login e do estado da sessão (US_B005, US_B006) e dos endpoints de registo e da verificação do email, com a respetiva página (US_B010), com revisão da equipa. Apoio na redação e na montagem do relatório da Sprint B (US_B019), a partir dos documentos de cada User Story, com revisão da equipa. Gestão dos questionários de diagnóstico e final (US_C002): endpoints, editor e pré-visualização no backoffice, testes e documentação, com revisão da equipa. Resposta aos questionários (US_C004): endpoint de leitura das perguntas, página para responder, testes e documentação, com revisão da equipa. Histórico de inscrições e classificações (US_C009): classificações no endpoint das inscrições, página «Os meus recursos», testes e documentação, com revisão da equipa. Testes funcionais (US_C013): plano, testes com Playwright, job do CI, exploração no browser, registo dos defeitos e documentação, com revisão da equipa. |
