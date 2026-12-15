# B019 — Relatório técnico da Sprint B

| | |
|---|---|
| User Story | US_B019 ([issue #58](https://github.com/escobar0304/ProjInter-2-1/issues/58)) |
| Branch | `feature/B019-Relatorio` |
| Responsável | João Crasto |

## Objetivo

Continuar o relatório da Sprint A com o trabalho da Sprint B, no modelo fornecido pelo docente.

## O que foi feito

- Relatório em [`docs/entregas/`](../../docs/entregas/), com a fonte em Word ([`.docx`](../../docs/entregas/LEI-SMUL1-PI-SB-R-DiogoEscobar-JoaoCrasto-PedroVale.docx)) e o [PDF](../../docs/entregas/LEI-SMUL1-PI-SB-R-DiogoEscobar-JoaoCrasto-PedroVale.pdf). Parte de uma cópia do relatório da [US_A013](../SprintA/A013-Relatorio.md), que fica como estava.
- Secções novas:
  - 2.1.5 e 2.1.6: cronograma e gestão do trabalho na Sprint B, com a tabela das 22 User Stories (responsável, estado e secção);
  - 2.3, Estudo de UI/UX: personas, guia de estilo e protótipo;
  - 2.4, Desenvolvimento do Projeto: arquitetura (C4 v1.1 e ADR novos), frontend, base de dados, API, segurança, Docker Compose e integração contínua;
  - 3 e 3.1: conclusão da Sprint B, limitações e previsão para a Sprint C.
- Atualizados o resumo, a introdução, os objetivos, os recursos, a lista de acrónimos, as referências e a secção 3.2, com a tabela de uso de IA igual à do [README](../../README.md#uso-de-ia-generativa).
- 11 figuras e 11 tabelas novas, com legenda automática e referências cruzadas: no total, 25 figuras e 17 tabelas. O Gantt, o C4 e o modelo relacional são os SVG de `docs/` e ficam vetoriais no PDF.

## Decisões

- **As secções da Sprint A mantêm os artefactos como foram entregues.** As versões novas do modelo relacional (v1.2) e do C4 (v1.1) estão nas secções da Sprint B. Nas secções da Sprint A só mudaram as frases que falavam do futuro ou de «esta sprint».
- **Secções novas no fim de cada capítulo**, para os números das secções da Sprint A não mudarem.
- **Uma secção por User Story**, pela ordem frontend, base de dados e backend. A exceção são os três indicadores (US_B013 a US_B015), que estão na mesma secção.
- **Segurança numa secção própria (2.4.14)**, com cada medida ligada ao requisito e à ameaça da [análise da Sprint A](../../docs/seguranca/README.md).
- **Capturas da aplicação real no frontend**, e imagens do protótipo só na secção do protótipo. As do registo, da verificação do email, da entrada e do perfil são as da [apresentação da US_B018](../../docs/entregas/sprint-review-b/README.md); as das páginas públicas foram tiradas do build do frontend.
- **Sem texto a amarelo.** As marcas «A escrever» do resumo e da conclusão deram lugar às conclusões da Sprint B. As conclusões finais do projeto escrevem-se na Sprint C.

## Como verificar

- Abrir o `.docx` no Word e atualizar os campos (Ctrl+A, F9): os índices e as referências não mudam e não aparece nenhum erro de referência.
- No PDF, as figuras 1 a 25 e as tabelas 1 a 17 aparecem nos índices com a página certa, e cada uma é referida no texto antes de aparecer.
- Os números das secções na tabela das User Stories da Sprint B correspondem ao índice.
- A tabela de uso de IA é igual à do README.

## Pendente

- Revisão por pelo menos 2 elementos da equipa (17/12).
- Antes da entrega, passar a US_B019 a «Concluída» na tabela das User Stories e acertar o número de User Stories concluídas e de Pull Requests na secção 2.1.6, que estão com o estado a 15/12.
- Entrega no Moodle (PDF e ZIP) e tag `sprint-b`.
