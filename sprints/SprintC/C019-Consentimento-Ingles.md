# C019 — Textos legais em inglês nos dados de exemplo

| | |
|---|---|
| User Story | US_C019 ([issue #110](https://github.com/escobar0304/ProjInter-2-1/issues/110)), pendente da US |
| Branch | `feature/C019-Consentimento-Ingles` |
| Responsável | Diogo Escobar |

## Objetivo

Na US_C019, a API já escolhe o texto legal no idioma do aluno e, se não houver, usa o português (RNF35, D08). Os dados de exemplo só tinham os textos em português. Por isso, um aluno com a interface em inglês aceitava a política de privacidade em português, e o encarregado lia o pedido de consentimento também em português.

## O que foi feito

`database/seed/gerar_dados.py` passa a publicar a política de privacidade e o pedido de consentimento em português e em inglês, na mesma versão (`a016-demo`). Os dados de exemplo e os sintéticos usam esta função, e a carga continua a poder repetir-se sem duplicar nada (`ON CONFLICT DO NOTHING`).

As contas de exemplo continuam ligadas às versões portuguesas. Um registo novo em inglês fica com as versões inglesas.

## Testes e CI

A escolha do texto pelo idioma já tem testes desde a US_C019 (`test_auth_register.py`). O CI já carrega os dados de exemplo duas vezes, nos três modos, e verifica-os («Dados sintéticos e métricas»).

Também corri a carga localmente numa base de dados nova: duas vezes `dados_exemplo.py`, depois `--sem-sinteticos` e depois `gerar_dados.py`. No fim, `legal_documents` tem 4 linhas (2 tipos × 2 idiomas).

## Como verificar

1. `docker compose up --build`, e mudar a interface para inglês em <http://localhost:8080/registo>.
2. Registar um aluno menor e abrir o email do pedido no Mailpit (<http://localhost:8025>).
3. O link mostra ao encarregado o texto do consentimento em inglês.

## Pendente

Nada. Os textos são fictícios: os textos legais verdadeiros publicam-se antes da abertura da plataforma (dicionário de dados).
