# C002 — Pedidos inválidos em toda a API e fins de linha

| | |
|---|---|
| User Story | US_C002 ([issue #93](https://github.com/escobar0304/ProjInter-2-1/issues/93)), correção encontrada na revisão |
| Branch | `feature/C002-Pedidos-Invalidos` |
| Responsável | Diogo Escobar |

## Objetivo

Na revisão da US_C002, o João Crasto encontrou dois problemas que vinham de antes e afetavam toda a API e o repositório:

- um texto com o carácter nulo (`\u0000`) ou um id maior do que um `bigint` dava `500` em vez de `422` ou `404`;
- no Windows, o `npm run format:check` falhava em cerca de 90 ficheiros que não tinham mudado, só por causa dos fins de linha.

Como afetam todos os módulos, corrigem-se uma vez, nas partes comuns, e não em cada US.

## O que foi feito

### API

| Pedido | Antes | Agora |
|---|---|---|
| Id no endereço maior do que um `bigint` (ex.: `/admin/resources/9223372036854775808`) | `500` | `404 not_found` |
| Texto com o carácter nulo no corpo (ex.: `{"translations": {"pt": {"title": "a\u0000"}}}`) | `500` | `422 validation_error`, com o campo (`translations.pt.title`) |
| Carácter nulo num parâmetro do endereço (ex.: `?search=a%00b`) | `500` | `422 validation_error`, com o campo (`search`) |
| Número que a base de dados não aceita (ex.: `?page=9223372036854775808`) | `500` | `422 validation_error` |

Onde:

- `app/__init__.py`: o conversor `<int:...>` dos endereços tem como máximo o maior `bigint`. Acima disso, o Flask não encontra a rota e responde `404`.
- `app/validation.py`: o `parse_body()` procura o carácter nulo em todo o corpo antes da validação pydantic. Um `before_request` faz o mesmo nos parâmetros do endereço.
- `app/errors.py`: um erro de dados da base de dados (`DataError`) desfaz a transação e responde `422`, sem detalhes técnicos. O detalhe fica no log.

Os módulos não mudaram: a correção vale para os que já existem e para os que vierem (US_C003 a US_C014).

### Fins de linha

O `.gitattributes` novo fixa LF em todos os ficheiros de texto, também no Windows, e marca as imagens, os PDF e os documentos do Office como binários. Não mudou nenhum ficheiro do repositório: já estavam todos em LF.

Quem já tem o repositório clonado no Windows atualiza a cópia uma vez, depois do merge, com as alterações já guardadas num commit (o `reset --hard` apaga as que não estiverem):

```bash
git pull origin main
git rm -r --cached . -q
git reset --hard
```

## Testes e CI

Os 9 testes estão em `backend/tests/test_invalid_requests.py`, e a suite do backend passa de 247 para 256. Cobrem:

- o id no limite do `bigint` (continua a ser uma pesquisa normal) e acima dele (`404`);
- o carácter nulo num texto, numa lista e num parâmetro do endereço, com o campo certo;
- números acima do `bigint` nos parâmetros e no corpo.

O CI já existente (`ruff` e `pytest`) cobre tudo, sem passos novos.

## Decisões

- **Uma correção comum** em vez de uma por módulo, como pedem as regras da sprint («melhorias fazem-se dentro das US em que aparecem»).
- **O carácter nulo recusa-se em vez de se apagar.** Apagá-lo em silêncio guardaria um texto diferente do que foi enviado.
- **`404` para ids gigantes:** é o mesmo que um id que não existe.

## Como verificar

```bash
cd backend && pytest tests/test_invalid_requests.py
```

## Pendente

Nada.
