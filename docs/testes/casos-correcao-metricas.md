# Casos conhecidos da correção e das métricas

| | |
|---|---|
| User Story | US_C012 ([issue #103](https://github.com/escobar0304/ProjInter-2-1/issues/103)) |
| Funções testadas | `grade()` em `backend/app/attempts/grading.py` (US_C005) e `backend/app/metrics/calculations.py` (US_C006) |
| Testes | [`backend/tests/test_known_cases.py`](../../backend/tests/test_known_cases.py) |
| Responsável | Diogo Escobar |

Cada linha das tabelas abaixo é um teste automático: o teste lê este ficheiro e confirma que as funções dão o valor esperado. Para acrescentar um caso, basta acrescentar uma linha; o CI corre-o.

A coluna «De onde vem» diz como se obteve o valor esperado:

- **à mão:** o cálculo está na própria linha;
- **`metricas.md`:** a tabela de casos-limite da [secção 5 das métricas](../metricas/metricas.md#5-consulta-de-referência-e-casos-limite) (US_A009);
- **D04, D07:** as decisões da equipa com o mesmo número nas métricas.

Convenções das tabelas:

- os números usam vírgula decimal; `—` quer dizer «sem valor» (`null` na API), que é diferente de zero;
- a classificação e o ganho absoluto têm duas casas decimais, e o ganho normalizado quatro;
- os arredondamentos são a meio para cima (3,125 dá 3,13).

## 1. Correção de uma tentativa

`Classificação = 100 × certas / perguntas`, com duas casas. Cada pergunta tem o mesmo peso e uma pergunta sem resposta conta como errada. As restantes perguntas têm uma resposta errada.

| Caso | Perguntas | Certas | Sem resposta | Classificação | De onde vem |
|---|---|---|---|---|---|
| G01 | 10 | 0 | 0 | 0,00 | à mão: nenhuma certa |
| G02 | 10 | 10 | 0 | 100,00 | à mão: todas certas |
| G03 | 10 | 5 | 0 | 50,00 | à mão: 100 × 5 / 10 |
| G04 | 10 | 2 | 0 | 20,00 | à mão: 100 × 2 / 10 |
| G05 | 3 | 1 | 0 | 33,33 | à mão: 33,333… arredonda para baixo |
| G06 | 3 | 2 | 0 | 66,67 | à mão: 66,666… arredonda para cima |
| G07 | 6 | 1 | 0 | 16,67 | à mão: 16,666… |
| G08 | 6 | 5 | 0 | 83,33 | à mão: 83,333… |
| G09 | 7 | 1 | 0 | 14,29 | à mão: 14,2857… |
| G10 | 8 | 1 | 0 | 12,50 | à mão: valor exato |
| G11 | 32 | 1 | 0 | 3,13 | à mão: 3,125, meio para cima (o arredondamento bancário daria 3,12) |
| G12 | 160 | 1 | 0 | 0,63 | à mão: 0,625, meio para cima |
| G13 | 20 | 17 | 0 | 85,00 | à mão: o limiar do badge (D04) |
| G14 | 13 | 11 | 0 | 84,62 | à mão: 84,615…, abaixo do limiar do badge (D04) |
| G15 | 7 | 6 | 0 | 85,71 | à mão: 85,714…, acima do limiar do badge (D04) |
| G16 | 10 | 4 | 6 | 40,00 | à mão: as 6 sem resposta contam como erradas |
| G17 | 10 | 0 | 10 | 0,00 | à mão: nenhuma resposta (a API da US_C005 recusa-o antes de corrigir) |
| G18 | 1 | 1 | 0 | 100,00 | à mão: uma só pergunta |
| G19 | 1 | 0 | 0 | 0,00 | à mão: uma só pergunta |

## 2. Ganhos de uma inscrição

`Ganho absoluto = pós − pré`, em pontos percentuais. `Ganho normalizado = (pós − pré) / (100 − pré)`: pode ser negativo e não tem valor com pré = 100. Pré e pós são as primeiras tentativas; sem um deles, não há ganho.

| Caso | Pré | Pós | Ganho absoluto | Ganho normalizado | De onde vem |
|---|---|---|---|---|---|
| M01 | 40 | 85 | 45,00 | 0,7500 | `metricas.md`: 45 / 60 |
| M02 | 80 | 60 | −20,00 | −1,0000 | `metricas.md`: não se trunca a zero |
| M03 | 100 | 90 | −10,00 | — | `metricas.md` e D07: pré = 100 |
| M04 | 100 | 100 | 0,00 | — | D07: sem valor mesmo com pós = 100 |
| M05 | 40 | 80 | 40,00 | 0,6667 | `metricas.md`: 40 / 60 (primeiras tentativas) |
| M06 | 0 | 100 | 100,00 | 1,0000 | à mão: 100 / 100 |
| M07 | 50 | 50 | 0,00 | 0,0000 | à mão: sem mudança |
| M08 | 90 | 100 | 10,00 | 1,0000 | à mão: 10 / 10 |
| M09 | 0 | 0 | 0,00 | 0,0000 | à mão: 0 / 100 |
| M10 | 33,33 | 66,67 | 33,34 | 0,5001 | à mão: 33,34 / 66,67 = 0,50007 |
| M11 | 60 | 40 | −20,00 | −0,5000 | à mão: −20 / 40 |
| M12 | 99,99 | 100 | 0,01 | 1,0000 | à mão: 0,01 / 0,01 |
| M13 | 12,5 | 0 | −12,50 | −0,1429 | à mão: −12,5 / 87,5 = −0,142857 |
| M14 | — | 80 | — | — | `metricas.md`: sem diagnóstico, sem par |
| M15 | 50 | — | — | — | `metricas.md`: sem final, não conta como zero |

## 3. Estatísticas descritivas

Média, mediana, desvio-padrão **amostral** (divide por n − 1), mínimo e máximo, sempre com o n. Sem valores, nada tem valor; com um só valor, não há desvio-padrão. Os valores separam-se por `;`.

| Caso | Valores | Casas | n | Média | Mediana | Desvio-padrão | Mínimo | Máximo | De onde vem |
|---|---|---|---|---|---|---|---|---|---|
| S01 | | 2 | 0 | — | — | — | — | — | `metricas.md`: n = 0 |
| S02 | 50 | 2 | 1 | 50,00 | 50,00 | — | 50,00 | 50,00 | `metricas.md`: uma observação |
| S03 | 10; 20; 30; 40 | 2 | 4 | 25,00 | 25,00 | 12,91 | 10,00 | 40,00 | à mão: √(500 / 3) = 12,910 |
| S04 | 90; 10; 50 | 2 | 3 | 50,00 | 50,00 | 40,00 | 10,00 | 90,00 | à mão: √(3200 / 2) = 40 |
| S05 | 70; 70; 70 | 2 | 3 | 70,00 | 70,00 | 0,00 | 70,00 | 70,00 | à mão: amostra constante |
| S06 | 0; 100 | 2 | 2 | 50,00 | 50,00 | 70,71 | 0,00 | 100,00 | à mão: √(5000 / 1) = 70,711 |
| S07 | 33,33; 66,67 | 2 | 2 | 50,00 | 50,00 | 23,57 | 33,33 | 66,67 | à mão: √(2 × 16,67² / 1) = 23,575 |
| S08 | 40; 80; 100; 40; 50; 60 | 2 | 6 | 61,67 | 55,00 | 24,01 | 40,00 | 100,00 | à mão: 370 / 6; √(2883,33 / 5) = 24,014 |
| S09 | 45; −20; −10; 40; 10 | 2 | 5 | 13,00 | 10,00 | 29,07 | −20,00 | 45,00 | à mão: ganhos absolutos de M01, M02, M03, M05 e 60 → 70; √(3380 / 4) = 29,069 |
| S10 | 0,75; −1; 0,6667; 0,25 | 4 | 4 | 0,1667 | 0,4584 | 0,8080 | −1,0000 | 0,7500 | à mão: média dos ganhos normalizados individuais; mediana (0,25 + 0,6667) / 2 = 0,45835 |

## Comparação com a Sprint A

Além destes casos, há duas comparações com o protótipo das métricas da Sprint A (US_A016), que usam os mesmos dados:

- [`backend/tests/test_metrics.py`](../../backend/tests/test_metrics.py) corre as consultas de [consultas-metricas.sql](../metricas/consultas-metricas.sql) sobre um grupo de alunos de teste e compara os resultados com os da API (US_C006);
- no CI, o job «Dados sintéticos e métricas» carrega os dados sintéticos da US_A016 e corre [`comparar_dados_sinteticos.py`](comparar_dados_sinteticos.py): volta a corrigir cada tentativa a partir das respostas gravadas e recalcula os ganhos e as estatísticas, e confirma que tudo bate com o que o gerador gravou e com as consultas de referência.
