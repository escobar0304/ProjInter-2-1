# B016 — Dados de exemplo

| | |
|---|---|
| User Story | US_B016 ([issue #55](https://github.com/escobar0304/ProjInter-2-1/issues/55)) |
| Branch | `feature/B016-Dados-Exemplo` |
| Responsável | Diogo Escobar |

## Objetivo

Ter uma base de dados com dados fictícios para desenvolver e testar o frontend e a API, com contas de cada perfil para iniciar sessão e conteúdos para as páginas públicas (US_B007) e para as estatísticas (US_B013 a US_B015).

## O que foi feito

- Script `database/seed/dados_exemplo.py`, que junta duas cargas:
  - os dados sintéticos da US_A016 (`gerar_dados.py`): 144 Users, recursos, questionários, tentativas, respostas, badges e certificados;
  - contas de demonstração de cada perfil e conteúdos da biblioteca: 3 áreas de saúde, 4 notícias (uma em rascunho), 3 atividades (uma já passada), 2 categorias, 3 publicações e 3 destaques da semana, em português e em inglês.
- As áreas de saúde, as notícias e as atividades têm os mesmos textos dos mocks do frontend (`frontend/src/mocks/biblioteca/`), para as páginas ficarem iguais quando passarem a usar a API.
- O rascunho e a atividade passada servem para confirmar que a API só devolve conteúdo publicado e atividades futuras.
- As datas das contas, da agenda e dos destaques são relativas ao dia da carga: há sempre duas atividades nas próximas semanas, destaques na semana atual, contas ativas nos últimos 30 dias e um pedido de consentimento ainda por expirar.
- Recusa correr com `FLASK_ENV=production`, porque as contas têm palavras-passe conhecidas.
- Pode ser repetido: cada carga apaga primeiro o que criou antes (os emails `@exemplo.invalid` e os conteúdos com os mesmos títulos) e corre numa transação.
- Novo passo no CI (job «Dados sintéticos e métricas»): carrega os dados de exemplo duas vezes e confirma que não há duplicados.

## Como usar

Com o ambiente da US_A016 (`database/seed/requirements.txt`) e uma base de dados criada a partir do `schema.sql`:

```bash
python database/seed/dados_exemplo.py --dsn "postgresql://utilizador:palavra-passe@localhost:5432/plataforma"
```

Também lê a variável `DATABASE_URL`. No Docker ([B020-Docker-Compose](B020-Docker-Compose.md)), o serviço `seed` corre o script com `--se-vazia`, que só carrega os dados se ainda não houver contas de demonstração. Com `--sem-sinteticos`, carrega só as contas e a biblioteca, sem os dados da US_A016 (cujas áreas de saúde têm o prefixo «Dados fictícios A016» e aparecem também nas páginas públicas).

## Contas de demonstração

Todas usam a palavra-passe `Literacia2026`, a mesma dos mocks do frontend. São só para o ambiente local: o domínio `.invalid` é reservado e nunca recebe emails.

| Email | Perfil | Estado da conta | Para testar |
|---|---|---|---|
| `admin@exemplo.invalid` | Administrator | `active` | Gestão de contas e estatísticas |
| `marta.ferreira@exemplo.invalid` | Manager | `active` | Gestão de conteúdos e estatísticas |
| `ana.silva@exemplo.invalid` | Registered User (18 anos, 12.º ano) | `active` | Login e perfil de um maior de idade |
| `ines.rocha@exemplo.invalid` | Registered User (14 anos, 9.º ano) | `active` | Menor com consentimento aceite |
| `beatriz.lopes@exemplo.invalid` | Registered User (16 anos, 11.º ano) | `pending_consent` | Menor à espera do consentimento |
| `tiago.martins@exemplo.invalid` | Registered User (13 anos, 8.º ano) | `pending_verification` | Email por verificar |
| `rui.costa@exemplo.invalid` | Registered User (15 anos, 10.º ano) | `suspended` | Conta suspensa |

As palavras-passe são guardadas com Argon2id, com os mesmos parâmetros do backend (`app/security/passwords.py`), por isso o login da US_B011 aceita estas contas.

## Decisões

- **Reutilizar a US_A016** em vez de criar outro gerador: as estatísticas precisam do volume e da distribuição desses dados, e o CI já os valida.
- **Emails `@exemplo.invalid`** em vez dos `@exemplo.pt` dos mocks: o domínio `.invalid` é reservado (RFC 2606), por isso nenhum email de teste sai para um endereço real.
- **Textos iguais aos mocks**, para a passagem dos mocks para a API não mudar o que as páginas mostram. As datas não são iguais: as dos mocks são fixas e deixariam a agenda vazia depois de janeiro de 2027.
- **Datas relativas só nos dados de exemplo.** Os dados da US_A016 mantêm as datas fixas, porque o notebook das métricas tem de dar sempre os mesmos resultados. A exceção é o último login desses Users: a carga dos dados de exemplo desloca-o para os dias antes da carga, mantendo a distribuição, para continuarem a contar como ativos nos últimos 30 dias (D06) no indicador da US_B013. O notebook não usa esse campo.

## Como verificar

- `python database/seed/dados_exemplo.py` corre sem erros e, repetido, mostra os mesmos totais.
- `admin@exemplo.invalid` e `marta.ferreira@exemplo.invalid` existem com os perfis Administrator e Manager.
- O job «Dados sintéticos e métricas» do CI passa, incluindo o passo «Verificar os dados de exemplo».

## Pendente

- Alinhar os emails dos mocks de autenticação com estas contas, quando o frontend passar a usar a API (US_B010 e US_B011).
