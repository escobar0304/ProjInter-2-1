# ADR-0006: Frontend em Next.js com export estático

| | |
|---|---|
| Estado | Proposta |
| Data | Sprint B (dezembro de 2026) |
| Requisitos | RNF01, RNF04, RNF17, RNF18 |

## Contexto

O [ADR-0005](ADR-0005-spa-react-api-rest.md) decidiu que o frontend é uma SPA em React, compilada para ficheiros estáticos e servida pelo Nginx na mesma origem da API. Falta escolher as ferramentas para a construir: o sistema de build e de rotas, os estilos, os componentes de interface, a forma de pedir dados à API e a validação.

A equipa tem três pessoas a implementar páginas ao mesmo tempo (US_B005 a US_B008) e precisa de uma estrutura comum desde o início.

## Decisão

- **Next.js (App Router), com `output: "export"`.** O `next build` gera uma página HTML por rota, que o Nginx serve como ficheiros estáticos. Não há servidor Node.js em produção, por isso o ADR-0005 continua válido.
- **Tailwind CSS** para os estilos e **shadcn/ui** para os componentes (botões, formulários, menus), construídos sobre o Radix e copiados para o repositório.
- **lucide-react** para os ícones.
- **TanStack Query** para os pedidos à API: cache, estados de carregamento e de erro, e repetição de pedidos.
- **zod** para validar as respostas da API e os dados dos formulários.
- Em desenvolvimento, o `next dev` encaminha `/api` para o Flask, para manter uma só origem sem Nginx.

## Alternativas consideradas

| Alternativa | Vantagens | Porque não foi escolhida |
|---|---|---|
| Vite + React Router | Mais simples; menos convenções | As rotas, a estrutura de pastas e o build de cada página ficam por nossa conta. O Next.js dá-nos isto por convenção, o que ajuda três pessoas a trabalhar da mesma forma. |
| Next.js com servidor Node.js (SSR) | Renderização no servidor, Server Actions | Acrescenta um contentor Node.js e uma segunda camada de servidor entre o browser e a API, e a sessão em cookie (ADR-0003) teria de passar por ele. Contraria o ADR-0005, que separa a interface da lógica de negócio. |
| Material UI ou Bootstrap | Componentes prontos | Mais difíceis de adaptar ao guia de estilo (US_B003). O shadcn/ui copia os componentes para o projeto, que ficam alteráveis. |
| `fetch` com `useEffect` | Sem dependências | Cada página repetia o código de carregamento, de erro e de cache. |
| Yup | Validação madura | O zod gera os tipos TypeScript a partir do schema, por isso a validação e os tipos não se desencontram. |

## Consequências

- O site é um conjunto de ficheiros estáticos: o Dockerfile do frontend (US_B020) compila em Node.js e copia a pasta `out/` para o Nginx.
- Não se podem usar as funcionalidades do Next.js que precisam de servidor: Server Actions, Route Handlers, `cookies()`, rewrites em produção e o otimizador de imagens. As regras de negócio ficam na API, como previsto.
- As rotas dinâmicas precisam de `generateStaticParams`. Como os conteúdos vêm da base de dados, as páginas de detalhe usam um parâmetro no endereço (ex.: `/recursos/detalhe?id=12`) e pedem os dados do lado do cliente.
- O Nginx tem de servir `agenda.html` quando se pede `/agenda` (`try_files $uri $uri.html $uri/ =404`).
- A equipa tem de aprender o Next.js e o Tailwind, que não conhecia.
- Os componentes do shadcn/ui passam a ser código do projeto e são mantidos pela equipa.
