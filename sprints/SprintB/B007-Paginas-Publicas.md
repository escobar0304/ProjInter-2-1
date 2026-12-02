# B007 — Páginas públicas da biblioteca

| | |
|---|---|
| User Story | US_B007 ([issue #46](https://github.com/escobar0304/ProjInter-2-1/issues/46)) |
| Branch | `feature/B007-Paginas-Publicas` |
| Responsável | Pedro Vale |

## O que foi feito

- Áreas de saúde com ícone, título, subtítulo e descrição.
- Notícias ordenadas da mais recente para a mais antiga, com ligação ao detalhe em `/noticias/detalhe?id=3`.
- Agenda com atividades futuras por ordem de início, horas de Portugal continental e local na descrição ou ligação da atividade.
- Conteúdos em português e inglês, selecionados nas páginas pelo parâmetro `lang`. O detalhe conserva o idioma escolhido e oferece uma ligação de regresso à listagem.
- Estados de carregamento, erro com nova tentativa, listas vazias e notícia inexistente.

## Dados de demonstração

O [JSON da biblioteca](../../frontend/src/mocks/biblioteca/biblioteca.json) contém as tabelas `health_areas`, `news_items` e `activities`, as respetivas traduções e `content_statuses`. Os nomes e tipos dos campos seguem o [dicionário de dados](../../docs/base-de-dados/dicionario-dados.md). O local de uma atividade aparece na descrição, conforme os campos existentes.

O [carregador](../../frontend/src/lib/library.ts) valida o JSON com zod. O [hook](../../frontend/src/hooks/use-library.ts) usa TanStack Query para o carregamento e atualiza os dados a cada minuto, permitindo retirar atividades cuja hora de início já passou. As listagens e o detalhe apresentam apenas registos associados ao código `published`.

Os exemplos são fictícios e estão identificados na interface. Incluem rascunhos e uma atividade passada para verificar os filtros. A ligação online usa um endereço de exemplo. Quando existir um contrato da API pública, substituir o carregador por pedidos com `apiFetch` e schemas de resposta acordados com o backend.

## Como verificar

1. Em `frontend/`, executar `npm ci`, `npm run lint`, `npm run typecheck`, `npm run format:check` e `npm run build`.
2. Executar `npm run preview` e abrir `/areas-de-saude`, `/noticias` e `/agenda` sem sessão. Confirmar três áreas, três notícias e, antes de 12/12/2026, duas atividades futuras.
3. Abrir uma notícia, mudar para English e regressar à listagem. Os títulos e textos da biblioteca devem acompanhar o idioma.
4. Abrir `/noticias/detalhe?id=4` e `/noticias/detalhe?id=999`. Ambos apresentam a mensagem de notícia não encontrada e permitem voltar às notícias.
5. Confirmar a ordem das datas e a ausência dos rascunhos nas três listagens. Depois de 16/12/2026 às 17h, a agenda de demonstração fica vazia.
6. Percorrer as ligações com teclado e verificar os cartões a 360, 1280 e 1920 px, sem deslocamento horizontal.

## Integração visual

As páginas reutilizam os componentes shadcn/ui e as variáveis semânticas do tema. A paleta do guia de estilo acompanha a integração da US_B003. A seleção de idioma aplica-se aos conteúdos da biblioteca. O cabeçalho e o rodapé comuns mantêm a configuração da estrutura do frontend.
