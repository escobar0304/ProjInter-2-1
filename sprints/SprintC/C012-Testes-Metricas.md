# C012 — Testes do módulo de correção e das métricas

| | |
|---|---|
| User Story | US_C012 ([issue #103](https://github.com/escobar0304/ProjInter-2-1/issues/103)) |
| Requisitos | RF21, RF37 a RF39 |
| Branch | `feature/C012-Testes-Metricas` |
| Responsável | Diogo Escobar |

## Objetivo

Garantir que a correção dos questionários (US_C005) e as métricas de aprendizagem (US_C006) dão os valores certos, com casos calculados à mão e com os dados sintéticos do protótipo da Sprint A (US_A016).

## O que foi feito

### Tabela de casos conhecidos

O ficheiro [casos-correcao-metricas.md](../../docs/testes/casos-correcao-metricas.md) tem 44 casos em três tabelas, cada um com o valor esperado e de onde vem:

| Tabela | Casos | O que cobre |
|---|---|---|
| Correção de uma tentativa | G01 a G19 | 0%, 100%, parciais, arredondamento a meio para cima (3,125 dá 3,13), o limiar de 85% do badge, perguntas sem resposta |
| Ganhos de uma inscrição | M01 a M15 | os casos de `metricas.md`, ganhos negativos, pré = 100 (D07), pares incompletos |
| Estatísticas descritivas | S01 a S10 | n = 0, n = 1, amostra constante, desvio-padrão amostral, média dos ganhos normalizados |

### Testes parametrizados

[`backend/tests/test_known_cases.py`](../../backend/tests/test_known_cases.py) lê as três tabelas desse ficheiro e cria um teste por linha (45 testes, com o que confirma que as tabelas têm casos, nomes únicos e a fonte preenchida). Acrescentar um caso é acrescentar uma linha: não há valores repetidos no código.

### Comparação com o protótipo da Sprint A

- [`comparar_dados_sinteticos.py`](../../docs/testes/comparar_dados_sinteticos.py) corre no job «Dados sintéticos e métricas» do CI, depois de carregar os dados sintéticos da US_A016 (os do protótipo). Confirma que:
  - `grade()` dá a classificação gravada em cada uma das 570 tentativas, a partir das respostas;
  - os ganhos de cada uma das 288 inscrições são os da consulta de referência;
  - as estatísticas dos 48 grupos (recurso, ano e tipo) são as da consulta de referência.
- `backend/tests/test_metrics.py` (US_C006) faz o mesmo com as consultas de referência sobre os dados dos testes, através da API.

### CI

- Passo novo «Comparar a correção e as métricas com os dados sintéticos (US_C012)» no job «Dados sintéticos e métricas».
- Uma alteração em `docs/testes/` passa a correr os testes do backend, porque os casos estão lá.

## Decisões

- **Os casos ficam no documento, não no código.** Assim o relatório e os testes usam a mesma tabela e não se desencontram.
- **O script de comparação carrega só as funções.** `grade()` e as métricas só usam a biblioteca-padrão do Python, por isso o script carrega-as pelo caminho do ficheiro e corre com o ambiente do gerador dos dados sintéticos, sem instalar o Flask.
- **O gerador e o backend arredondam de maneira diferente** (o gerador usa o `round()` do Python, bancário; o backend, a meio para cima). Com 10 perguntas, as classificações são múltiplas de 10 e os dois dão o mesmo; o caso G11 mostra onde se distinguiriam.

## Como verificar

1. `cd backend && pytest tests/test_known_cases.py`: 45 testes a passar.
2. Mudar um valor esperado na tabela (por exemplo, G11 para 3,12) e voltar a correr: o teste desse caso falha.
3. Com uma base de dados com os dados sintéticos (`python database/seed/gerar_dados.py`), correr `python docs/testes/comparar_dados_sinteticos.py`: deve dizer «Iguais aos dados sintéticos».

## Pendente

- Os resultados destes testes entram no relatório final (US_C018) e no poster (US_C017).
