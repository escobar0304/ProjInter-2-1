# B018 — Apresentação da Sprint Review B

| | |
|---|---|
| User Story | US_B018 ([issue #57](https://github.com/escobar0304/ProjInter-2-1/issues/57)) |
| Branch | `feature/B018-Sprint-Review` |
| Responsáveis | Pedro Vale e Diogo Escobar |

## Objetivo

Ter a apresentação da Sprint Review B (19/12/2026, 10 minutos) com o trabalho feito na sprint, o mapa das User Stories, a conclusão com os próximos passos e a autoavaliação da equipa.

## O que foi feito

- **Apresentação** em [`docs/entregas/sprint-review-b/`](../../docs/entregas/sprint-review-b/README.md), em PPTX e PDF, com 14 slides:
  1. capa;
  2. resultado da sprint em números: 22 US, 26 Pull Requests, 162 testes no backend e 4 serviços no Docker Compose;
  3. estudo de UI/UX: personas, guia de estilo e protótipo;
  4. frontend: página inicial e páginas públicas;
  5. registo de um menor com o email do encarregado de educação;
  6. verificação do email e entrada recusada sem a autorização;
  7. perfil do utilizador;
  8. primeiras queries: utilizadores registados e ativos, recursos publicados, inscrições e recursos concluídos por utilizador;
  9. segurança: Argon2id, sessão, limite de tentativas, RBAC e autorização por objeto;
  10. arquitetura e qualidade: modelo C4, Docker Compose e CI;
  11. mapa das 22 User Stories, com o responsável e a percentagem;
  12. Gantt da Sprint B;
  13. conclusão e previsão para a Sprint C;
  14. autoavaliação da equipa.
- **Notas do apresentador** em cada slide, com o tempo previsto, quem apresenta e as fontes.
- **Capturas** da aplicação a correr no Docker, com os dados de exemplo da US_B016.

## Decisões

- **Mesma identidade da Sprint A:** cores, letra (Arial) e formato 16:9, para as duas apresentações serem coerentes.
- **Capturas da aplicação real, não do protótipo,** nos slides do frontend. O protótipo aparece só no slide de UI/UX.
- **Demonstração ao vivo com plano B:** o registo, a verificação e o perfil podem ser mostrados no Docker; se a demonstração falhar, as capturas dos slides 5 a 7 cobrem o mesmo fluxo.
- **Os números das queries vêm dos dados de exemplo** e foram conferidos com uma contagem direta na base de dados.

## Como verificar

- O PDF abre com 14 páginas e o PPTX abre no PowerPoint com as notas do apresentador.
- Os números do slide 8 coincidem com `GET /api/v1/stats/users` e `GET /api/v1/stats/resources` depois de `docker compose up --build`.
- O mapa do slide 11 coincide com o estado das issues #40 a #61.

## Pendente

- Nenhum. A 16/12, o slide 11 passou a mostrar as 22 User Stories a 100% e o slide 2 os 26 Pull Requests integrados.
