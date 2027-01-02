# Sprint C — Funcionalidades gerais, validação e testes

| | |
|---|---|
| Período | 19/12/2026 – 12/01/2027 |
| Entrega no Moodle | 12/01/2027, até às 23h59 (relatório em PDF e ZIP) |
| Apresentações | 14/01 (BDDAD), 15/01 (PROG3), 16/01 (SMUL1) e 19/01/2027 (TINT2), presenciais |
| Formato | Pitch de 14 minutos, poster em 1 minuto e debate com o cliente |
| Peso na avaliação | 50% |

## Objetivos

- Implementar as funcionalidades gerais da plataforma.
- Validar e testar as funcionalidades principais.

## Planeamento

O plano está no [quadro do GitHub Projects](https://github.com/users/escobar0304/projects/2/views/1), na iteração da Sprint C, e no mapa de Gantt:

![Mapa de Gantt da Sprint C](../../docs/planeamento/gantt-sprint-c.svg)

### Marcos internos

| Data | Marco |
|---|---|
| 30/12 | Backoffice de recursos e questionários e inscrição (US_C001 a US_C003) no `main`: desbloqueiam o resto |
| 02/01 | Correção automática e métricas (US_C005, US_C006) no `main` |
| 08/01 | Todos os Pull Requests de código abertos |
| 09/01 | Último merge de código; a partir daqui só documentação, poster e apresentação |
| 12/01 | Entrega no Moodle até às 23h59 |
| 13/01 | Ensaio geral com cronómetro (14 + 1 minutos) |

### Regras desta sprint

- **Testes e CI dentro de cada US.** Cada Pull Request de código traz os seus testes automáticos e, se for preciso, a alteração ao CI. Não há US dedicada a CI.
- **US extra são funcionalidades visíveis** (US_C019 a US_C021): a conta completa (consentimento parental com emails reais, recuperação da palavra-passe e interface PT/EN), a sequência de estudo com objetivos semanais e o modo de leitura acessível. Melhorias de eficiência ou refactors fazem-se dentro das US em que aparecem.
- **Caminho crítico:** US_C001 → US_C002 → US_C005 → US_C004 / US_C006 → US_C007 → US_C013. Quem depende de uma US ainda por integrar começa com os dados de exemplo.
- Cada issue indica as US que a bloqueiam e as que ela bloqueia.

## User Stories

| US | Descrição | Prioridade | Issue | Responsável |
|---|---|---|---|---|
| US_C001 | Área de administração: recursos formativos, áreas de saúde e categorias | P1 | [#92](https://github.com/escobar0304/ProjInter-2-1/issues/92) | Diogo Escobar |
| US_C002 | [Gestão dos questionários de diagnóstico e final](C002-Admin-Questionarios.md) | P1 | [#93](https://github.com/escobar0304/ProjInter-2-1/issues/93) | João Crasto |
| US_C003 | [Inscrição num recurso formativo e acesso ao conteúdo](C003-Inscricao-Recursos.md) | P1 | [#94](https://github.com/escobar0304/ProjInter-2-1/issues/94) | Pedro Vale |
| US_C004 | [Responder aos questionários de diagnóstico e final](C004-Responder-Questionarios.md) | P1 | [#95](https://github.com/escobar0304/ProjInter-2-1/issues/95) | João Crasto |
| US_C005 | Correção automática, classificação e registo dos resultados | P1 | [#96](https://github.com/escobar0304/ProjInter-2-1/issues/96) | Diogo Escobar |
| US_C006 | [Cálculo das métricas de progresso de aprendizagem](C006-Metricas-Aprendizagem.md) | P1 | [#97](https://github.com/escobar0304/ProjInter-2-1/issues/97) | Diogo Escobar |
| US_C007 | Gráfico da evolução: diagnóstico vs final | P1 | [#98](https://github.com/escobar0304/ProjInter-2-1/issues/98) | Pedro Vale |
| US_C008 | Badge e certificado de cada recurso concluído | P2 | [#99](https://github.com/escobar0304/ProjInter-2-1/issues/99) | Pedro Vale |
| US_C009 | [Histórico de inscrições e classificações](C009-Historico.md) | P2 | [#100](https://github.com/escobar0304/ProjInter-2-1/issues/100) | João Crasto |
| US_C010 | Dashboard do Manager com indicadores de utilização | P3 | [#101](https://github.com/escobar0304/ProjInter-2-1/issues/101) | Pedro Vale |
| US_C011 | Área restrita do Administrador: gestão de utilizadores | P3 | [#102](https://github.com/escobar0304/ProjInter-2-1/issues/102) | Diogo Escobar |
| US_C012 | [Testes do módulo de correção e das métricas (Python)](C012-Testes-Metricas.md) | P3 | [#103](https://github.com/escobar0304/ProjInter-2-1/issues/103) | Diogo Escobar |
| US_C013 | [Testes funcionais: inscrição, questionários e resultados](C013-Testes-Funcionais.md) | P3 | [#104](https://github.com/escobar0304/ProjInter-2-1/issues/104) | João Crasto |
| US_C014 | Exportação dos meus resultados em CSV | P4 | [#105](https://github.com/escobar0304/ProjInter-2-1/issues/105) | Diogo Escobar |
| US_C015 | Apresentação final da Sprint Review C | P1 | [#106](https://github.com/escobar0304/ProjInter-2-1/issues/106) | Diogo Escobar |
| US_C016 | Plano de trabalho da Sprint C no GitHub Projects | P3 | [#107](https://github.com/escobar0304/ProjInter-2-1/issues/107) | Diogo Escobar |
| US_C017 | Poster do projeto | P4 | [#108](https://github.com/escobar0304/ProjInter-2-1/issues/108) | João Crasto |
| US_C018 | Relatório final do projeto | P1 | [#109](https://github.com/escobar0304/ProjInter-2-1/issues/109) | João Crasto |
| US_C019 (extra) | Conta completa: consentimento parental, recuperação da palavra-passe e interface PT/EN | P2 | [#110](https://github.com/escobar0304/ProjInter-2-1/issues/110) | Diogo Escobar |
| US_C020 (extra) | Sequência de estudo e objetivos semanais | P3 | [#111](https://github.com/escobar0304/ProjInter-2-1/issues/111) | João Crasto |
| US_C021 (extra) | Modo de leitura acessível | P3 | [#112](https://github.com/escobar0304/ProjInter-2-1/issues/112) | Pedro Vale |

Divisão: 7 US por elemento. O relatório final (US_C018) é compilado pelo João Crasto, mas cada elemento escreve as secções das suas US a partir do documento da US nesta pasta.

Cada feature concluída fica documentada nesta pasta, num ficheiro com o nome da branch sem o prefixo `feature/`.
