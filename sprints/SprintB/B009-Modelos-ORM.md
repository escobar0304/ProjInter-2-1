# B009 — Modelos ORM de todas as tabelas (1.ª parte)

| | |
|---|---|
| User Story | US_B009 ([issue #48](https://github.com/escobar0304/ProjInter-2-1/issues/48)), 1.ª parte |
| Branch | `feature/B009-Modelos-ORM` |
| Responsável | Diogo Escobar |

## Objetivo

Mapear em SQLAlchemy as tabelas do modelo relacional que ainda não tinham modelo, para que os endpoints da biblioteca, do perfil e das estatísticas (US_B007, US_B012 a US_B015) possam ser escritos. A 2.ª parte da US_B009 trata das alterações ao schema (v1.2).

## O que foi feito

- Modelos em `backend/app/models/`, por área do modelo relacional:
  - `content.py`: estado de publicação (ContentStatus);
  - `training.py`: áreas de saúde, recursos, Levels, materiais de apoio, inscrições, progresso, questionários, perguntas, opções, tentativas, respostas, badges e certificados, com as traduções;
  - `library.py`: categorias, publicações, notícias, atividades e destaques da semana, com as traduções.
- As chaves estrangeiras compostas de `attempts` e `attempt_answers` estão também nos modelos, para o SQLAlchemy conhecer as ligações.
- Relações para as traduções, os Levels de um recurso, as perguntas de um questionário, as opções de uma pergunta e as respostas de uma tentativa.
- Testes:
  - todas as tabelas do `schema.sql` têm modelo, e uma tabela nova sem modelo faz o CI falhar;
  - cada modelo tem as mesmas colunas, tipos, obrigatoriedade e chave primária que o schema;
  - uma tentativa com respostas grava e lê corretamente;
  - a base de dados recusa uma tentativa com um questionário de outro recurso e uma pergunta com duas opções corretas.

## Decisões

- **O `schema.sql` continua a ser a fonte de verdade** (ADR-0007). Os modelos não repetem os `CHECK` nem os índices únicos parciais: a violação chega à aplicação como `IntegrityError`, e é o serviço que a converte numa mensagem para o utilizador.
- **As áreas de saúde ficam em `training.py`**, como no diagrama do modelo relacional (página «Formação e questionários»), apesar de também serem usadas pela biblioteca.
- **Só as relações mais usadas.** Cada membro acrescenta as que precisar no seu módulo, sem mudar o schema.

## Como verificar

Na pasta `backend/`:

- `pytest` passa (55 testes), contra uma base de dados criada a partir do `schema.sql`.
- `ruff check .` e `ruff format --check .` não dão erros.

## Pendente

- 2.ª parte da US_B009: schema v1.2 (ano de escolaridade em cada tentativa, versão do texto aceite, terminar as outras sessões e registo de auditoria), com o modelo relacional e o dicionário de dados atualizados.
