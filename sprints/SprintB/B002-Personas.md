# B002 — Personas dos utilizadores

| | |
|---|---|
| User Story | US_B002 ([issue #41](https://github.com/escobar0304/ProjInter-2-1/issues/41)) |
| Branch | `feature/B002-Personas` |
| Responsável | João Crasto |

## Objetivo

Basear as decisões do protótipo (US_B001) e das páginas do frontend em utilizadores concretos, com objetivos, frustrações e contexto de uso.

## O que foi feito

- Documento [`docs/ui-ux/personas.md`](../../docs/ui-ux/personas.md), com quatro personas:
  - Beatriz Lopes, 16 anos, 11.º ano: Registered User e Minor, usa sobretudo o telemóvel;
  - Tiago Martins, 13 anos, 8.º ano: Guest e Registered User, chega à plataforma por indicação do professor;
  - Marta Ferreira, enfermeira de saúde escolar: Manager, publica recursos e consulta os indicadores;
  - Paula Lopes, mãe da Beatriz: Guardian, decide o Parental Consent pelo email.
- Para cada persona: idade, contexto, dispositivos, objetivos, frustrações, percurso principal ligado aos use cases e uma frase que a resume.
- Tabela das implicações para o protótipo e para o frontend: desenho a partir de 360 px, estado da conta explicado no registo e no login, caminho do Minor, linguagem simples, passos do Learning Path, Content Status visível no Backoffice e indicadores explicados.

## Decisões

- **Quatro personas em vez de duas.** Duas jovens cobrem os extremos do público-alvo (8.º e 11.º ano), que leem e usam o telemóvel de forma diferente. A Guardian entra porque o caminho do Minor é um dos ecrãs obrigatórios do protótipo, mesmo sem conta na plataforma.
- **Administrator sem persona própria.** Usa o mesmo Backoffice do Manager, com mais opções (UC46 a UC48); as necessidades da Marta cobrem os ecrãs de administração do protótipo.
- **Atores e termos do glossário.** Cada persona indica o ator do diagrama de use cases e o Role do modelo relacional, e os percursos usam os IDs dos use cases.

## Como verificar

- Há pelo menos uma persona jovem e uma de gestão de conteúdos.
- Cada persona tem objetivos, frustrações e o percurso principal, com os use cases correspondentes.
- Os termos (Guest, Registered User, Minor, Manager, Guardian, Training Resource, Learning Path) são os do [glossário](../../docs/uml/glossario.md).
- `npx markdownlint-cli2@0.24.0` passa sem erros.
