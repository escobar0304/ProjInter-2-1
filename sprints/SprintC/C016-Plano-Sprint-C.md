# C016 — Plano de trabalho da Sprint C

| | |
|---|---|
| User Story | US_C016 ([issue #107](https://github.com/escobar0304/ProjInter-2-1/issues/107)) |
| Branch | `feature/C016-Plano-Sprint-C` |
| Responsável | Diogo Escobar |

## Objetivo

Ter o plano da Sprint C no GitHub Projects e num mapa de Gantt, com as datas, os responsáveis, as dependências e o estado de cada User Story.

## O que foi feito

- **Issues:** as 21 User Stories da Sprint C (#92 a #112), criadas a 22/12, com responsável, prioridade, estimativa, área, milestone «Sprint C (Iteração 3)» e a label `sprint:C`. Cada issue indica as US que a bloqueiam e as que ela bloqueia.
- **US extra (US_C019 a US_C021):** escolhidas pela equipa por serem funcionalidades que o cliente vê e usa:
  - US_C019, conta completa: junta o consentimento parental com envio real de emails (UC05, UC06), a recuperação da palavra-passe (UC08) e a interface em português e inglês (RNF05), três requisitos que ficaram de fora das US propostas;
  - US_C020, sequência de estudo e objetivos semanais: funcionalidade nova, para o aluno manter o ritmo e concluir os recursos;
  - US_C021, modo de leitura acessível: leitura em voz alta e ajuste do texto, para alunos com deficiência ou mais dificuldades de leitura, além do que o RNF04 pede.
- **Mapa de Gantt** em [`docs/planeamento/`](../../docs/planeamento/README.md): [`gantt-sprint-c.csv`](../../docs/planeamento/gantt-sprint-c.csv), o SVG e o PNG. O gerador passa a aceitar `c`.
- **README da Sprint C** com as datas, os marcos internos, as regras da sprint e a tabela das US.

![Mapa de Gantt da Sprint C](../../docs/planeamento/gantt-sprint-c.svg)

## Decisões

- **Testes e CI dentro das US.** Na Sprint B o CI foi uma US extra (US_B022). Nesta sprint, cada US de código tem como critério de aceitação os seus testes no CI, e qualquer passo novo do CI vai no mesmo Pull Request.
- **Divisão por fluxo, 7 US por elemento:**
  - Diogo Escobar: backoffice e segurança (US_C001, US_C005, US_C011), a conta completa (US_C019), a exportação CSV (US_C014), o plano e a apresentação (US_C015, US_C016).
  - João Crasto: questionários (US_C002, US_C004, US_C009), sequência de estudo e objetivos (US_C020), testes funcionais (US_C013), poster e relatório (US_C017, US_C018).
  - Pedro Vale: inscrição e conteúdo (US_C003), métricas e gráficos (US_C006, US_C007, US_C010, US_C012), badges e certificados (US_C008) e o modo de leitura acessível (US_C021), continuando as estatísticas e o guia de estilo da Sprint B.
- **Desbloquear cedo.** As US do caminho crítico (US_C001, US_C002, US_C003) começam a 23/12 e devem estar no `main` até 30/12. Quem depende delas começa com os dados de exemplo e funções puras testadas à parte.
- **Margem antes da entrega:** Pull Requests de código abertos até 08/01 e último merge a 09/01. Os dias 10 a 12/01 ficam para o relatório, o poster e a apresentação.

## Como verificar

- No GitHub Projects, a iteração da Sprint C mostra as 21 User Stories.
- `python gerar_gantt.py c`, em `docs/planeamento/`, gera de novo o mesmo SVG.
- Cada issue #92 a #112 tem a secção «Dependências» com «Bloqueada por» e «Bloqueia».

## Pendente

- Atualizar o CSV e gerar de novo o Gantt a meio da sprint (02/01) e no fim (12/01), para o relatório.
- Confirmar com o docente a resposta às dúvidas D01 (2.ª oportunidade do diagnóstico) e D02/D12 (limite de idade e revogação do consentimento), que afetam as US_C004 e US_C019.
- Rever no fim da sprint se a US_C019 conta como extra para o docente, por juntar requisitos que já estavam no FURPS+.
