# C006 — Cálculo das métricas de progresso de aprendizagem

| | |
|---|---|
| User Story | US_C006 ([issue #97](https://github.com/escobar0304/ProjInter-2-1/issues/97)) |
| Requisitos | RF37 a RF39, RNF45 (UC23, UC42, UC43) |
| Branch | `feature/C006-Metricas-Aprendizagem` |
| Responsável | Diogo Escobar |

## Objetivo

Passar para o backend as métricas definidas na Sprint A ([métricas](../../docs/metricas/metricas.md), US_A009) e prototipadas sobre dados sintéticos (US_A016), agora sobre as tentativas reais da US_C005. São a base do gráfico da evolução (US_C007) e do painel do Manager (US_C010).

## O que foi feito

### Cálculos

O módulo novo `backend/app/metrics/` tem as funções de cálculo em `calculations.py`. São funções puras, sem base de dados, para se testarem com casos calculados à mão (US_C012):

| Função | O que calcula |
|---|---|
| `absolute_gain(pré, pós)` | `pós − pré`, em pontos percentuais, com duas casas |
| `normalized_gain(pré, pós)` | `(pós − pré) / (100 − pré)`, com quatro casas; sem valor com pré = 100 (D07) |
| `describe(valores)` | n, média, mediana, desvio-padrão amostral, mínimo e máximo |
| `summarize(inscrições)` | o resumo de um grupo: contagens, pré, pós e os dois ganhos |

Seguem as convenções da secção 2 de `metricas.md`:

- pré e pós são as classificações da **primeira tentativa** de cada tipo (`attempt_number = 1`). As repetições não contam para a evolução;
- o ganho só existe com os dois (**par completo**). Uma inscrição sem final não conta como zero;
- o ganho normalizado pode ser negativo e a sua média é a média dos ganhos individuais;
- média, mediana, mínimo e máximo ficam sem valor com n = 0; o desvio-padrão é amostral (n − 1) e fica sem valor com n < 2;
- os arredondamentos são a meio para cima, como a classificação da US_C005.

### API

| Pedido | Quem | Resposta |
|---|---|---|
| `GET /api/v1/users/me/learning?lang=` | sessão iniciada | uma linha por inscrição do próprio aluno: recurso, estado, pré, pós, ganho absoluto e normalizado (`null` quando não há) |
| `GET /api/v1/stats/learning` | `indicator.view` (Manager e Administrator) | estatísticas por grupo |

O `GET /stats/learning` aceita:

- `group_by`: `resource` (por omissão), `health_area` ou `school_year`;
- os filtros `training_resource_id`, `health_area_id` e `school_year` (7 a 12);
- `lang`, para os nomes dos recursos e das áreas (com o português quando falta a tradução).

Cada grupo tem:

- as contagens: inscrições, Users, pares completos e ganhos normalizados válidos;
- `pre`, `post`, `absolute_gain` e `normalized_gain`, cada um com `n`, `mean`, `median`, `stddev`, `minimum` e `maximum`;
- `suppressed`: com menos de 5 Users (`min_users`), o grupo só mostra as contagens e os valores vêm a `null` (RNF45, «grupo demasiado pequeno»).

As classificações e os ganhos chegam como texto (`"45.00"`, `"0.7500"`), como a classificação das tentativas.

Exemplo de uma linha de `GET /users/me/learning`:

```json
{
  "enrollment_id": 12,
  "training_resource_id": 5,
  "resource_name": "Sono",
  "status": "completed",
  "pre_score": "40.00",
  "post_score": "80.00",
  "absolute_gain": "40.00",
  "normalized_gain": "0.6667"
}
```

## Decisões

- **Ano de escolaridade gravado na tentativa.** O agrupamento por ano usa `attempts.school_year_id` do primeiro diagnóstico (ou, sem ele, do primeiro final), e não o ano atual do User. É o que o modelo relacional v1.2 acrescentou para os resultados não mudarem quando o aluno passa de ano. Sem tentativas, usa o ano atual; sem ano, o grupo é «não indicado» (`year: null`), no fim da lista. Nota: as consultas da Sprint A usam o ano atual; nos dados em que os dois coincidem, os valores são iguais (ver testes).
- **Todas as inscrições.** As estatísticas contam as inscrições em recursos publicados, em rascunho ou arquivados, como as consultas de referência. Arquivar um recurso não apaga a evolução dos alunos.
- **Cada inscrição tem o mesmo peso.** Por área, um User inscrito em dois recursos conta duas observações; o tamanho do grupo para o RNF45 conta Users distintos.
- **Grupos pequenos.** Os valores escondem-se com menos de 5 Users, mesmo para o Manager, como pede o RNF45. As contagens ficam, para se ver porque é que o grupo não tem valores.
- **Sem comparação de grupos nem intervalos de confiança.** O bootstrap e o teste de permutação da secção 4 de `metricas.md` ficam no protótipo da US_A016; a issue pede as estatísticas descritivas.

## Como verificar

1. Testes automáticos (correm no CI):
   - `backend/tests/test_metrics_calculations.py`: os casos da secção 5 de `metricas.md` (pré 40 e pós 85 dão 45 p.p. e 0,75; pré 80 e pós 60 dão −20 p.p. e −1; pré 100 sem ganho normalizado), n = 0, n = 1, desvio-padrão amostral e grupos pequenos;
   - `backend/tests/test_metrics.py`: os dois endpoints com um grupo de 7 alunos calculado à mão (primeiras tentativas, inscrição sem final, inscrito sem tentativas, ano não indicado), 401 sem sessão, 403 sem `indicator.view`, filtros e 422 com valores inválidos;
   - **comparação com a Sprint A:** o mesmo teste corre as consultas de [consultas-metricas.sql](../../docs/metricas/consultas-metricas.sql) (as do protótipo) sobre os mesmos dados e confirma que o pré, o pós, os ganhos e as estatísticas por recurso, ano e tipo são iguais.
2. Com o `docker compose up` e os dados de exemplo, entrar como Manager (`marta.ferreira@exemplo.invalid`) e abrir `/api/v1/stats/learning?group_by=health_area`.
3. Entrar como aluno e abrir `/api/v1/users/me/learning`: só aparecem as inscrições desse aluno.

## Pendente

- **US_C007 (Pedro Vale):** o gráfico usa `GET /users/me/learning`.
- **US_C010 (Pedro Vale):** o painel usa `GET /stats/learning`.
- **US_C012 (Diogo Escobar):** a tabela de casos conhecidos em `docs/testes/` e os testes parametrizados a partir dela.
