# B017 — Plano de trabalho da Sprint B

| | |
|---|---|
| User Story | US_B017 ([issue #56](https://github.com/escobar0304/ProjInter-2-1/issues/56)) |
| Branch | `feature/B017-Plano-Sprint-B` |
| Responsável | Diogo Escobar |

## Objetivo

Ter o plano da Sprint B no GitHub Projects e num mapa de Gantt, com as datas, os responsáveis e o estado de cada User Story.

## O que foi feito

- **GitHub Projects:** as 22 issues da Sprint B (#40 a #61), com responsável, prioridade, estimativa, área, milestone e a iteração da Sprint B, criadas a 27/11.
- **Datas da Sprint B:** de 21/11/2026, quando foi disponibilizada, a 18/12/2026, a entrega no Moodle. A apresentação é a 19/12/2026. As datas estão no README e no [README da Sprint B](README.md).
- **Mapa de Gantt** em [`docs/planeamento/`](../../docs/planeamento/README.md):
  - [`gantt-sprint-b.csv`](../../docs/planeamento/gantt-sprint-b.csv), com as tarefas, os responsáveis, as datas e o estado;
  - [`gantt-sprint-b.svg`](../../docs/planeamento/gantt-sprint-b.svg) e o PNG para o relatório.
- **Gerador do Gantt** ([`gerar_gantt.py`](../../docs/planeamento/gerar_gantt.py)) para as duas sprints, sem dependências. O CSV da Sprint A passa também a estar no repositório, como fonte editável do Gantt da Sprint A.

![Mapa de Gantt da Sprint B](../../docs/planeamento/gantt-sprint-b.svg)

## Decisões

- **O feito vem do GitHub, o planeado vem da equipa.** As US concluídas vão do dia em que a US começou a ser feita ao merge do Pull Request (o trabalho de estudo, desenho e desenvolvimento local começa antes do primeiro commit); as restantes mostram o planeamento a 16/12, a tracejado.
- **Marcos internos antes da entrega:** Pull Requests abertos até 15/12, revisão e merge a 16 e 17/12, entrega a 18/12 e apresentação a 19/12. Evita repetir a concentração de trabalho no fim da Sprint A.
- **Replaneamento a 11/12.** A US_B012 e a US_B011 passaram para o Diogo Escobar a 4 e a 9/12 e ficaram concluídas a 11/12. A US_B008 e as US_B013 a US_B015 começaram a 11/12 e entraram entre 11 e 15/12, antes do prazo dos Pull Requests. A US_B018 foi feita de 14 a 15/12 e a US_B019 de 11 a 16/12.
- **Uma ferramenta para as duas sprints.** O mesmo gerador e o mesmo formato de CSV, para o Gantt da Sprint C ser só um ficheiro novo.

## Como verificar

- No GitHub Projects, a iteração da Sprint B mostra as 22 User Stories.
- `python gerar_gantt.py b`, em `docs/planeamento/`, gera de novo o mesmo SVG.
- O README indica a Sprint B de 21/11/2026 a 18/12/2026.

## Pendente

- Atualizar o CSV e gerar de novo o Gantt à medida que as US fecham, e no fim da sprint, para o relatório (US_B019).
