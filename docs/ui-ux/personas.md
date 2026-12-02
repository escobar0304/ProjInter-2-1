# Personas

| | |
|---|---|
| User Story | US_B002 ([issue #41](https://github.com/escobar0304/ProjInter-2-1/issues/41)) |
| Versão | 1.0 (Sprint B) |
| Estado | Em revisão pela equipa |

## 1. Âmbito

As personas descrevem utilizadores concretos da Plataforma de Literacia em Saúde para Jovens: quem são, o que querem fazer, o que os incomoda e como usam a plataforma. Servem de base às decisões do [protótipo](https://github.com/escobar0304/ProjInter-2-1/issues/40) (US_B001) e das páginas do frontend (US_B005 a US_B008).

As pessoas são fictícias. Os perfis partem do público-alvo da especificação (§B, §C), dos atores do [diagrama de use cases](../uml/casos-de-uso.md) e dos termos do [glossário](../uml/glossario.md).

| Persona | Ator | Role | Use cases principais |
|---|---|---|---|
| Beatriz Lopes | Guest e Registered User (Minor) | `registered_user` | UC01, UC07, UC20, UC21, UC24 a UC30 |
| Tiago Martins | Guest e Registered User (Minor) | `registered_user` | UC13 a UC17, UC01, UC20, UC24 a UC27 |
| Marta Ferreira | Manager | `manager` | UC32, UC35 a UC40, UC42, UC43, UC45 |
| Paula Lopes | Guardian | Sem conta (D11) | UC05, UC06 |

## 2. Personas

### 2.1 Beatriz Lopes, jovem do ensino secundário

| | |
|---|---|
| Idade | 16 anos |
| School Year | 11.º ano, Ciências e Tecnologias |
| Ator | Guest até se registar; depois, Registered User. É Minor (D02). |
| Dispositivos | Telemóvel Android, quase sempre; o portátil da escola para trabalhos. |
| Contexto | Quer seguir Enfermagem. Ouviu falar da plataforma numa aula de Cidadania e quer fazer os workshops de saúde mental e de primeiros socorros. Usa a plataforma em casa, à noite, e no autocarro, com dados móveis. |

#### Objetivos

- Criar conta depressa, sem perceber à primeira que precisa da autorização da mãe.
- Encontrar os workshops das áreas que lhe interessam e inscrever-se.
- Ver quanto aprendeu: comparar o Score do diagnóstico com o do Final Questionnaire.
- Ganhar Badges e descarregar os Certificates para juntar ao currículo.

#### Frustrações

- Formulários longos no telemóvel e mensagens de erro que não dizem o que corrigir.
- Ficar sem saber porque é que a conta ainda não está ativa.
- Questionários que perdem as respostas quando a ligação falha.
- Textos demasiado técnicos ou infantis.

#### Percurso principal

1. Abre a plataforma no telemóvel e escolhe «Criar conta» (UC01).
2. Preenche os dados. Como tem 16 anos, o formulário pede o email do Guardian e explica porquê (UC03).
3. Verifica o email (UC04) e fica à espera da decisão da mãe. Ao tentar entrar, vê a mensagem de que falta o consentimento.
4. Com a conta ativa, inicia sessão (UC07), pesquisa um workshop de saúde mental (UC20) e inscreve-se (UC21).
5. Responde ao Diagnostic Questionnaire (UC25), vê os Levels do vídeo (UC26) e responde ao Final Questionnaire (UC27).
6. Com 85% ou mais, recebe o Badge e descarrega o Certificate no perfil (UC28 a UC30).

> «Quero perceber logo o que falta para a conta ficar ativa, e não ter de adivinhar.»

### 2.2 Tiago Martins, jovem do 3.º ciclo

| | |
|---|---|
| Idade | 13 anos |
| School Year | 8.º ano |
| Ator | Guest; Registered User quando o professor pede uma atividade. É Minor (D02). |
| Dispositivos | Tablet partilhado em casa e computadores da sala de informática. |
| Contexto | Chega à plataforma porque o professor de Ciências Naturais marcou o webinar de nutrição como trabalho de casa. Lê pouco no ecrã e desiste se não encontra o que procura em poucos toques. |

#### Objetivos

- Encontrar o webinar indicado pelo professor sem ajuda.
- Perceber o que tem de fazer a seguir: diagnóstico, vídeo, questionário final.
- Consultar as notícias e a Agenda sem ter de criar conta.

#### Frustrações

- Palavras difíceis («consentimento informado», «autenticação») sem explicação.
- Botões pequenos e menus escondidos.
- Não saber em que passo do Learning Path está.

#### Percurso principal

1. Como Guest, vê as Health Areas, as notícias e a Agenda (UC13 a UC17).
2. Cria conta com a ajuda do professor; o pai recebe o pedido de consentimento (UC01, UC03).
3. Entra, procura «nutrição» (UC20) e abre o webinar (UC24).
4. Faz o diagnóstico, vê o vídeo e responde ao questionário final (UC25 a UC27).

> «Se não percebo o que é para clicar, fecho e vou jogar.»

### 2.3 Marta Ferreira, gestora de conteúdos

| | |
|---|---|
| Idade | 42 anos |
| Profissão | Enfermeira de saúde escolar num centro de saúde; dinamiza sessões nas escolas do agrupamento. |
| Ator | Manager (herda de Registered User). |
| Dispositivos | Portátil, em ecrã largo, no gabinete; às vezes o telemóvel para ver a Agenda. |
| Contexto | Grava webinars e prepara workshops de primeiros socorros e de saúde sexual. Tem pouco tempo entre consultas e não é especialista em informática. Usa as métricas para mostrar à direção do agrupamento o impacto das sessões. |

#### Objetivos

- Publicar um Training Resource com os Levels, o vídeo, os Support Materials e os dois Questionnaires, numa só sessão de trabalho.
- Guardar como Draft e publicar só quando estiver pronto (Content Status).
- Atualizar a Agenda e as notícias da semana.
- Ver o Learning Gain médio por recurso e por School Year e exportar os resultados em CSV.

#### Frustrações

- Formulários do Backoffice que perdem o trabalho se a sessão expirar.
- Não perceber se um conteúdo já está visível para os jovens.
- Indicadores sem explicação (o que é o «ganho normalizado»?).
- Ter de repetir o mesmo texto em português e em inglês sem ver as duas versões lado a lado.

#### Percurso principal

1. Inicia sessão (UC07) e abre o Backoffice.
2. Cria o Training Resource, os Levels e os materiais (UC32), e os Questionnaires com as Answer Options (UC39).
3. Revê e muda o Content Status para Published (UC40); opcionalmente traduz para inglês (UC41).
4. Acrescenta a sessão presencial à Agenda e publica uma notícia (UC35, UC36).
5. No fim do período, consulta os indicadores de utilização e de aprendizagem (UC42, UC43) e exporta os resultados (UC45).

> «Preciso de saber, num minuto, se a sessão de ontem fez diferença.»

### 2.4 Paula Lopes, encarregada de educação

| | |
|---|---|
| Idade | 47 anos |
| Profissão | Técnica administrativa. |
| Ator | Guardian. Não tem conta na plataforma (D11); só recebe emails. |
| Dispositivos | Telemóvel, onde lê o email. |
| Contexto | Mãe da Beatriz. Recebe um email a pedir autorização para a filha usar a plataforma e desconfia de emails com links. |

#### Objetivos

- Perceber quem envia o pedido, que dados da filha são guardados e para quê.
- Aceitar ou recusar com um toque, sem criar conta.
- Saber que pode revogar a autorização mais tarde.

#### Frustrações

- Emails genéricos que parecem *phishing*.
- Ter de criar mais uma conta e mais uma palavra-passe.
- Textos legais longos sem resumo.

#### Percurso principal

1. Recebe o pedido de Parental Consent e abre o link (UC05).
2. Lê o resumo dos dados recolhidos e da política de privacidade e aceita.
3. Recebe a confirmação com o link de revogação (UC06), que guarda.

> «Antes de dizer que sim, quero saber o que fazem com os dados da minha filha.»

## 3. Implicações para o protótipo e para o frontend

| Necessidade | Persona | Decisão |
|---|---|---|
| Uso principal no telemóvel | Beatriz, Tiago, Paula | Desenhar primeiro para 360 px; botões com pelo menos 44 px de altura; um campo por linha no registo (RNF01). |
| Saber o estado da conta | Beatriz | Depois do registo e no login, dizer o que falta: verificar o email ou aguardar o consentimento. |
| Caminho do Minor claro | Beatriz, Tiago, Paula | O campo do email do Guardian aparece só quando a data de nascimento indica menos de 18 anos, com uma frase que explica porquê. |
| Linguagem simples | Tiago | Textos curtos, na 2.ª pessoa e sem jargão; «autorização do encarregado de educação» em vez de «consentimento informado» nos títulos (RNF03). |
| Saber o passo do Learning Path | Tiago, Beatriz | No detalhe do recurso, mostrar os passos (diagnóstico, conteúdo, questionário final) e o passo atual. |
| Não perder respostas | Beatriz | O questionário mostra o progresso e só grava a Attempt completa (RNF08); avisar antes de sair da página. |
| Estado de publicação visível | Marta | No Backoffice, uma etiqueta com o Content Status em cada linha das listas. |
| Indicadores explicados | Marta | Cada indicador tem uma frase que explica o cálculo. |
| Confiança no pedido de consentimento | Paula | O email e a página de decisão identificam a plataforma e a escola e resumem os dados guardados. |
| Acessibilidade | Todas | Contraste AA, foco visível e navegação por teclado, segundo o [guia de estilo](guia-estilo.md) (RNF04). |
