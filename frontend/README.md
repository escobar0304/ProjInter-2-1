# Frontend

Aplicação web da Plataforma de Literacia em Saúde para Jovens, em React com [Next.js](https://nextjs.org). A escolha está no [ADR-0006](../docs/arquitetura/ADR-0006-frontend-nextjs.md).

## Stack

| Peça                                         | Para quê                                                     |
| -------------------------------------------- | ------------------------------------------------------------ |
| Next.js 16 (App Router), com export estático | Rotas, build e páginas em HTML estático, servidas pelo Nginx |
| Tailwind CSS 4                               | Estilos                                                      |
| shadcn/ui (Radix)                            | Componentes de interface, copiados para `src/components/ui/` |
| lucide-react                                 | Ícones                                                       |
| TanStack Query                               | Pedidos à API, cache e estados de carregamento               |
| zod                                          | Validação das respostas da API e dos formulários             |
| Playwright                                   | Testes funcionais de ponta a ponta no browser (US_C013)      |

## Arrancar

Precisa de Node.js 20.9 ou superior.

```bash
npm install
npm run dev
```

Abre em <http://localhost:3000>. Em desenvolvimento, os pedidos a `/api` são encaminhados para a API Flask em `http://localhost:5000`. Para usar outro endereço:

```bash
API_URL=http://localhost:8000 npm run dev
```

## Comandos

| Comando             | O que faz                                |
| ------------------- | ---------------------------------------- |
| `npm run dev`       | Servidor de desenvolvimento              |
| `npm run build`     | Gera o site estático em `out/`           |
| `npm run preview`   | Serve a pasta `out/` para testar o build |
| `npm run lint`      | ESLint                                   |
| `npm run typecheck` | Verificação de tipos (TypeScript)        |
| `npm test`          | Testes unitários (`tests/`, com o Node)  |
| `npm run test:e2e`  | Testes funcionais no browser (`e2e/`)    |
| `npm run format`    | Formata o código com o Prettier          |

## Estrutura

```
src/
  app/                  # rotas (uma pasta por página)
  components/
    ui/                 # componentes shadcn/ui
    layout/             # cabeçalho, rodapé e outros blocos do layout
    account/            # consentimento parental e recuperação da palavra-passe (US_C019)
    questionnaires/     # responder aos questionários (US_C004)
    history/            # «Os meus recursos»: inscrições e classificações (US_C009)
    providers.tsx       # TanStack Query e idioma da interface
  hooks/                # hooks com queries (ex.: use-api-health.ts) e use-i18n.tsx
  lib/
    api.ts              # cliente da API, com validação zod
    i18n/               # textos em inglês (en.ts) e funções de tradução
    navigation.ts       # links da navegação
    utils.ts            # cn() para juntar classes Tailwind
```

## Testes funcionais

Os testes de `e2e/` (US_C013) fazem o percurso do aluno no Chromium, contra a aplicação já a correr com os dados de exemplo. Com o `docker compose up` ativo na raiz do repositório:

```bash
npx playwright install chromium
npm run test:e2e
```

Por omissão usam <http://localhost:8080>; para outro endereço, `E2E_BASE_URL`. Cada teste cria o seu recurso pela API do backoffice, por isso podem repetir-se na mesma base de dados. Os casos estão no [plano de testes](../docs/testes/plano-testes-funcionais.md).

## Regras

- **Componentes shadcn/ui:** acrescentam-se com `npx shadcn@latest add <componente>`, que os copia para `src/components/ui/`. Podem ser alterados, porque passam a ser código do projeto.
- **Pedidos à API:** sempre através de `apiFetch` (`src/lib/api.ts`) e de um hook com `useQuery` ou `useMutation`, com um schema zod para a resposta. Os erros chegam como `ApiError`, com o código, a mensagem e o campo em causa (ADR-0005). Nos pedidos que alteram dados, o `apiFetch` envia o token CSRF automaticamente.
- **Export estático:** não há servidor Node.js em produção. Não se usam Server Actions, Route Handlers, `cookies()` nem rotas dinâmicas sem `generateStaticParams`. Os dados vêm da API, do lado do cliente. Para páginas de detalhe, usa-se um parâmetro no endereço (ex.: `/recursos/detalhe?id=12`).
- **Tema:** as cores, a tipografia e os raios estão em `src/app/globals.css`. O guia de estilo (US_B003) altera-os só aí.
- **Textos em português e inglês (US_C019, RNF05):** cada frase escreve-se em português, no componente, com `t("…")` do `useI18n()`; a tradução fica em `src/lib/i18n/en.ts`. O `t()` só aceita frases que existam nesse ficheiro, por isso uma frase sem tradução faz falhar o `npm run typecheck` (e o CI). Variáveis entre chavetas: `t("Olá, {name}!", { name })`. Mensagens que se mostram mais tarde (zod) marcam-se com `msg("…")`; as que vêm da API passam por `tr()`, que traduz quando conhece a frase.
- **Idioma:** com sessão, o do perfil (`preferred_language`); sem sessão, o escolhido no cabeçalho ou, se nunca foi escolhido, o do browser. Os conteúdos da API pedem-se com `?lang=` e o idioma entra na chave da query.
- **Acessibilidade:** `lang` do documento no idioma da interface, ligação «Saltar para o conteúdo», `aria-current` na navegação e navegação por teclado (RNF04).
