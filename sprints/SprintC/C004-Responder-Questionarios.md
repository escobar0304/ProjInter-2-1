# C004 — Responder aos questionários de diagnóstico e final

| | |
|---|---|
| User Story | US_C004 ([issue #95](https://github.com/escobar0304/ProjInter-2-1/issues/95)) |
| Branch | `feature/C004-Responder-Questionarios` |
| Responsável | João Crasto |

## Objetivo

Permitir ao aluno responder ao questionário de diagnóstico antes do conteúdo e ao final depois dele, e ver logo a classificação (UC25 e UC27, RF18 a RF20). A correção, o registo e a ordem do recurso já estavam na [US_C005](C005-Correcao-Questionarios.md). Esta US acrescenta a leitura das perguntas e a página.

## O que foi feito

### API

`GET /api/v1/questionnaires/<id>`, no módulo `backend/app/questionnaires/` (US_C002), num blueprint novo sem permissões de backoffice.

| Caso | Resposta |
|---|---|
| Questionário publicado de um recurso publicado | `200` com o tipo, o máximo de tentativas, o recurso (`id` e nome), os textos, as perguntas e as opções, por ordem |
| Rascunho, arquivado, recurso por publicar ou id que não existe | `404 not_found` |
| Sem sessão | `401 unauthorized` |

- Os textos vêm nos dois idiomas, em `translations`, como no backoffice. Sem tradução em inglês, só vem o português.
- `diagnostic_id` é o diagnóstico publicado do mesmo recurso, ou `null`. Serve para a página do final ligar ao diagnóstico em falta.
- **A opção correta nunca sai** (T27 do STRIDE). A resposta tem modelos próprios, em vez dos do backoffice com um campo a menos: um campo novo no backoffice não chega ao aluno por engano.

### Página `/questionarios/responder?id=<questionário>`

Segue os ecrãs 08 e 09 do protótipo (US_B001). Pede sessão: sem ela, vai para `/entrar` e volta ao mesmo questionário depois do login.

1. **Antes das perguntas,** pede `GET .../attempts`. Se o aluno não puder responder, diz porquê e mostra a ligação para o que falta:

   | `blocked_reason` | O que mostra | Ligação |
   |---|---|---|
   | `not_enrolled` | Falta a inscrição | Página do recurso |
   | `diagnostic_required` | Falta o diagnóstico | O questionário de diagnóstico |
   | `content_required` | Falta ver o conteúdo | Página do recurso |
   | `no_attempts_left` | O resultado da última tentativa e a lista de todas | Recurso e evolução |

2. **Perguntas,** uma de cada vez, com «Pergunta 3 de 10», a barra e a percentagem. Pode-se avançar sem responder e voltar atrás.
3. **Revisão,** com todas as respostas e «Mudar» em cada uma. Se faltar alguma, o botão leva às perguntas por responder; se não, «Submeter respostas» pede a confirmação.
4. **Resultado:** classificação, certas e total, as tentativas feitas e as que faltam, a ligação à evolução e, se ainda houver tentativas, «Responder outra vez».

**Quando a submissão falha,** as respostas continuam na página:

| Caso | O que acontece |
|---|---|
| `409 attempt_conflict` (duplo clique ou dois separadores) | Volta a pedir as tentativas e mostra o resultado que ficou gravado, com um aviso |
| Outro `409` | Volta a pedir as tentativas, avisa que as respostas não ficaram gravadas e mostra o que falta |
| A ligação cai ou a API falha | Pede as tentativas: se a resposta se perdeu depois de gravar, mostra o resultado; se não, pede para submeter outra vez. O `attempt_number` é o mesmo, por isso nunca fica gravada duas vezes |
| `422` (o Manager mudou ou acrescentou uma pergunta entretanto) | Volta a pedir as perguntas e assinala as que ficaram sem resposta |
| A sessão terminou (30 minutos sem pedidos) | Liga à entrada noutro separador, para voltar e submeter sem perder nada |

**Teclado, leitor de ecrã e telemóvel (RNF01, RNF04):**

- as opções são `radio` nativos com `label` e `fieldset`: Tab entra no grupo, as setas mudam a escolha e Enter avança;
- o foco segue a pergunta, a revisão, o erro e o resultado, e é sempre visível;
- as opções e os botões têm pelo menos 44 px de altura, e a página não tem scroll horizontal a 320 px.

**Idiomas:** mudar de idioma a meio não perde as respostas. Uma pergunta sem tradução aparece em português, com um aviso.

### Alterações noutros sítios

- **Pré-visualização do backoffice (US_C002):** usa agora o mesmo cartão da pergunta que a página do aluno, para as duas não ficarem diferentes.
- **`RequireSession`:** guarda também os parâmetros do endereço. Sem isso, depois do login, a página abria sem o `?id=`.
- **`useSession`:** com sessão, deixa de voltar a perguntar quem é o utilizador quando a rede regressa. Se a sessão tivesse expirado, a página fechava-se e as respostas perdiam-se.
- **`lib/navigation.ts`:** os endereços do recurso (US_C003), do questionário e da evolução (US_C007), num só sítio.

## Testes e CI

`backend/tests/test_questionnaires_answer.py` tem 20 testes novos, e a suite do backend passa de 333 para 353. Cobrem:

- `401` sem sessão e `404` para rascunhos, arquivados, recursos por publicar e ids que não existem;
- a ordem das perguntas e das opções, os dois idiomas e o `diagnostic_id`;
- a opção correta, de duas formas: a resposta só tem os campos de uma lista fechada, em qualquer perfil, e não muda quando se troca a opção correta na base de dados;
- o percurso completo: ler as perguntas, submeter com os ids recebidos e voltar a pedir as tentativas.

O CI já corre estes testes, sem passos novos. Os testes da submissão estão na US_C005.

### Verificação no browser

Corri doze fluxos com o Playwright, contra a API e o site estático, com as inscrições criadas na base de dados:

- o percurso do diagnóstico ao final, com o diagnóstico respondido só com o teclado;
- dois separadores, falha da rede antes e depois de gravar, e sessão terminada, também com a rede a cair e a voltar;
- alterações a meio: uma pergunta mudada, uma acrescentada, o máximo de tentativas reduzido e o conteúdo que volta a faltar;
- telemóvel a 320 px, em inglês, e resultado no tema escuro;
- endereços inválidos e a pré-visualização do backoffice.

Passaram todos, sem erros na consola, sem problemas no axe (WCAG 2.1 A e AA) e sem `is_correct` em nenhuma resposta recebida pela página. Os testes automáticos destes fluxos entram na US_C013.

## Decisões

- **As perguntas são dadas a qualquer conta com sessão,** mesmo sem inscrição. A ordem do recurso é garantida na página e, sobretudo, no `POST` da US_C005, que recusa a submissão. Consequência aceite: quem chamar a API diretamente pode ler as perguntas do final antes do conteúdo, mas nunca as respostas certas.
- **Uma pergunta de cada vez,** como no protótipo, com a revisão que o UC27 propõe.
- **Os dois idiomas no mesmo pedido,** em vez de `?lang=`, para a mudança de idioma não voltar a pedir as perguntas.
- **O resultado não diz que perguntas estavam certas,** como ficou decidido na US_C005.
- **As respostas não ficam guardadas antes de submeter.** A página avisa disso, como no protótipo.

## Para as US seguintes

- **US_C003 (Pedro Vale):** a página do recurso fica em `/recursos/detalhe?id=<recurso>`, como no ADR-0006. Para abrir um questionário, usar `questionnairePath(id)`, de `lib/navigation.ts`. O critério «o conteúdo só abre depois do diagnóstico» é da API dos conteúdos (`403`, ponto 3 da issue #94).
- **US_C007 (Pedro Vale):** o resultado liga a `/evolucao?recurso=<recurso>`. Se o endereço mudar, basta alterar `progressPath`.
- **US_C013:** os doze fluxos acima são a base dos testes com Playwright.

## Como verificar

1. Correr os testes:

   ```bash
   cd backend && pytest tests/test_questionnaires_answer.py tests/test_attempts.py
   ```

2. `docker compose up --build`, entrar em <http://localhost:8080/entrar> como `ana.silva@exemplo.invalid` (palavra-passe `Literacia2026`).
3. Abrir <http://localhost:8080/questionarios/responder?id=1>: sem inscrição, a página diz o que falta.
4. Enquanto a US_C003 não estiver na `main`, criar a inscrição na base de dados:

   ```bash
   docker compose exec db psql -U plataforma -d plataforma -c \
     "INSERT INTO enrollments (user_id, training_resource_id)
      SELECT u.id, q.training_resource_id FROM users u, questionnaires q
      WHERE u.email = 'ana.silva@exemplo.invalid' AND q.id = 1"
   ```

5. Atualizar a página, responder, saltar uma pergunta de propósito, rever e submeter.
6. Abrir <http://localhost:8080/questionarios/responder?id=2>: o final pede para ver o conteúdo.
7. No separador «Network» do browser, confirmar que nenhuma resposta tem `is_correct`.

## Pendente

- **Ligações ao recurso e à evolução:** dão a página 404 até a US_C003 e a US_C007 entrarem na `main`.
- **«O conteúdo só abre depois do diagnóstico»:** a parte do conteúdo depende da US_C003.
- **Badge e certificado no resultado:** na US_C008.
- **Testes automáticos do frontend:** na US_C013.
