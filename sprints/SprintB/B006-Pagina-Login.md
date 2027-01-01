# B006 — Página de login e estado da sessão

| | |
|---|---|
| User Story | US_B006 ([issue #45](https://github.com/escobar0304/ProjInter-2-1/issues/45)) |
| Branch | `feature/B006-Pagina-Login` |
| Responsável | João Crasto |

## Objetivo

Permitir o início e o fim de sessão (UC07 e UC09) com a sessão em cookie do Flask ([ADR-0003](../../docs/arquitetura/ADR-0003-autenticacao-sessao-cookie.md)), mostrar a navegação de quem tem sessão e proteger as rotas reservadas.

## O que foi feito

- Página `/entrar` segundo o protótipo da US_B001 (ecrãs 03 a 05): email, palavra-passe com o botão «Mostrar», ligação para recuperar a palavra-passe e para o registo.
- Mensagens para cada resposta do login:

  | Resposta da API | Mensagem |
  |---|---|
  | `401 invalid_credentials` | «Email ou palavra-passe incorretos», igual para um email que não existe |
  | `403 email_not_verified` | Conta por ativar: falta confirmar o email |
  | `403 consent_pending` | Conta por ativar: falta a autorização do encarregado de educação |
  | `403 account_suspended` / `account_deactivated` | Conta não ativa |
  | `429 too_many_attempts` | Bloqueio temporário, com o tempo de espera dado pela API (RNF29) |

- Estado da sessão em [`src/hooks/use-session.ts`](../../frontend/src/hooks/use-session.ts):
  - `useSession()` devolve `user`, `status` (`loading`, `authenticated` ou `guest`), `isManager` e `isAdministrator`;
  - `useLogin()` e `useLogout()` atualizam a sessão em todos os componentes;
  - a sessão vem de `GET /api/v1/auth/me` e fica na cache do TanStack Query.
- Cabeçalho: com sessão, mostra as iniciais e o primeiro nome (ligação para o perfil) e «Sair»; no menu de telemóvel, o nome, «O meu perfil» e «Sair».
- Rotas reservadas: o componente `RequireSession` redireciona para `/entrar?proximo=<página>` e, depois do login, volta à página pedida. O `/perfil` já está protegido, num `layout.tsx` próprio.
- Serviço simulado em `src/mocks/auth/`, com o login, o logout, o `me` e o limite de 5 tentativas por email.
- Página provisória `/recuperar-palavra-passe` (UC08, Sprint C), para a ligação do login não dar erro.

## Como usar a sessão noutras páginas

```tsx
"use client"

import { useSession } from "@/hooks/use-session"

export function Saudacao() {
  const { user, status } = useSession()
  if (status === "loading") return null
  return status === "authenticated" ? <p>Olá, {user?.name}</p> : <p>Olá!</p>
}
```

Para proteger uma página reservada, criar um `layout.tsx` na pasta da rota, como em [`src/app/perfil/layout.tsx`](../../frontend/src/app/perfil/layout.tsx). A proteção no frontend é só uma ajuda à navegação: a API verifica a sessão e as permissões em cada pedido (RNF24).

## Decisões

- **Sem cookies no frontend.** O cookie da sessão é `HttpOnly` e o frontend nunca o lê: pergunta à API quem é o User (`/auth/me`). Não se usam Server Actions, Route Handlers nem `cookies()` (ADR-0006).
- **Contrato dos endpoints**, que a US_B011 segue: `POST /api/v1/auth/login` com `{ email, password }`, resposta `{ user }`; `POST /api/v1/auth/logout` com resposta 204; `GET /api/v1/auth/me` com `{ user }` ou 401. O `user` tem `id`, `name`, `email`, `role` e `preferred_language`.
- **Mensagem genérica para credenciais erradas.** O motivo de uma conta não ativa só é dado quando a palavra-passe está certa, por isso não se revela se o email existe.
- **Regresso seguro depois do login.** O parâmetro `proximo` só aceita caminhos internos (começados por `/` e não por `//`), para não servir para redirecionar para outro site. Na Sprint C, o valor passou a ser interpretado como um URL, tal como o browser o faz: antes, um tab ou uma mudança de linha a seguir à primeira `/` (`/%09/site.pt`) passava a verificação e o browser abria outro site. A função está em `src/lib/safe-next-path.ts`, com testes em `frontend/tests/` (`npm test`, também no CI).
- **«Sair» numa página reservada volta ao início**, em vez de abrir outra vez o login.
- **No fim da sessão, a cache dos pedidos é apagada**, para não ficarem dados pessoais do User anterior no browser.

## Como verificar

Na pasta `frontend/`, com `npm run dev` (contas e palavra-passe de demonstração em [`src/mocks/auth/README.md`](../../frontend/src/mocks/auth/README.md)):

1. Abrir `/perfil` sem sessão: redireciona para `/entrar?proximo=%2Fperfil`.
2. Entrar com uma palavra-passe errada, e com um email que não existe: a mensagem é a mesma.
3. Entrar com `beatriz.lopes@exemplo.pt`: «falta a autorização do encarregado de educação».
4. Errar 5 vezes a palavra-passe do mesmo email: «Demasiadas tentativas».
5. Entrar com `ana.silva@exemplo.pt`: volta ao `/perfil`, e o cabeçalho mostra «Ana» e «Sair». A sessão mantém-se ao recarregar.
6. «Sair»: volta ao início, com «Entrar» e «Criar conta» no cabeçalho.

Estes passos e os do registo (US_B005) foram verificados num browser, em desktop e a 390 px. `npm run lint`, `npm run typecheck`, `npm run format:check` e `npm run build` passam sem erros.

## Pendente

- Ligar aos endpoints reais quando a US_B011 estiver no `main` (`NEXT_PUBLIC_AUTH_MOCK=false`).
- Recuperação da palavra-passe (UC08), na Sprint C.
