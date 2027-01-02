# Plano de testes funcionais do percurso do aluno

| | |
|---|---|
| User Story | US_C013 ([issue #104](https://github.com/escobar0304/ProjInter-2-1/issues/104)) |
| Âmbito | Inscrição, questionários de diagnóstico e final, histórico e evolução |
| Testes automáticos | [`frontend/e2e/`](../../frontend/e2e/), com Playwright no Chromium |
| Responsável | João Crasto |

Cada caso é um teste automático com o mesmo código (por exemplo, `Q03`). Corre no CI em cada Pull Request, contra a aplicação arrancada com `docker compose up`. Os cálculos da classificação e dos ganhos têm os seus próprios casos em [`casos-correcao-metricas.md`](casos-correcao-metricas.md) (US_C012).

## Resumo

Execução de 02/01/2027, no CI, contra o `docker compose up` ([execução 53346441311](https://github.com/escobar0304/ProjInter-2-1/actions/runs/53346441311)):

| Área | Casos | Passaram | Falharam | Pendentes |
|---|---|---|---|---|
| Percurso principal | 2 | 2 | 0 | 0 |
| Inscrição | 5 | 5 | 0 | 0 |
| Questionários | 8 | 8 | 0 | 0 |
| Histórico | 8 | 8 | 0 | 0 |
| Evolução | 1 | 0 | 0 | 1 |
| **Total** | **24** | **23** | **0** | **1** |

Além destes casos, a exploração do percurso no browser encontrou [10 defeitos](#defeitos), 3 deles de gravidade média e nenhum que impeça o percurso principal.

## Ambiente e dados

- **Aplicação:** a do `docker compose up`, com os dados de exemplo (US_B016), em <http://localhost:8080>.
- **Browser:** Chromium em `pt-PT`, com uma janela de 1280 × 720.
- **Contas** (palavra-passe `Literacia2026`):

  | Conta | Papel nos testes |
  |---|---|
  | `ana.silva@exemplo.invalid` | Aluna que faz o percurso |
  | `ines.rocha@exemplo.invalid` | Aluna sem inscrições |
  | `marta.ferreira@exemplo.invalid` | Manager, que cria os recursos dos testes |

- **Recurso:** cada caso que precisa de um recurso cria o seu, pela API do backoffice. É um workshop com dois níveis («Conceitos» e «Na prática») e dois questionários. Cada questionário tem 3 perguntas de 2 opções e no máximo 2 tentativas. No fim do teste, o recurso é arquivado.
- **Classificações esperadas,** com 3 perguntas: 0 certas, 0%; 1 certa, 33,33%; 2 certas, 66,67%; 3 certas, 100%.

Nos casos abaixo, «inscrita» e «com o diagnóstico feito» são condições de partida que o teste prepara pela API.

## Percurso principal

| Caso | Requisitos | Passos | Resultado esperado | Resultado |
|---|---|---|---|---|
| P01 | RF12 a RF22 | 1. Entrar como Ana.<br>2. Em «Formação», pesquisar o recurso pelo nome e abri-lo.<br>3. Inscrever-se.<br>4. Responder ao diagnóstico com 1 certa e submeter.<br>5. «Ver o conteúdo», abrir os dois níveis e marcá-los como concluídos.<br>6. Responder ao final com 3 certas.<br>7. Abrir «Os meus recursos». | Inscrição confirmada; «Tiveste 33,33%»; cada nível «Concluído»; «Tiveste 100%» e «Concluíste este recurso.»; no histórico, «Concluído», 33,33% e 100%, com a data de conclusão e a ligação à evolução deste recurso. Tudo sem recarregar a página. | Passou |
| P02 | RF14, RF17, RF21 | 1. Inscrever-se e recarregar a página.<br>2. Responder ao diagnóstico com 2 certas.<br>3. Concluir só o primeiro nível e recarregar. | A inscrição e o nível concluído continuam gravados; o final continua fechado, porque falta um nível. | Passou |

## Inscrição

| Caso | Requisitos | Passos | Resultado esperado | Resultado |
|---|---|---|---|---|
| I01 | RF13 | 1. Em `/recursos`, pesquisar o nome do recurso em minúsculas, com o tipo «Workshop».<br>2. Mudar o tipo para «Webinar». | Primeiro, só aparece esse recurso; depois, «Não foram encontrados recursos.» | Passou |
| I02 | RF12 | 1. Sem sessão, abrir o recurso.<br>2. «Entrar para me inscrever» e iniciar sessão. | Sem sessão, não há «Inscrever-me»; depois de entrar, volta ao mesmo recurso. | Passou |
| I03 | RF14, RF15, RF18 | 1. Inscrever-se.<br>2. «Voltar aos recursos». | «Inscrição confirmada» e o pedido do diagnóstico; nenhum botão abre o conteúdo; em «As minhas inscrições», o recurso aparece uma vez, «Por iniciar». | Passou |
| I04 | RF16 | Inscrita e sem diagnóstico, pedir o conteúdo diretamente à API. | `403 diagnostic_required`. | Passou |
| I05 | RF13 | Abrir `/recursos/ver` com `id=999999999`, `id=abc` e `id=` vazio. | «O recurso não existe.» | Passou |

## Questionários

| Caso | Requisitos | Passos | Resultado esperado | Resultado |
|---|---|---|---|---|
| Q01 | RF14, RF18 | Sem inscrição, abrir o diagnóstico pelo endereço. | «Falta a inscrição», com a ligação ao recurso. | Passou |
| Q02 | RF18, RF20 | 1. Inscrita, abrir o final.<br>2. Fazer o diagnóstico e voltar a abrir o final. | Primeiro, «Falta o diagnóstico», com a ligação; depois, «Falta ver o conteúdo». Nunca mostra as perguntas. | Passou |
| Q03 | RF18 | 1. Responder à pergunta 1, saltar a 2 e responder à 3.<br>2. Rever, «Responder ao que falta» e submeter. | Na revisão, «Falta responder a 1 pergunta.», sem o botão de submeter; depois, abre a pergunta 2 e aceita a submissão. | Passou |
| Q04 | RNF04 | Responder, rever, confirmar e submeter só com Tab, setas, Espaço e Enter. | O foco segue cada pergunta, a revisão e o resultado; a confirmação abre com o foco em «Cancelar». | Passou |
| Q05 | RF19 | 1. Responder ao diagnóstico duas vezes.<br>2. Recarregar a página. | A segunda tentativa começa sem respostas; no fim, «Já não tens mais tentativas.» e as duas classificações na lista. | Passou |
| Q06 | RF21 | 1. Abrir o diagnóstico em dois separadores.<br>2. Submeter num e depois no outro. | Só fica gravada a primeira submissão; o segundo separador mostra esse resultado e avisa. | Passou |
| Q07 | RF21 | 1. Cortar a ligação e submeter.<br>2. Repor a ligação e submeter outra vez. | Aviso de que não foi possível submeter; as respostas continuam na página e a segunda submissão é aceite. | Passou |
| Q08 | RF20 | Responder ao final e ver tudo o que a API envia ao browser. | Nenhuma resposta da API diz qual é a opção certa. | Passou |

## Histórico

| Caso | Requisitos | Passos | Resultado esperado | Resultado |
|---|---|---|---|---|
| H01 | RF12 | Sem sessão, abrir `/os-meus-recursos` e entrar. | Pede a entrada e volta ao histórico. | Passou |
| H02 | RF15, RF22 | Ver o histórico depois da inscrição, do diagnóstico (0 certas) e do final (2 certas). | «Por iniciar», sem classificações; «Em curso», com 0%; «Concluído», com 0% e 66,67%. | Passou |
| H03 | RF22 | Fazer o diagnóstico com 1 certa e outra vez com 3. | O histórico continua com 33,33%, a primeira tentativa. | Passou |
| H04 | RF15 | Filtrar por «Por iniciar», «Concluído» e «Todos». | O recurso por iniciar aparece, desaparece e volta a aparecer. | Passou |
| H05 | RF15 | O Manager arquiva o recurso depois do diagnóstico. | Continua no histórico com 100%, «Recurso indisponível» e sem ligação. | Passou |
| H06 | RF46 | «Exportar CSV» depois de um diagnóstico com 1 certa. | `os-meus-resultados.csv`, com 3 linhas do recurso, `33,33`, as respostas dadas e a coluna «Correta» vazia, porque ainda há uma tentativa. | Passou |
| H07 | RNF24 | 1. A Ana inscreve-se.<br>2. A Inês abre o seu histórico. | «Ainda não tens inscrições.», com a ligação aos recursos. | Passou |
| H08 | RNF05 | Mudar para inglês e voltar ao português. | A página muda de idioma e o `lang` do documento também. | Passou |

## Evolução

| Caso | Requisitos | Passos | Resultado esperado | Resultado |
|---|---|---|---|---|
| E01 | RF22 | Depois do P01, abrir a evolução do recurso. | O gráfico mostra 33,33% no diagnóstico e 100% no final. | Pendente: a página é da US_C007 ([#98](https://github.com/escobar0304/ProjInter-2-1/issues/98)), que ainda não está na `main` |

## Exploração no browser

Os casos acima confirmam o comportamento documentado. Para encontrar o que eles não preveem, o percurso foi também explorado com scripts de Playwright, a 02/01/2027, em ambiente local (API e site estático, sem Docker), em quatro áreas:

- **Inscrição:** pesquisa e filtros, paginação, endereços inválidos, duplo clique, recursos sem níveis ou sem questionários e recursos arquivados a meio.
- **Questionários:** várias tentativas, separadores simultâneos, falhas de rede, sessão terminada e alterações do Manager a meio.
- **Histórico:** estados, filtros, coerência com a base de dados, CSV nos dois idiomas e troca de aluno.
- **Condições transversais:** ecrãs de 320 e 375 px, só teclado, inglês e axe (WCAG 2.1 A e AA).

Cada defeito foi reproduzido uma segunda vez, com um script escrito de novo, antes de passar a issue.

**Não testado:** Firefox e Safari, a abertura do CSV no Excel e a transferência de um ficheiro de apoio real, por não haver ficheiros nos dados de exemplo.

## Defeitos

| Issue | Defeito | Gravidade | Onde | Estado |
|---|---|---|---|---|
| [#135](https://github.com/escobar0304/ProjInter-2-1/issues/135) | Com a sessão expirada, abrir um questionário ou o histórico leva ao início sem aviso | Média | US_B006 | Aberto |
| [#136](https://github.com/escobar0304/ProjInter-2-1/issues/136) | Menu lateral sem scroll: com o telemóvel deitado não se chega a «Sair» | Média | Cabeçalho | Aberto |
| [#137](https://github.com/escobar0304/ProjInter-2-1/issues/137) | Um endereço comprido cria scroll horizontal no telemóvel, nos recursos e nos questionários | Média | US_C003, US_C004 | Aberto |
| [#138](https://github.com/escobar0304/ProjInter-2-1/issues/138) | Com dois separadores, um mostra o nome de um aluno e os dados de outro | Baixa | US_B006 | Aberto |
| [#139](https://github.com/escobar0304/ProjInter-2-1/issues/139) | Se «Marcar como concluído» falhar, o conteúdo do nível desaparece | Baixa | US_C003 | Aberto |
| [#140](https://github.com/escobar0304/ProjInter-2-1/issues/140) | «Exportar CSV» com a sessão terminada falha sem mensagem | Baixa | US_C014 | Aberto |
| [#141](https://github.com/escobar0304/ProjInter-2-1/issues/141) | O aviso de que não foi possível mudar de idioma não se vê no ecrã | Baixa | US_C019 | Aberto |
| [#142](https://github.com/escobar0304/ProjInter-2-1/issues/142) | O título do separador do questionário fica no idioma errado a partir da segunda visita | Baixa | US_C019 | Aberto |
| [#143](https://github.com/escobar0304/ProjInter-2-1/issues/143) | O botão de fechar do menu lateral chama-se «Close» em português | Baixa | Cabeçalho | Aberto |
| [#144](https://github.com/escobar0304/ProjInter-2-1/issues/144) | Em inglês, os níveis por traduzir não estão marcados como texto em português | Baixa | US_C003 | Aberto |

Quando um defeito é corrigido, o Pull Request leva `Closes #N`, e a coluna «Estado» passa a ligar a esse Pull Request.

Não são defeitos, mas a equipa pode querer melhorar: a pesquisa distingue acentos («nutricao» não encontra «Nutrição»); ao voltar de um recurso, a lista perde a pesquisa; e, ao abrir o menu lateral com o teclado, o foco começa em «Sair».

## Repetir os testes

Com o `docker compose up` ativo:

```bash
cd frontend
npm ci
npx playwright install chromium
npm run test:e2e
```

Um só caso: `npm run test:e2e -- -g Q03`. Quando um teste falha no CI, o artefacto `relatorio-playwright` tem a captura de ecrã e todos os passos.
