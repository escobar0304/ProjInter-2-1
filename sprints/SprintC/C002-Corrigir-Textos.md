# C002 — Corrigir os textos de um questionário com tentativas

| | |
|---|---|
| User Story | US_C002 ([issue #93](https://github.com/escobar0304/ProjInter-2-1/issues/93)), decisão da equipa depois da revisão |
| Branch | `feature/C002-Corrigir-Textos` |
| Responsável | Diogo Escobar |

## Objetivo

Na US_C002, um questionário com tentativas ficava todo bloqueado: uma gralha numa pergunta só se resolvia arquivando o questionário, e o recurso ficava sem ele. A equipa escolheu a opção B do [documento da US_C002](C002-Admin-Questionarios.md#decidido-em-equipa-versão-nova-de-um-questionário-com-tentativas): com tentativas, os textos corrigem-se, e o resto continua bloqueado. Não muda o schema.

## O que foi feito

### API

`PATCH /api/v1/admin/questions/<id>` num questionário com tentativas:

- **Aceita:** o enunciado e os textos das opções, em português e em inglês (também acrescentar ou apagar a tradução inglesa).
- **Recusa com `409 questionnaire_has_attempts`:** mudar a ordem da pergunta, acrescentar, apagar ou trocar a ordem das opções e mudar a resposta correta. As opções têm de vir com os mesmos ids, pela mesma ordem e com a mesma correta.
- Acrescentar e apagar perguntas continua recusado, com uma mensagem que diz que só os textos se corrigem.
- Cada correção fica na auditoria como `question.text_fix`, separada de `question.update`.

### Página

- Com tentativas, o aviso diz o que está bloqueado e o que se pode corrigir.
- Cada pergunta tem só «Corrigir textos». O formulário abre sem «Remover», sem «Acrescentar opção» e com a resposta correta fixa.

## Testes e CI

- `test_questions_with_attempts_are_locked`: passa a verificar também trocar a ordem das opções e acrescentar uma opção, e deixa de recusar a mudança do enunciado.
- `test_texts_can_be_fixed_with_attempts`: corrige o enunciado (com inglês) e o texto de uma opção; os ids, a ordem e a correta ficam iguais, e a auditoria regista `question.text_fix`.
- `test_text_fix_with_attempts_keeps_the_portuguese_text`: o texto em português continua obrigatório.

Os testes da US_C002 passam de 47 para 49. No browser, com os dados de exemplo (um diagnóstico com 88 tentativas), corrigi o enunciado de uma pergunta, vi a mensagem «Textos corrigidos.» e repus o texto original, sem erros na consola.

## Decisões

- **O sistema não distingue uma gralha de uma mudança de sentido.** Por exemplo, trocar os textos de duas opções equivale a mudar a resposta correta, e a API não o consegue impedir. Fica à responsabilidade do Manager, e a auditoria regista cada correção (`question.text_fix`).
- **Os textos do questionário (título e descrição) já eram editáveis com tentativas** na US_C002. Não mudaram.

## Como verificar

1. Entrar como `marta.ferreira@exemplo.invalid` e abrir os questionários de um recurso dos dados de exemplo com tentativas.
2. «Corrigir textos» numa pergunta, mudar o enunciado e guardar.
3. Correr os testes:

   ```bash
   cd backend && pytest tests/test_admin_questionnaires.py
   ```

## Pendente

Nada.
