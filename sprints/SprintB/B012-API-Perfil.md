# B012 — API: perfil do utilizador

| | |
|---|---|
| User Story | US_B012 ([issue #51](https://github.com/escobar0304/ProjInter-2-1/issues/51)) |
| Branch | `feature/B012-API-Perfil` |
| Responsável | Diogo Escobar |

## Objetivo

Permitir ao User consultar e corrigir os seus dados pessoais, e só os seus (RNF36). É a API que a página de perfil (US_B008) usa.

## O que foi feito

Endpoints em `backend/app/users/`, só com sessão iniciada (sem sessão: 401):

| Pedido | Resposta |
|---|---|
| `GET /api/v1/users/me` | `200` com o perfil |
| `PATCH /api/v1/users/me` com os campos a alterar | `200` com o perfil atualizado; `422` com o campo em causa se um valor for inválido |

Perfil devolvido, com os mesmos nomes do registo (US_B010):

```json
{
  "id": 147,
  "name": "Ana Silva",
  "email": "ana.silva@exemplo.invalid",
  "birth_date": "2008-03-02",
  "school_year": 12,
  "gender": null,
  "preferred_language": "pt",
  "photo_url": null,
  "role": "registered_user"
}
```

Campos que o User pode alterar (RNF37). Só mudam os que vêm no pedido:

| Campo | Valores |
|---|---|
| `name` | Texto até 100 caracteres, sem ficar vazio |
| `school_year` | 7 a 12 |
| `gender` | `female`, `male`, `other`, `prefer_not_to_say` ou `null` |
| `preferred_language` | `pt` ou `en` |

- Os outros campos são ignorados: a data de nascimento só é corrigida pelo Administrator (RF48), e o email, o Role e o estado da conta não se alteram por aqui.
- O perfil nunca devolve o hash da palavra-passe, tokens nem o estado da conta.
- Não há `/users/<id>` para o User: só o próprio perfil é acessível.
- O `PATCH` exige o token CSRF, como todos os pedidos que alteram dados.
- 16 testes em `backend/tests/test_users_profile.py`, com a fixture `login_as` da US_B011.

## Decisões

- **`PATCH` só com os campos enviados,** para a página poder guardar um campo de cada vez.
- **Campos proibidos ignorados, e não recusados,** como diz o RNF37. O teste confirma que não mudam.
- **A fotografia fica de fora:** o envio de ficheiros segue o ADR-0004 e entra quando houver carregamento de imagens.

## Como verificar

- Na pasta `backend/`: `pytest` passa; `ruff check .` e `ruff format --check .` não dão erros.
- Com o Docker, depois de iniciar sessão (ex.: `ana.silva@exemplo.invalid` / `Literacia2026`), `GET /api/v1/users/me` devolve o perfil e um `PATCH` com `{"school_year": 11}` altera só o ano.

## Pendente

- Fotografia de perfil (ADR-0004), na Sprint C.
