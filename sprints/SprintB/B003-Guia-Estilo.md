# B003 — Guia de estilo web

| | |
|---|---|
| User Story | US_B003 ([issue #42](https://github.com/escobar0304/ProjInter-2-1/issues/42)) |
| Branch | `feature/B003-Guia-Estilo` |
| Responsável | Pedro Vale |

## Objetivo

Dar ao protótipo e ao frontend uma referência comum para cores, tipografia, ícones e componentes da plataforma.

## O que foi feito

- O [guia de estilo](../../docs/ui-ux/guia-estilo.md) reúne a paleta, os rácios de contraste, a escala tipográfica, os espaçamentos, os ícones Lucide e exemplos de utilização dos componentes. Inclui capturas do frontend em computador e telemóvel.
- O [tema](../../frontend/src/app/globals.css) aplica os mesmos valores às classes semânticas do frontend e define o contorno de foco por teclado.
- As cores e os rácios de ambos os temas foram partilhados com João Crasto para os ecrãs do protótipo. [Paleta na US_B001](https://github.com/escobar0304/ProjInter-2-1/issues/40#issuecomment-7342948491)

## Como verificar

1. Em `frontend/`, executar `npm ci`, `npm run lint`, `npm run typecheck`, `npm run format:check` e `npm run build`.
2. Executar `npm run preview` e abrir a página inicial. Usar Tab para focar «Saltar para o conteúdo», os controlos de navegação e os cartões. Em ecrã estreito, confirmar que os cartões cabem numa coluna.
3. Comparar a página com o guia nos temas claro e escuro. Para testar o segundo nas ferramentas de desenvolvimento, acrescentar a classe `dark` ao elemento `html`.
4. Recalcular os rácios para os pares da tabela. Entre os 18 pares de texto dos dois temas, o valor mais baixo é 6,23:1. Nos quatro pares de contorno e foco, o mínimo é 4,57:1.

## Validação do protótipo

A aplicação da paleta nos ecrãs de alta fidelidade será confirmada na revisão da [US_B001](https://github.com/escobar0304/ProjInter-2-1/issues/40).
