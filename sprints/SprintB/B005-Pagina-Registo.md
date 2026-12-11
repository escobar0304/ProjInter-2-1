# B005 — Página de registo com consentimento parental

| | |
|---|---|
| User Story | US_B005 ([issue #44](https://github.com/escobar0304/ProjInter-2-1/issues/44)) |
| Branch | `feature/B005-Pagina-Registo` |
| Responsável | João Crasto |

## Objetivo

Implementar o UC01 Register User no frontend, com o pedido de consentimento parental para menores (UC03), segundo o [fluxograma do registo](../../docs/bpmn/registo-utilizador.md) e o protótipo da US_B001 (ecrãs 01 e 02).

## O que foi feito

- Página `/registo` em [`frontend/src/app/registo/`](../../frontend/src/app/registo/page.tsx), com o formulário e o ecrã de conta criada.
- Campos do modelo relacional (tabela `users`): nome, email, palavra-passe, data de nascimento, ano de escolaridade (7.º a 12.º), género (opcional), idioma e aceitação da política de privacidade.
- Caminho do Minor: quando a data de nascimento indica menos de 18 anos (D02), aparece o bloco do encarregado de educação, com a explicação e o campo do email.
- Validação no cliente com zod ([`src/lib/auth.ts`](../../frontend/src/lib/auth.ts)):

  | Campo | Regra |
  |---|---|
  | Nome | Obrigatório, até 100 caracteres |
  | Email | Obrigatório, formato válido, até 254 caracteres |
  | Palavra-passe | 8 a 128 caracteres, com pelo menos uma letra e um número |
  | Data de nascimento | Obrigatória, data válida, não pode ser no futuro (P7) |
  | Ano de escolaridade | Obrigatório, do 7.º ao 12.º |
  | Email do encarregado de educação | Obrigatório para um Minor (RF03, E3), formato válido e diferente do email do User (P7) |
  | Política de privacidade | Tem de ser aceite (RNF22, P7) |

- Mensagens de resultado:
  - email já registado (P2): erro no campo do email, com a ligação para entrar e a indicação de que a palavra-passe se recupera na página de entrada;
  - conta criada: os passos que faltam para a Account Activation (verificar o email e, para um Minor, a autorização do encarregado de educação), com os endereços e os prazos (24 horas e 7 dias).
- Pedido com `useMutation` (`useRegister`) e resposta validada com zod. O corpo do pedido usa os nomes das colunas (`birth_date`, `school_year`, `guardian_email`...), e os erros da API por campo aparecem junto ao campo certo.
- Serviço simulado em [`src/mocks/auth/`](../../frontend/src/mocks/auth/README.md), com contas de demonstração, enquanto o endpoint da US_B010 não existir.
- Componentes shadcn/ui `native-select`, `checkbox` e `alert`. O `Alert` ganhou as variantes `info`, `success`, `warning` e `destructive` com os pares de cor do guia de estilo.
- Componentes partilhados com a página de login: `FormField` (etiqueta, ajuda e erro ligados por `aria-describedby`) e `PasswordInput` (botão para mostrar a palavra-passe).

## Decisões

- **Contrato do endpoint.** `POST /api/v1/auth/register`, na base `/api/v1` do ADR-0005. Resposta 201 com `email`, `account_status`, `is_minor` e `guardian_email`. Erros no formato comum: `409 email_in_use` no campo `email` e `422` com o campo em causa. A US_B010 segue este contrato.
- **Serviço simulado só em desenvolvimento.** No `npm run dev` está ligado por omissão e `NEXT_PUBLIC_AUTH_MOCK=false` passa a usar a API. Um build de produção usa sempre a API, para nunca registar contas falsas por engano, a não ser que se defina `NEXT_PUBLIC_AUTH_MOCK=true` (ex.: uma demonstração sem backend). As respostas simuladas passam pelos mesmos schemas zod da API.
- **Sem biblioteca de formulários.** O formulário usa estado do React e o schema zod. Os erros aparecem depois da primeira tentativa de envio e atualizam-se enquanto a pessoa corrige; o foco vai para o primeiro campo com erro.
- **Lista de seleção nativa** para o ano, o género e o idioma: abre o seletor do sistema no telemóvel e funciona com teclado e leitores de ecrã sem código extra.
- **Ano de escolaridade obrigatório**, porque o RF01 o inclui e os indicadores comparam grupos por ano (RF39, RF41). As contas de Manager e de Administrator são criadas no backoffice.
- **Resumo da política de privacidade no próprio formulário**, num bloco que abre e fecha, porque a página da política (UC19) ainda não existe.

## Como verificar

Na pasta `frontend/`, com `npm run dev`, abrir <http://localhost:3000/registo>:

1. Enviar o formulário vazio: cada campo obrigatório mostra o erro e o foco vai para o nome.
2. Indicar uma data de nascimento com menos de 18 anos: aparece o bloco do encarregado de educação. Com o mesmo email do User, aparece o erro «tem de ser diferente».
3. Registar com `ana.silva@exemplo.pt`: aparece «Este email já está registado» no campo do email.
4. Registar com um email novo: aparece o ecrã de conta criada, com dois passos para um adulto e três para um Minor.
5. Percorrer o formulário só com o teclado, em desktop e a 360 px.

`npm run lint`, `npm run typecheck`, `npm run format:check` e `npm run build` passam sem erros.

## Pendente

- Ligar ao endpoint real quando a US_B010 estiver no `main` (`NEXT_PUBLIC_AUTH_MOCK=false`).
- Reenvio do email de confirmação, que depende do Email Service (Sprint C). A página de verificação do email (UC04) foi feita com a US_B010: ver [B010-API-Registo](B010-API-Registo.md#frontend-página-de-verificação-do-email-fim-do-fluxo-da-us_b005).
- Textos em inglês (RNF05), com o resto da interface.
