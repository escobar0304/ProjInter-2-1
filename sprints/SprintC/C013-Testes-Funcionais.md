# C013 — Testes funcionais: inscrição, questionários e resultados

| | |
|---|---|
| User Story | US_C013 ([issue #104](https://github.com/escobar0304/ProjInter-2-1/issues/104)) |
| Branch | `feature/C013-Testes-Funcionais` |
| Responsável | João Crasto |

## Objetivo

Validar o percurso do aluno de ponta a ponta, no browser, e registar os defeitos encontrados.

## O que foi feito

- **Plano de testes** em [`docs/testes/plano-testes-funcionais.md`](../../docs/testes/plano-testes-funcionais.md): 24 casos, com passos, dados, resultado esperado e resultado obtido.
- **Testes com Playwright** em `frontend/e2e/`, um por caso e com o mesmo código:

  | Ficheiro | Casos |
  |---|---|
  | `student-journey.spec.ts` | P01 e P02: entrar, pesquisar, inscrever, diagnóstico, conteúdo, final e histórico |
  | `enrollment.spec.ts` | I01 a I05 |
  | `questionnaires.spec.ts` | Q01 a Q08 |
  | `history.spec.ts` | H01 a H08 |
  | `progress.spec.ts` | E01, pendente da US_C007 |

- **Job novo no CI,** «Testes funcionais (Playwright)»: arranca o `docker compose`, instala o Chromium e corre os testes. Se falhar, guarda o relatório com as capturas de ecrã no artefacto `relatorio-playwright`.
- **Exploração no browser,** para encontrar o que os casos não preveem.

## Resultados

- **23 dos 24 casos passaram.** O outro, a evolução, está pendente da US_C007.
- **10 defeitos,** registados com a label `bug`: [#135](https://github.com/escobar0304/ProjInter-2-1/issues/135) a [#144](https://github.com/escobar0304/ProjInter-2-1/issues/144). Três têm gravidade média:
  - com a sessão expirada, abrir um questionário ou o histórico leva ao início sem aviso (#135);
  - com o telemóvel deitado, o menu lateral não deixa chegar a «Sair» (#136);
  - um endereço comprido num texto cria scroll horizontal no telemóvel (#137).
- Nenhum defeito impede o percurso principal.

## Decisões

- **Cada teste cria o seu recurso** pela API do backoffice, como Manager, e arquiva-o no fim. Assim, o teste sabe as respostas certas, não depende de outros testes e pode repetir-se na mesma base de dados. Os dados de exemplo não servem para isto: as respostas certas são sorteadas.
- **Sem acesso direto à base de dados.** Os testes só usam o site e a API, como a aplicação.
- **Passos preparados pela API.** Só os P01 e P02 fazem o percurso todo pela interface. Os outros casos chegam pela API ao ponto que querem verificar, para serem rápidos e falharem só pelo que testam.
- **Sem repetições automáticas** (`retries: 0`): um teste que só passa à segunda esconde um defeito.
- **Só Chromium,** em `pt-PT`.
- **Job separado do «Docker Compose»:** correm ao mesmo tempo, e vê-se logo se falhou o ambiente ou o percurso.

## Como verificar

1. Na raiz do repositório, `docker compose up --build`.
2. Correr os testes:

   ```bash
   cd frontend
   npm ci
   npx playwright install chromium
   npm run test:e2e
   ```

   Devem passar 23 testes, e o E01 aparece como saltado.
3. No Pull Request, o job «Testes funcionais (Playwright)» está verde.

## Pendente

- **Evolução (E01):** escrever o teste quando a US_C007 (Pedro Vale) estiver na `main`. Até lá, a ligação à evolução dá a página 404.
- **Correção dos defeitos:** cada Pull Request que corrija um leva `Closes #N`, e o plano é atualizado com o resultado.
