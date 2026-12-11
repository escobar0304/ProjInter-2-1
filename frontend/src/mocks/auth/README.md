# Serviço simulado de registo e sessão

Usado pelas páginas `/registo` (US_B005) e `/entrar` (US_B006) enquanto os endpoints da API não existem (US_B010 e US_B011). As funções em `index.ts` respondem com os formatos e os códigos de erro previstos para a API, e `src/lib/auth.ts` valida as respostas com os mesmos schemas zod.

O serviço simulado só está ligado em desenvolvimento (`npm run dev`). Um build de produção usa sempre a API, a não ser que se defina `NEXT_PUBLIC_AUTH_MOCK=true`.

Para usar a API Flask em desenvolvimento:

```bash
NEXT_PUBLIC_AUTH_MOCK=false npm run dev
```

## Contas de demonstração

As contas estão em [`users.json`](users.json). Os dados são fictícios e todas usam a palavra-passe de demonstração `Literacia2026` (`DEMO_PASSWORD` em `index.ts`). Ao fim de 5 tentativas erradas para o mesmo email, o login fica bloqueado durante um minuto (RNF29).

| Email                       | Estado da conta        | Para testar                     |
| --------------------------- | ---------------------- | ------------------------------- |
| `ana.silva@exemplo.pt`      | `active`               | Registo com email já registado  |
| `beatriz.lopes@exemplo.pt`  | `pending_consent`      | Minor à espera do consentimento |
| `tiago.martins@exemplo.pt`  | `pending_verification` | Email por verificar             |
| `marta.ferreira@exemplo.pt` | `active` (Manager)     | Conta de gestão de conteúdos    |
| `rui.costa@exemplo.pt`      | `suspended`            | Conta suspensa                  |

As contas criadas no registo ficam no `sessionStorage` do browser, no estado `pending_verification`, e desaparecem ao fechar o separador.

## Verificação do email

A página `/verificar-email?token=...` usa a função `verifyEmail`, que responde conforme o token:

| Token            | Resposta                                        |
| ---------------- | ----------------------------------------------- |
| `token-invalido` | `400 invalid_token` (link inválido ou expirado) |
| `token-menor`    | `{"account_status": "pending_consent"}`         |
| qualquer outro   | `{"account_status": "active"}`                  |
