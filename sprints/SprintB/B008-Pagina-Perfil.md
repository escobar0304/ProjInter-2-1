# B008 — Página de perfil

| | |
|---|---|
| User Story | US_B008 ([issue #47](https://github.com/escobar0304/ProjInter-2-1/issues/47)) |
| Branch | `feature/B008-Pagina-Perfil` |
| Responsável | Pedro Vale |

## Comportamento

A página `/perfil` reutiliza `RequireSession` e `useSession` da US_B006. Consulta `GET /api/v1/users/me` e guarda os campos autorizados por `PATCH /api/v1/users/me`, com `apiFetch`, TanStack Query, validação zod e o token CSRF existente.

O formulário permite alterar nome, ano de escolaridade, género e idioma preferido. Email e data de nascimento aparecem apenas para leitura, conforme o contrato da [US_B012](B012-API-Perfil.md). A fotografia é apresentada quando a API a fornece, com iniciais como alternativa. A atualização de fotografia aguarda um endpoint próprio.

Um ano de escolaridade ainda não indicado é conservado sem enviar um valor vazio à API. Ao guardar, o nome é atualizado no cabeçalho através da cache partilhada da sessão. Erros de validação aparecem junto do campo e mantêm os valores introduzidos. Pedidos sem sessão válida atualizam o estado da sessão e ativam o redirecionamento da área reservada.

## Verificação

1. Em `frontend/`, executar `npm run lint`, `npm run typecheck`, `npm run format:check` e `npm run build`.
2. Arrancar o backend e a base de dados com os [dados de exemplo](B016-Dados-Exemplo.md). Em desenvolvimento do frontend, usar `NEXT_PUBLIC_AUTH_MOCK=false` para ligar a sessão à API Flask.
3. Sem sessão, abrir `/perfil` e confirmar o redirecionamento para entrar. Iniciar sessão como `ana.silva@exemplo.invalid`, com a palavra-passe de demonstração indicada na B016.
4. Alterar o nome, o ano de escolaridade ou o género. Guardar e recarregar a página para confirmar a persistência. Verificar a atualização do nome na navegação.
5. Tentar guardar o nome vazio. Confirmar a mensagem junto do campo e o foco no nome. Confirmar também que email e data de nascimento são apenas de leitura.
6. Verificar a navegação por teclado e a apresentação a 360, 1280 e 1920 px, sem deslocamento horizontal.

A verificação no navegador usou o export estático e a API real sobre uma base PostgreSQL descartável. Confirmou redirecionamento, CSRF, campos protegidos, persistência, erro por campo e adaptação ao telemóvel.
