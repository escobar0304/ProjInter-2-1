# B004 — Ambiente React e estrutura base do frontend

| | |
|---|---|
| User Story | US_B004 ([issue #43](https://github.com/escobar0304/ProjInter-2-1/issues/43)) |
| Branch | `feature/B004-Estrutura-Frontend` |
| Responsável | Diogo Escobar |

## Objetivo

Ter a aplicação React a correr, com a estrutura de pastas, as rotas e o layout comum, para os outros membros implementarem as páginas (US_B005 a US_B008).

## O que foi feito

- Aplicação em [`frontend/`](../../frontend/README.md), com Next.js 16 (App Router) em export estático, TypeScript, Tailwind CSS 4, shadcn/ui, lucide-react, TanStack Query e zod.
- ESLint e Prettier, com a ordenação automática das classes Tailwind.
- Layout comum:
  - cabeçalho com a navegação pública, os botões «Entrar» e «Criar conta» e um menu lateral em ecrãs pequenos;
  - rodapé com a navegação, a identificação do projeto e o estado da API;
  - ligação «Saltar para o conteúdo» e `aria-current` na página atual.
- Rotas: início, `/areas-de-saude`, `/noticias`, `/agenda`, `/registo`, `/entrar`, `/perfil` e a página 404. As páginas das outras US têm um marcador com a User Story que as implementa.
- Componentes shadcn/ui: `button`, `card`, `input`, `label`, `separator` e `sheet`, com o tema base em `src/app/globals.css`.
- Cliente da API (`src/lib/api.ts`): pedidos para `/api/v1` na mesma origem, com o cookie da sessão, validação zod das respostas e erros no formato comum do ADR-0005.
- TanStack Query configurado em `src/components/providers.tsx`, com um exemplo (`useApiHealth`) que mostra o estado da API no rodapé.
- Em desenvolvimento, o `next dev` encaminha `/api` para o Flask (`API_URL`, por omissão `http://localhost:5000`).
- [ADR-0006](../../docs/arquitetura/ADR-0006-frontend-nextjs.md): Next.js com export estático, e as alternativas consideradas.

## Decisões

- **Next.js em vez de Vite.** As rotas e a estrutura de pastas seguem convenções, o que ajuda três pessoas a trabalhar da mesma forma. Com `output: "export"`, o resultado continua a ser um site estático servido pelo Nginx, como no ADR-0005.
- **Sem servidor Node.js.** A sessão e as regras de negócio ficam na API Flask (ADR-0003). Não se usam Server Actions nem Route Handlers.
- **Componentes copiados, não instalados.** O shadcn/ui copia os componentes para `src/components/ui/`, por isso o guia de estilo (US_B003) pode alterá-los.
- **URLs em português** (`/registo`, `/entrar`), porque são vistos pelos utilizadores. O código e os nomes do domínio seguem o glossário, em inglês.
- **O endpoint `GET /api/v1/health`** é usado pelo rodapé para mostrar o estado da API e fica a cargo da estrutura do backend (US_B021).

## Como verificar

Na pasta `frontend/`:

- `npm install` e `npm run dev` arrancam a aplicação em <http://localhost:3000>.
- `npm run lint`, `npm run typecheck`, `npm run format:check` e `npm run build` passam sem erros; o build gera uma página HTML por rota em `out/`.
- O cabeçalho, o rodapé e a navegação funcionam em desktop e em ecrãs de 360 px, com o menu lateral.
- A primeira tecla Tab foca a ligação «Saltar para o conteúdo».

## Pendente

- Tema definitivo (cores, tipografia e logótipo) com o guia de estilo (US_B003).
- Idioma inglês na interface (RNF05). Com o export estático, a forma recomendada é um segmento `[locale]` nas rotas, gerado para `pt` e `en`; fica para quando houver textos estáveis, para não traduzir páginas que ainda vão mudar.
- Dockerfile do frontend e configuração do Nginx (US_B020), e jobs de lint e build no CI (US_B022).
