# B001 — Protótipo de alta fidelidade dos ecrãs-chave

| | |
|---|---|
| User Story | US_B001 ([issue #40](https://github.com/escobar0304/ProjInter-2-1/issues/40)) |
| Branch | `feature/B001-Prototipo-UI` |
| Responsável | João Crasto |

## Objetivo

Ter um protótipo navegável que a equipa usa como referência para implementar o frontend (US_B005 a US_B008) e que se mostra ao cliente na review.

## O que foi feito

- Ficheiro no Figma com três páginas: capa, fundações e componentes, e protótipo. O link e as instruções estão em [`docs/ui-ux/README.md`](../../docs/ui-ux/README.md).
- Fundações a partir do [guia de estilo](../../docs/ui-ux/guia-estilo.md) (US_B003):
  - variáveis de cor com os modos claro e escuro e os mesmos nomes do tema do frontend (`primary`, `muted-foreground`, `destructive-surface`...);
  - estilos de texto em Geist, com a escala do guia;
  - os ícones Lucide do frontend, importados dos SVG do `lucide-react`.
- 14 componentes com variantes: botão, campo, caixa de verificação, aviso, etiqueta, opção de resposta, logótipo, cabeçalho (convidado e autenticado, desktop e mobile), rodapé, cartão de recurso, passo do percurso, indicador e item do backoffice.
- 12 ecrãs, cada um em desktop (1440 px) e telemóvel (390 px):
  - registo com o caminho do Minor e o email do encarregado de educação, e o ecrã de registo concluído;
  - login, com credenciais erradas e com a conta por ativar;
  - lista e detalhe de recursos formativos;
  - questionário de diagnóstico e resultado do questionário final;
  - perfil;
  - painel do backoffice e edição de um recurso.
- Ligações entre os ecrãs e quatro fluxos de apresentação: jovem e Manager, em desktop e em mobile.
- Imagens exportadas de todos os ecrãs em [`docs/ui-ux/prototipo/`](../../docs/ui-ux/prototipo/).

## Decisões

- **Figma, com componentes e variáveis.** Os ecrãs usam instâncias dos componentes e as cores estão ligadas às variáveis, por isso uma alteração ao guia de estilo passa para todos os ecrãs. Os nomes das variáveis são os do `globals.css`, para a passagem para o código ser direta.
- **Ecrãs de estado como ecrãs próprios.** O registo concluído, as credenciais erradas e a conta por ativar são os pontos em que o jovem mais se perde (personas, US_B002), por isso têm ecrã próprio em vez de uma nota.
- **Textos reais em vez de texto de preenchimento.** Os textos dos ecrãs já seguem o glossário e a linguagem simples do RNF03, e servem de base às páginas do frontend.
- **Backoffice com dois ecrãs.** O painel cobre os indicadores (UC42, UC43) e a edição do recurso cobre a gestão de conteúdos, os níveis, os questionários e o estado de publicação (UC32, UC39 a UC41). A gestão de utilizadores (UC46 a UC48) usa os mesmos componentes e fica para a Sprint C.
- **Tema escuro só nas variáveis.** Os ecrãs estão no modo claro; o modo escuro existe nas variáveis e pode ser visto mudando o modo da página no Figma.

As decisões de usabilidade de cada ecrã estão na tabela do [README do UI/UX](../../docs/ui-ux/README.md#decisões-de-usabilidade).

## Como verificar

- Abrir o protótipo e percorrer os fluxos do jovem e do Manager em modo de apresentação.
- Cada ecrã-chave da issue tem versão desktop e mobile em `docs/ui-ux/prototipo/`.
- O registo (ecrã 01) mostra o campo do email do encarregado de educação para um Minor.
- Os termos dos ecrãs seguem o [glossário](../../docs/uml/glossario.md).
- As cores são as do guia de estilo: no Figma, os preenchimentos estão ligados às variáveis da coleção «Tema».

## Pendente

- Ecrãs da biblioteca pública (áreas de saúde, notícias e agenda), já implementados na US_B007.
- Gestão de utilizadores no backoffice (Sprint C).
