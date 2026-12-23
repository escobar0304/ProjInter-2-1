# C002 — Gestão dos questionários de diagnóstico e final

| | |
|---|---|
| User Story | US_C002 ([issue #93](https://github.com/escobar0304/ProjInter-2-1/issues/93)) |
| Branch | `feature/C002-Admin-Questionarios` |
| Responsável | João Crasto |

## Objetivo

Permitir ao Manager criar e gerir o questionário de diagnóstico e o questionário final de cada recurso: perguntas, opções de resposta e resposta correta (UC39, RF29). Estes questionários são a base da resposta dos alunos (US_C004), da correção (US_C005) e das métricas (US_C006).

## O que foi feito

### API

O módulo novo `backend/app/questionnaires/` segue a organização do ADR-0007 e o padrão da US_C001. Os endpoints ficam em `/api/v1/admin` e exigem a permissão `questionnaire.manage`, que têm o Manager e o Administrator. Sem sessão, a resposta é `401`; com outro perfil, é `403`.

| Pedido | Resposta |
|---|---|
| `GET /resources/<id>/questionnaires` | Os questionários do recurso (no máximo dois), completos |
| `POST /resources/<id>/questionnaires` | `201` com o questionário criado, ou `409 questionnaire_exists` se o recurso já tiver um desse tipo |
| `GET /questionnaires/<id>` | Questionário com os textos, as perguntas e as opções |
| `PATCH /questionnaires/<id>` | Altera os textos, o máximo de tentativas ou o estado (publicar, arquivar, voltar a rascunho) |
| `DELETE /questionnaires/<id>` | `200` com `{"id", "result": "deleted"}`, ou `409` se já tiver tentativas |
| `POST /questionnaires/<id>/questions` | `201` com o questionário; a pergunta fica no fim |
| `PATCH /questions/<id>` | Altera o enunciado, as opções ou a posição, e devolve o questionário |
| `DELETE /questions/<id>` | Apaga a pergunta, renumera as outras e devolve o questionário |

As opções vão com a sua pergunta. Exemplo de uma pergunta nova:

```json
{
  "translations": {
    "pt": { "statement": "Quantas horas deves dormir por noite?" },
    "en": { "statement": "How many hours should you sleep?" }
  },
  "options": [
    { "is_correct": false, "translations": { "pt": { "text": "Cinco" } } },
    { "is_correct": true, "translations": { "pt": { "text": "Entre oito e dez" } } }
  ]
}
```

Num `PATCH`, a lista `options` substitui a atual: uma opção com `id` é alterada, uma sem `id` é criada e as que não vierem são apagadas. A ordem é a da lista. Em `translations`, cada idioma enviado substitui o anterior por inteiro, e `null` remove o inglês.

Cada questionário traz ainda:

- `attempt_count`: o número de tentativas já registadas;
- `publish_issues`: o que falta para o publicar, com a mensagem e a pergunta em causa.

### Regras

- **Publicar** exige pelo menos uma pergunta, e em cada pergunta pelo menos duas opções e exatamente uma correta. Se falhar, a resposta é `409`, com a mensagem e o campo:

  | Código | Campo | Mensagem |
  |---|---|---|
  | `no_questions` | `questions` | O questionário precisa de pelo menos uma pergunta. |
  | `too_few_options` | `questions.1.options` | A pergunta 2 precisa de pelo menos duas opções de resposta. |
  | `no_correct_option` | `questions.1.options` | A pergunta 2 não tem a resposta correta assinalada. |

- **Rascunho:** pode ficar incompleto. As regras só se aplicam ao publicar.
- **Com tentativas:** as perguntas, as opções, a ordem e a resposta correta ficam bloqueadas, em qualquer estado (`409 questionnaire_has_attempts`); só os textos se corrigem. O questionário também não se apaga: arquiva-se.
- **Auditoria:** cada alteração fica em `audit_events`, com o autor (RNF34). As ações são `questionnaire.create`, `update`, `publish`, `unpublish`, `archive` e `delete`, e `question.create`, `update` e `delete`. Os textos não ficam na auditoria.

### Página `/admin/recursos/questionarios?id=<recurso>`

Abre-se com «Gerir questionários», no editor do recurso. Tem um separador para o diagnóstico e outro para o final, com o estado de cada um.

- **Dados:** título, descrição e máximo de tentativas, em português e inglês.
- **Perguntas:** criar, editar, apagar e mudar a ordem. A opção correta tem um ícone e a palavra «Correta», para a cor não ser a única pista (RNF04). Cada pergunta diz se a tradução em inglês está completa.
- **O que falta para publicar** aparece no topo e junto de cada pergunta. «Publicar» num questionário incompleto diz porquê e leva o foco para a pergunta em causa.
- **Confirmação** antes de publicar, passar a rascunho, arquivar e apagar.
- **Erros da API** junto do campo, por exemplo na opção em causa.
- **Pré-visualização** como no protótipo (US_B001): uma pergunta de cada vez, sem a resposta correta, em português ou em inglês. Nada é gravado.
- **Com tentativas,** a página explica o bloqueio e cada pergunta só tem «Corrigir textos». Se um aluno responder enquanto o Manager edita, a API recusa e a página passa a mostrar o bloqueio.
- **Duas pessoas a editar ao mesmo tempo:** se a pergunta, a opção ou o questionário já não existir, ou se o questionário já tiver sido criado, a página diz o que aconteceu e mostra os dados atuais.
- **Teclado:** depois de cada ação, o foco vai para o elemento seguinte e não se perde (RNF04).

O código está em:

- `components/admin/questionnaires-admin.tsx`, `question-form.tsx` e `questionnaire-preview.tsx`;
- `lib/questionnaires.ts` e `hooks/use-questionnaires.ts`.

### Testes e CI

`backend/tests/test_admin_questionnaires.py` tem 47 testes novos, e a suite do backend passa de 247 para 294. Cobrem:

- permissões em todos os endpoints: `401` sem sessão, `403` para `registered_user` e para um Manager sem `questionnaire.manage`, e `200` para Manager e Administrator;
- CRUD dos questionários, perguntas e opções, com a ordem e os limites;
- cada regra de publicação, a partir de rascunho e de arquivado, e a edição de um questionário publicado;
- o bloqueio com tentativas em todos os estados, e também com uma tentativa a ser gravada nesse momento;
- textos em português e inglês, e auditoria.

O CI já corre estes testes, sem passos novos.

### Verificação no browser

Corri os fluxos com o Playwright, contra a API e os dados de exemplo: criar o diagnóstico, tentar publicá-lo incompleto, corrigir, pré-visualizar nos dois idiomas, publicar, registar uma tentativa a meio de uma edição, arquivar, e criar e apagar o final. Repeti os casos de duas pessoas a editar ao mesmo tempo, de falha da rede e de foco do teclado. Também verifiquei a página em inglês, a 375 px (sem scroll horizontal), com o axe (WCAG 2.1 A e AA) e com a conta de uma aluna, que não tem acesso. Passou tudo, sem erros na consola.

## Decisões

- **Um questionário publicado e ainda sem tentativas pode ser editado,** desde que continue válido. Uma alteração que o deixe incompleto é recusada com `409` e nada fica gravado.
- **Com tentativas, o título, a descrição, o máximo de tentativas e o estado continuam editáveis,** e também os textos das perguntas e das opções (ver a decisão abaixo). Não mudam as classificações. O modelo de domínio só proíbe mudar as perguntas e as respostas corretas.
- **O máximo de tentativas escolhe-se no editor,** de 1 a 10, com 2 por omissão (D01, D04).
- **As opções gravam-se com a pergunta,** sem endpoints próprios. A resposta correta muda de uma opção para outra num só pedido, sem passar por um estado inválido.
- **As posições são sempre seguidas,** a começar em 1, para a US_C004 mostrar «Pergunta 3 de 10». Cada pergunta tem no máximo 10 opções.
- **A verificação das tentativas resiste a pedidos simultâneos.** Cada alteração bloqueia a linha do questionário, de que uma tentativa nova também precisa.

### Decidido em equipa: versão nova de um questionário com tentativas

O ponto 3 da issue fala em «criar uma versão nova ou arquivar». O `schema.sql` só permite um diagnóstico e um final por recurso (`UNIQUE (training_resource_id, type)`), e um arquivado também conta. Por isso, hoje um questionário com tentativas pode ser arquivado, mas não substituído. O schema e os modelos não foram alterados. As opções são:

| Opção | O que muda | A favor | Contra |
|---|---|---|---|
| **A. Arquivar e criar outro** | O `UNIQUE` passa a um índice único parcial que ignora os arquivados. Como um `WHERE` não consulta outra tabela, precisa de uma coluna nova (por exemplo, `archived_at`) ou do ID do estado. | Os resultados antigos ficam intactos e o Manager pode corrigir uma pergunta errada. | Muda o schema, o modelo e o dicionário de dados. As métricas têm de decidir como tratar um aluno com o diagnóstico de uma versão e o final de outra. |
| **B. Corrigir só gralhas** | Com tentativas, os textos passam a ser editáveis; as opções, a ordem e a resposta correta continuam bloqueadas. | Não muda o schema. Resolve o caso mais comum. | O sistema não distingue uma gralha de uma mudança de sentido: fica à responsabilidade do Manager, com registo na auditoria. |
| **C. Manter o bloqueio** | Nada. | Já está feito e é o mais seguro para as métricas. | Uma pergunta errada só se resolve arquivando o questionário, e o recurso fica sem ele. |

**A equipa escolheu a opção B**, por esta ser a última sprint e não obrigar a mudar o schema. Com tentativas, também se pode acrescentar ou corrigir a tradução em inglês. Está feita em [`C002-Corrigir-Textos.md`](C002-Corrigir-Textos.md).

## Para as US seguintes

- **US_C004:** só deve mostrar questionários `published` e nunca enviar `is_correct` ao aluno antes da submissão (T27 do STRIDE). Um texto sem inglês mostra-se em português.
- **US_C005:** ao gravar uma tentativa, ler o questionário com `SELECT … FOR SHARE` antes de calcular a classificação. Assim, o Manager não muda a resposta correta entre o cálculo e a gravação.

## Como verificar

1. `docker compose up --build`, abrir <http://localhost:8080/entrar> e entrar como `marta.ferreira@exemplo.invalid` (palavra-passe `Literacia2026`).
2. Em «Administração» → «Recursos formativos», criar um recurso e abrir «Gerir questionários».
3. Criar o diagnóstico e carregar em «Publicar» sem perguntas: a página diz o que falta.
4. Acrescentar uma pergunta sem assinalar a correta e tentar publicar. Depois corrigir, pré-visualizar e publicar.
5. Abrir os questionários de um dos recursos dos dados de exemplo, que já têm tentativas: as perguntas estão bloqueadas e não há «Apagar».
6. Entrar como `ana.silva@exemplo.invalid` e confirmar que a página está fechada.
7. Correr os testes:

   ```bash
   cd backend && pytest tests/test_admin_questionnaires.py
   ```

## Pendente

- ~~**Versão nova de um questionário com tentativas.**~~ A equipa escolheu corrigir só os textos: ver [`C002-Corrigir-Textos.md`](C002-Corrigir-Textos.md).
- ~~**Publicar um recurso sem questionários.**~~ A equipa decidiu não bloquear e avisar no editor do recurso (branch `feature/C001-Aviso-Questionarios`).
- ~~**Pedidos fora do normal em toda a API.**~~ Corrigido nas partes comuns da API (branch `feature/C002-Pedidos-Invalidos`).
- **Testes do frontend:** entram na US_C013.
