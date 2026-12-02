# B009 — Schema v1.2 (2.ª parte)

| | |
|---|---|
| User Story | US_B009 ([issue #48](https://github.com/escobar0304/ProjInter-2-1/issues/48)), 2.ª parte |
| Branch | `feature/B009-Schema-v1.2` |
| Responsável | Diogo Escobar |

## Objetivo

Acrescentar ao modelo relacional o que os requisitos de segurança (US_A015) e o protótipo das métricas (US_A016) pediram e que a v1.1 não guardava, antes de a API os implementar. A 1.ª parte da US_B009 ([B009-Modelos-ORM](B009-Modelos-ORM.md)) criou os modelos ORM de todas as tabelas.

## O que foi feito

- `database/schema.sql` passa à v1.2, com 42 tabelas:
  - `legal_documents`: versões da política de privacidade e do texto do pedido de consentimento (RNF35);
  - `users.privacy_policy_id` e `parental_consents.consent_document_id`: a versão do texto que cada pessoa aceitou ou leu (RNF35);
  - `users.session_version`: termina as outras sessões quando a palavra-passe muda (RNF33);
  - `audit_events`: registo de auditoria das ações sensíveis (RNF34);
  - `attempts.school_year_id`: o ano de escolaridade no momento da submissão, para as métricas por ano (lacuna da US_A016).
- Modelos ORM das tabelas e das colunas novas (LegalDocument, AuditEvent).
- [Modelo relacional](../../docs/base-de-dados/modelo-relacional.md): alterações da v1.2, decisões e regras garantidas pela base de dados e pelo backend; diagrama (`.drawio` e SVG) gerado de novo a partir do schema.
- [Dicionário de dados](../../docs/base-de-dados/dicionario-dados.md): tabelas e colunas novas, dados pessoais e restrições.
- Gerador de dados sintéticos (US_A016): cria as versões fictícias dos textos legais e preenche o ano de escolaridade em cada tentativa.
- 63 testes no backend, incluindo os da v1.2.

## Decisões

- **Só acrescenta.** Nenhuma tabela ou coluna existente muda, por isso as consultas das métricas e o frontend continuam a funcionar.
- **Versões imutáveis dos textos legais.** Um texto novo é uma versão nova, para a versão guardada com cada aceitação provar o que foi lido.
- **`consent_document_id` obrigatória, `privacy_policy_id` opcional.** Um pedido de consentimento tem sempre um texto. A política de privacidade só é aceite no fim do registo, por isso a coluna fica vazia até lá; um `CHECK` impede a versão sem a data de aceitação.
- **Um contador para terminar as sessões.** O cookie da sessão (ADR-0003) guarda o `session_version`; mudar a palavra-passe incrementa-o e as sessões antigas deixam de valer. Evita guardar as sessões na base de dados.
- **Auditoria genérica.** O alvo é guardado como tipo e identificador, e não como chave estrangeira, para o registo cobrir vários tipos de alvo e sobreviver à sua eliminação. O autor fica vazio para o Guardian, para o sistema ou depois de o User ser eliminado.
- **O ano de escolaridade da tentativa não é redundância.** Guarda o valor no momento da submissão; o de `users` muda quando o User passa de ano.

## Como verificar

- O CI cria a base de dados a partir do `schema.sql` (job «Schema PostgreSQL») e corre o gerador e o notebook das métricas (job «Dados sintéticos e métricas»).
- Na pasta `backend/`, `pytest` passa (63 testes) e `ruff check .` não dá erros.
- O diagrama do modelo relacional mostra as tabelas `legal_documents` e `audit_events` na página «Conta e acesso».

## Pendente

- Usar as colunas novas na API: o `session_version` na sessão e o registo de auditoria (US_B011), a versão dos textos no registo e no consentimento (US_B010) e o ano de escolaridade na submissão (Sprint C).
- Tarefa agendada que elimina os registos de auditoria com mais de 1 ano (RNF43).
- Textos legais definitivos, publicados antes da abertura da plataforma.
