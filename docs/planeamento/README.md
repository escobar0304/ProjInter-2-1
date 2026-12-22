# Planeamento

Mapas de Gantt de cada sprint, gerados a partir de um ficheiro CSV.

| Sprint | Dados | Imagem |
|---|---|---|
| A | [`gantt-sprint-a.csv`](gantt-sprint-a.csv) | [`gantt-sprint-a.svg`](gantt-sprint-a.svg), [`gantt-sprint-a.png`](gantt-sprint-a.png) |
| B | [`gantt-sprint-b.csv`](gantt-sprint-b.csv) | [`gantt-sprint-b.svg`](gantt-sprint-b.svg), [`gantt-sprint-b.png`](gantt-sprint-b.png) |
| C | [`gantt-sprint-c.csv`](gantt-sprint-c.csv) | [`gantt-sprint-c.svg`](gantt-sprint-c.svg), [`gantt-sprint-c.png`](gantt-sprint-c.png) |

## Como atualizar

1. Alterar o CSV da sprint. Cada linha é uma tarefa: fase, US, tarefa, responsável (`Diogo`, `Crasto`, `Pedro` ou `Equipa`), início, fim (`AAAA-MM-DD`) e estado (`feito`, `em curso`, `planeado` ou `marco`).
2. Gerar o SVG, na pasta `docs/planeamento/`:

   ```bash
   python gerar_gantt.py b
   ```

3. Exportar o PNG para o relatório, abrindo o SVG no browser.

As tarefas feitas vão do dia em que a User Story começou a ser feita ao merge do respetivo Pull Request. As tarefas em curso ou planeadas aparecem a tracejado.
