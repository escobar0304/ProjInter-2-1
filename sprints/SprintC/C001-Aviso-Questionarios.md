# C001 — Aviso de recurso sem questionários publicados

| | |
|---|---|
| User Story | US_C001 ([issue #92](https://github.com/escobar0304/ProjInter-2-1/issues/92)), decisão da equipa depois da revisão da US_C002 |
| Branch | `feature/C001-Aviso-Questionarios` |
| Responsável | Diogo Escobar |

## Objetivo

A US_C001 deixa publicar um recurso sem questionários. Sem o diagnóstico e o final, o aluno não mede o que aprendeu, e a US_C005 não tem o que corrigir. A equipa decidiu **não bloquear a publicação** (obrigava a mudar a US_C001 e a ordem em que se criam as coisas) e **avisar no editor do recurso**.

## O que foi feito

No editor do recurso (`/admin/recursos/editar?id=`), o cartão «Questionários» da US_C002 passa a mostrar:

- o estado de cada questionário: publicado, rascunho, arquivado ou «ainda não existe»;
- um aviso quando falta o diagnóstico, o final ou os dois publicados:
  - num recurso em rascunho: «Publica os dois questionários antes de publicar o recurso.»;
  - num recurso já publicado: os alunos inscritos não vão conseguir medir o que aprenderam até os dois questionários estarem publicados.

Usa o pedido que a página dos questionários já faz (`GET /api/v1/admin/resources/<id>/questionnaires`), por isso a API não mudou. Os textos estão em português e em inglês.

## Testes e CI

A API não mudou, por isso não há testes de backend novos. O CI do frontend (`lint`, `typecheck` e `build`) cobre o código e as traduções.

No browser, com os dados de exemplo:

- um recurso com os dois questionários publicados não mostra aviso;
- um recurso em rascunho sem questionários mostra «ainda não existe» nos dois e pede para os publicar antes;
- o mesmo recurso, publicado, mostra o aviso sobre os alunos inscritos;
- em inglês, o aviso aparece traduzido.

Não houve erros na consola.

## Decisões

- **Avisar em vez de bloquear,** como se explica no objetivo.
- **Um questionário em rascunho ou arquivado conta como em falta:** o aluno só responde aos publicados (US_C004).

## Como verificar

1. Entrar como `marta.ferreira@exemplo.invalid` e abrir um recurso sem questionários em «Recursos formativos».
2. No fim da página, o cartão «Questionários» mostra o estado e o aviso.
3. Criar e publicar os dois questionários: o aviso desaparece.

## Pendente

Nada.
