# C014 — Exportação dos meus resultados em CSV

| | |
|---|---|
| User Story | US_C014 ([issue #105](https://github.com/escobar0304/ProjInter-2-1/issues/105)) |
| Requisitos | RF44, RF46 (portabilidade dos dados, RGPD) |
| Branch | `feature/C014-Exportar-CSV` |
| Responsável | Diogo Escobar |

## Objetivo

O aluno descarrega as suas tentativas e respostas num ficheiro CSV, para as analisar numa folha de cálculo (RF44) e para levar os seus dados consigo (RF46, artigo 20.º do RGPD).

## O que foi feito

### API

O módulo novo `backend/app/exports/` tem `GET /api/v1/users/me/results.csv`. O endpoint pede sessão iniciada (`401` sem sessão) e só devolve as tentativas do próprio.

| Coluna | Conteúdo |
|---|---|
| Recurso | Nome do recurso |
| Questionário | Título do questionário ou, se não tiver, «Diagnóstico»/«Final» |
| Tentativa | Número da tentativa |
| Classificação (%) | Classificação da tentativa |
| Data (UTC) | Data e hora da submissão |
| Pergunta | Enunciado |
| Resposta | Opção escolhida |
| Correta | «Sim» ou «Não», só quando já não há tentativas desse questionário |

O ficheiro tem uma linha por resposta, por ordem de submissão e de pergunta.

**Abrir no Excel:**

- o ficheiro é UTF-8 com BOM, por isso os acentos aparecem certos;
- os cabeçalhos e os textos vêm no idioma do aluno, ou em português quando falta a tradução;
- em português o separador é `;` e a classificação usa vírgula (`66,67`), como o Excel português espera. Em inglês, `,` e ponto (`66.67`);
- o nome do ficheiro é `os-meus-resultados.csv` ou `my-results.csv`.

**Segurança:**

- **Injeção de fórmulas:** um texto começado por `=`, `+`, `-`, `@`, tabulação ou mudança de linha leva um `'` à frente. Assim, a folha de cálculo mostra-o como texto e não o executa (OWASP, CSV injection). Isto vale para os textos que vêm da base de dados: nomes, enunciados e opções.
- `Cache-Control: no-store`, porque são dados pessoais.

### Frontend

O perfil (`/perfil`) tem um cartão novo, «Os meus resultados», com o botão «Exportar CSV». O botão é um link para o endpoint, e o browser descarrega o ficheiro com a sessão.

O botão é o componente `ResultsExportButton` (`frontend/src/components/profile/results-export.tsx`), para a US_C009 o pôr também no histórico.

## Testes e CI

`backend/tests/test_exports.py` tem 12 testes:

- 401 sem sessão;
- sem tentativas, só o cabeçalho, com o BOM, o nome do ficheiro e o `no-store`;
- uma linha por resposta e só os dados do próprio (outro aluno com tentativas no mesmo recurso não aparece);
- a coluna «Correta» vazia com tentativas por fazer e preenchida quando acabam;
- o aluno em inglês: cabeçalhos, separador, ponto decimal e o português quando falta a tradução;
- a opção maliciosa `=HYPERLINK(...)` sai como texto, e cada prefixo perigoso é neutralizado.

O CI já existente (`ruff`, `pytest`, lint, tipos e build do frontend) corre tudo, sem passos novos.

No browser (Chromium), com os dados de exemplo, entrei com um aluno com 5 tentativas e carreguei em «Exportar CSV». Descarregou `os-meus-resultados.csv`, com o BOM e 50 respostas, sem erros na consola.

## Decisões

- **«Correta» só sem tentativas por fazer.** A issue pede a coluna, mas com tentativas por fazer ela dava as respostas da tentativa seguinte (a mesma razão da US_C005). Quando as tentativas acabam, o aluno vê tudo.
- **Separador pelo idioma**, em vez de sempre `,`. Com a configuração portuguesa, o Excel abre um CSV com vírgulas numa só coluna. A linha `sep=;` resolvia, mas faz o Excel ignorar o BOM e estragar os acentos.
- **Datas em UTC** (`AAAA-MM-DD HH:MM`), com o fuso no cabeçalho, sem depender da hora do servidor.
- **Módulo próprio (`exports`)** no mesmo prefixo `/users`, para não chocar com o módulo `users`, onde o Pedro também trabalha.
- O ramo parte da US_C005 (PR #126), porque a issue depende dela e os dois mexem nas mesmas linhas dos README.

## Como verificar

1. Correr os testes:

   ```bash
   cd backend && pytest tests/test_exports.py
   ```

2. Entrar como aluno, abrir <http://localhost:8080/perfil> e carregar em «Exportar CSV». Abrir o ficheiro no Excel: os acentos aparecem certos e cada coluna fica na sua.

## Pendente

- **Botão no histórico:** a página do histórico é da US_C009 (João Crasto). Basta importar `ResultsExportButton`.
