# B007 — Páginas públicas da biblioteca

| | |
|---|---|
| User Story | US_B007 ([issue #46](https://github.com/escobar0304/ProjInter-2-1/issues/46)) |
| Branch | `feature/B007-Paginas-Publicas` |
| Responsável | Pedro Vale |

## O que foi feito

- Áreas de saúde com ícone, título, subtítulo e descrição.
- Notícias com detalhe em `/noticias/detalhe?id=3`.
- Agenda com datas a 12 e 16 de janeiro de 2027, horas de Portugal continental e local na descrição ou ligação da atividade.
- Componentes próprios para áreas, notícias, agenda e detalhe, com estados de carregamento, erro com nova tentativa, listas vazias e notícia inexistente.
- Conteúdos em português. A internacionalização será integrada para o site completo.

## Contrato da API pública

O contrato abaixo orienta os endpoints Flask a implementar após a integração da estrutura do backend no [PR #65](https://github.com/escobar0304/ProjInter-2-1/pull/65). O frontend usa entretanto mocks com estas respostas. A comunicação segue o [ADR-0005](../../docs/arquitetura/ADR-0005-spa-react-api-rest.md).

Todos os endpoints são públicos, acessíveis sem sessão, e devolvem JSON. O parâmetro `lang` tem `pt` como valor por omissão. Nesta entrega, o idioma usado pelo frontend e pelos mocks é `pt`. A integração de outros idiomas acompanha a internacionalização global.

A API seleciona apenas conteúdo `published`, junta os textos do idioma solicitado e devolve os registos na ordem indicada. As respostas públicas contêm os campos apresentados abaixo. As consultas e junções partem do [dicionário de dados](../../docs/base-de-dados/dicionario-dados.md).

| Pedido | Resposta 200 | Ordem e seleção na API |
|---|---|---|
| `GET /api/v1/health-areas?lang=pt` | Lista de áreas | Título crescente, com `id` crescente em caso de empate |
| `GET /api/v1/news?lang=pt` | Lista de notícias | `news_date` decrescente, com `id` decrescente em caso de empate |
| `GET /api/v1/news/{id}?lang=pt` | Objeto da notícia | Uma notícia publicada pelo identificador |
| `GET /api/v1/activities?lang=pt` | Lista de atividades futuras | `starts_at >=` hora atual do servidor, por `starts_at` crescente e depois `id` crescente |

Uma lista sem resultados devolve `200` com `[]`. Uma notícia inexistente ou reservada devolve `404` com `{"code":"not_found","message":"Notícia não encontrada."}`. Um identificador malformado ou um idioma não suportado devolve `400`, com `code`, `message` e `field`, segundo o formato comum. O frontend apresenta a ausência de notícia também quando o endereço contém um identificador inválido.

### Áreas de saúde

Campos obrigatórios do objeto, com `subtitle` e `description` anuláveis.

```json
[
  {
    "id": 1,
    "title": "Alimentação",
    "subtitle": "Explora a alimentação no dia a dia",
    "description": "Um espaço para conhecer os temas de alimentação abordados nas atividades da plataforma."
  }
]
```

### Notícias

Todos os campos são obrigatórios. `news_date` usa o formato `YYYY-MM-DD`. `body` contém texto simples, com parágrafos separados por duas quebras de linha. O endpoint de detalhe devolve um objeto com estes mesmos campos.

```json
[
  {
    "id": 3,
    "title": "Novas atividades para explorar",
    "body": "Os cartões da biblioteca ajudam-te a descobrir os temas e as próximas atividades.",
    "news_date": "2026-12-03",
    "author": "Equipa do projeto"
  }
]
```

### Atividades

Campos obrigatórios do objeto, com `description` e `url` anuláveis. `starts_at` é uma data ISO 8601 com fuso horário. O local aparece na descrição, conforme os campos existentes na base de dados. A interface formata a data em `Europe/Lisbon`.

```json
[
  {
    "id": 1,
    "title": "À descoberta da alimentação",
    "description": "Atividade de demonstração. Local: biblioteca da escola.",
    "starts_at": "2027-01-12T17:00:00Z",
    "url": null
  }
]
```

## Mocks e integração

As respostas de exemplo ficam em [health-areas.json](../../frontend/src/mocks/biblioteca/health-areas.json), [news.json](../../frontend/src/mocks/biblioteca/news.json) e [activities.json](../../frontend/src/mocks/biblioteca/activities.json). São listas já traduzidas, filtradas e ordenadas. A agenda mock é uma resposta fixa com as duas atividades de janeiro de 2027, permitindo a demonstração de 19/12/2026.

O [carregador](../../frontend/src/lib/library.ts) valida as respostas com zod e simula a consulta do detalhe e o respetivo erro 404. Os [hooks](../../frontend/src/hooks/use-library.ts) gerem o carregamento com TanStack Query. As páginas apresentam diretamente os dados recebidos.

Na ligação ao Flask, substituir os carregadores por `apiFetch` com os schemas correspondentes. Usar `healthAreasSchema`, `newsSchema`, `newsItemSchema` e `activitiesSchema` nas respetivas respostas. A seleção de publicação, a tradução, a ordenação e a seleção temporal da agenda ficam nos endpoints.

## Como verificar

1. Em `frontend/`, executar `npm ci`, `npm run lint`, `npm run typecheck`, `npm run format:check` e `npm run build`.
2. Executar `npm run preview` e abrir `/areas-de-saude`, `/noticias` e `/agenda` sem sessão. Confirmar três áreas, três notícias e duas atividades com datas de janeiro de 2027.
3. Abrir uma notícia e regressar à listagem. Confirmar que os textos estão em português e que a lista segue a ordem das datas.
4. Abrir `/noticias/detalhe?id=999`, um identificador inválido e o detalhe sem parâmetro. Confirmar a mensagem de notícia não encontrada e a ligação de regresso.
5. Verificar os cartões e a navegação por teclado a 360, 1280 e 1920 px, sem deslocamento horizontal.

## Integração visual

As páginas reutilizam os componentes shadcn/ui e as variáveis semânticas do guia de estilo da US_B003. Os exemplos fictícios estão identificados na interface e a ligação da atividade online usa um endereço de exemplo.
