# C009 — Histórico de inscrições e classificações

| | |
|---|---|
| User Story | US_C009 ([issue #100](https://github.com/escobar0304/ProjInter-2-1/issues/100)) |
| Requisitos | UC22 (RF15), UC23 (RF22) |
| Branch | `feature/C009-Historico` |
| Responsável | João Crasto |

## Objetivo

O aluno vê, numa só página, os recursos em que está inscrito e os que já concluiu, com as classificações do diagnóstico e do final.

## O que foi feito

### API

O `GET /api/v1/users/me/enrollments` ([US_C003](C003-Inscricao-Recursos.md)) tem dois campos novos em cada inscrição. Os que já existiam não mudaram.

| Campo | Conteúdo |
|---|---|
| `diagnostic_score` | Classificação da primeira tentativa do diagnóstico, ou `null` se ainda não houver |
| `final_score` | Classificação da primeira tentativa do final, ou `null` se ainda não houver |

Os valores vêm da tabela `attempts` e chegam como texto com duas casas decimais (`"66.67"`), como na [US_C005](C005-Correcao-Questionarios.md). Não há tabelas nem colunas novas.

### Página `/os-meus-recursos`

Pede sessão: sem ela, vai para `/entrar` e volta depois do login.

- **Filtro por estado:** Todos, Por iniciar, Em curso e Concluído, com o número de recursos em cada um.
- **Cada recurso** mostra o nome, o estado, a data de inscrição e a de conclusão, as duas classificações e as ligações para o recurso e para a evolução.
- **Sem inscrições,** a página liga aos recursos formativos.
- **Um recurso que deixou de estar publicado** continua na lista, com as classificações, mas sem ligação à página do recurso, que já não abre.
- **«Exportar CSV»** é o botão da [US_C014](C014-Exportar-CSV.md), que ficou preparado para esta página.

A página está em português e inglês.

### Menu da sessão

«Os meus recursos» aparece no cabeçalho e no menu lateral. No cabeçalho, depende do espaço:

| Largura | Aluno | Manager e Administrador |
|---|---|---|
| Até 1023 px | Menu lateral | Menu lateral |
| 1024 a 1279 px | Só o ícone | Sem ligação |
| A partir de 1280 px | O texto | Só o ícone |

O cabeçalho já transbordava entre 768 e 1023 px. Agora, até 1023 px aparece o menu lateral que já existia no telemóvel.

## Testes e CI

`backend/tests/test_enrollment_history.py` tem 6 testes. As tentativas são submetidas pela API, como faz o aluno:

- `401` sem sessão;
- o estado e as classificações em cada passo: inscrição, diagnóstico, conteúdo e final;
- a segunda tentativa não muda as classificações, e um 0% não se confunde com «sem tentativas»;
- cada inscrição tem as suas classificações;
- cada aluno só vê o seu histórico, mesmo com outro aluno no mesmo recurso;
- arquivar o questionário e o recurso não apaga as classificações.

O CI já existente corre tudo, sem passos novos.

No browser (Chromium), com os dados de exemplo, confirmei:

- as classificações da API iguais às da tabela `attempts`;
- cada filtro, a página sem inscrições e os dois idiomas;
- o erro da API, com «Tentar novamente», e a sessão que termina com a página aberta;
- o axe (WCAG 2.1 A e AA) sem problemas na lista e na página sem inscrições;
- sem scroll horizontal a 375 px, e o cabeçalho sem scroll horizontal de 768 a 1280 px, com nomes de vários tamanhos nos três perfis.

## Decisões

- **Primeira tentativa,** porque é a que conta para medir a evolução. A página di-lo no topo. Todas as tentativas estão no CSV.
- **Estado do questionário ignorado:** as classificações são do aluno e não desaparecem quando o Manager arquiva o questionário.
- **Filtro no browser:** a API já devolve todas as inscrições do aluno.
- **Mesma cache da lista de `/recursos`:** uma inscrição ou um questionário submetido atualiza as duas.

## Como verificar

1. Correr os testes:

   ```bash
   cd backend && pytest tests/test_enrollment_history.py
   ```

2. Entrar como aluno, abrir <http://localhost:8080/recursos> e inscrever-se num recurso. Em «Os meus recursos», aparece «Por iniciar» e «Sem classificação».
3. Responder ao diagnóstico e voltar: aparece «Em curso» e a classificação.
4. Ver o conteúdo, responder ao final e voltar: aparece «Concluído», com as duas classificações.
5. Entrar com outro aluno: o histórico do primeiro não aparece.

## Pendente

- **Cabeçalho das contas de gestão:** entre 1024 e 1279 px não cabe a ligação a «Os meus recursos». A página abre pelo endereço.
- **Ligação à evolução:** dá a página 404 até a US_C007 (Pedro Vale) entrar na `main`.
- **Testes automáticos da página:** na US_C013.
