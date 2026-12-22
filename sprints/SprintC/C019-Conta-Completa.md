# C019 — Conta completa: consentimento parental, recuperação da palavra-passe e interface PT/EN

| | |
|---|---|
| User Story | US_C019, extra ([issue #110](https://github.com/escobar0304/ProjInter-2-1/issues/110)) |
| Branches | `feature/C019-Interface-PT-EN`, `feature/C019-Consentimento-Parental` e `feature/C019-Recuperacao-Palavra-Passe` |
| Responsável | Diogo Escobar |

## Objetivo

Fechar o ciclo da conta, que na Sprint B ficou a meio:

- toda a interface funciona em português e em inglês (RF31, RNF05);
- o encarregado de educação recebe um email real e aceita ou recusa o pedido (UC05), e pode retirar a autorização mais tarde (UC06; RF04, RF45);
- quem se esquece da palavra-passe pede um link por email (UC08, RF06).

A US é entregue em três Pull Requests, um por funcionalidade, que entram no `main` por esta ordem (cada um parte do anterior):

1. interface em português e inglês;
2. consentimento parental, com o envio de emails;
3. recuperação da palavra-passe.

## 1. Interface em português e inglês

- **Seletor PT/EN no cabeçalho**, também no telemóvel.
- **Idioma:** com sessão, o idioma é o do perfil, e mudar no seletor grava-o no perfil. Sem sessão, vale o escolhido neste browser ou, se nunca foi escolhido, o idioma do browser. Mudar o idioma no perfil muda logo a interface.
- **Tudo traduzido:** as páginas públicas, o registo e o login, o perfil, o backoffice, os títulos dos separadores, as mensagens de validação e as mensagens de erro da API.
- **Datas** no formato do idioma.
- **Conteúdos:** as áreas de saúde pedem-se com `?lang=` no idioma da interface (pendente da US_C001).

As traduções estão em `frontend/src/lib/i18n/en.ts`. O português é o texto de origem, escrito no próprio componente com `t("…")`. O `t()` só aceita frases que existam no ficheiro inglês: **uma frase sem tradução faz falhar o `npm run typecheck`**, e portanto o CI. As regras ficaram no `frontend/README.md`.

Não há alterações ao backend: o idioma do perfil (`preferred_language`) já existia (US_B008).

**Verificação no browser** (Playwright, com a API e os dados de exemplo, num browser em inglês):

- a interface abre em inglês; o seletor muda para português e a escolha fica guardada;
- com sessão, mudar para EN grava o perfil, e o idioma do perfil vence o do browser;
- mudar o idioma no perfil muda a interface;
- uma mensagem de erro da API (login errado) aparece em inglês;
- o backoffice e as áreas de saúde em inglês;
- no telemóvel (375 px), sem scroll horizontal.

## Testes e CI

O CI já existente cobre esta parte, sem passos novos: `lint`, `typecheck` (que verifica as traduções) e `build` do frontend. O projeto ainda não tem testes de frontend (entram na US_C013).

## Como verificar

1. `npm run dev` no `frontend/` (com a API) ou `docker compose up --build`.
2. Abrir a página num browser em inglês: a interface aparece em inglês. Trocar PT/EN no cabeçalho e recarregar: a escolha mantém-se.
3. Entrar como `marta.ferreira@exemplo.invalid`, mudar para EN e abrir `/perfil` e `/admin`: o idioma preferido passou a inglês.
4. Apagar uma tradução de `en.ts` e correr `npm run typecheck`: falha.

## Pendente

- **Notícias e agenda:** os textos são mocks em português, à espera da API da biblioteca.
