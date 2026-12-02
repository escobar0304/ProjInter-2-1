# Estudo de UI/UX

Documentos e imagens do estudo de UI/UX da Sprint B.

| Documento | User Story |
|---|---|
| [Guia de estilo](guia-estilo.md) | US_B003 |
| Personas ([issue #41](https://github.com/escobar0304/ProjInter-2-1/issues/41)) | US_B002 |
| Protótipo de alta fidelidade (esta página) | US_B001 |

## Protótipo de alta fidelidade

| | |
|---|---|
| User Story | US_B001 ([issue #40](https://github.com/escobar0304/ProjInter-2-1/issues/40)) |
| Ficheiro Figma | [Literacia em Saúde — Protótipo (US_B001)](https://www.figma.com/design/bxqA1xnLy45GWcuuUfQFVz) |
| Protótipo navegável | [Fluxo do jovem (desktop)](https://www.figma.com/proto/bxqA1xnLy45GWcuuUfQFVz?node-id=5-2&starting-point-node-id=5%3A2) · [Fluxo do jovem (mobile)](https://www.figma.com/proto/bxqA1xnLy45GWcuuUfQFVz?node-id=5-181&starting-point-node-id=5%3A181) · [Fluxo do Manager (desktop)](https://www.figma.com/proto/bxqA1xnLy45GWcuuUfQFVz?node-id=9-1746&starting-point-node-id=9%3A1746) |
| Acesso | Por convite (equipa e docente) |

O ficheiro tem três páginas:

- **Capa:** índice dos ecrãs;
- **Fundações e componentes:** variáveis de cor nos modos claro e escuro (os valores do guia de estilo), estilos de texto em Geist, ícones Lucide e os componentes (botão, campo, caixa de verificação, aviso, etiqueta, opção de resposta, cabeçalho, rodapé, cartão de recurso, passo do percurso, indicador e item do backoffice);
- **Protótipo:** os ecrãs, em desktop (1440 px) e telemóvel (390 px), ligados entre si.

Os componentes do Figma correspondem aos do frontend (ex.: as variantes do botão são as do `Button` do shadcn/ui) e usam as mesmas variáveis de cor e os mesmos ícones. Uma alteração a uma variável ou a um componente atualiza todos os ecrãs.

### Ecrãs

| # | Ecrã | Use cases | Desktop | Mobile |
|---|---|---|---|---|
| 01 | Registo, com o caminho do Minor | UC01, UC03 | [imagem](prototipo/01-registo-desktop.png) | [imagem](prototipo/01-registo-mobile.png) |
| 02 | Registo concluído | UC02, UC04 | [imagem](prototipo/02-registo-concluido-desktop.png) | [imagem](prototipo/02-registo-concluido-mobile.png) |
| 03 | Entrar | UC07 | [imagem](prototipo/03-entrar-desktop.png) | [imagem](prototipo/03-entrar-mobile.png) |
| 04 | Entrar com credenciais erradas | UC07 | [imagem](prototipo/04-entrar-credenciais-erradas-desktop.png) | [imagem](prototipo/04-entrar-credenciais-erradas-mobile.png) |
| 05 | Entrar com a conta por ativar | UC07 | [imagem](prototipo/05-entrar-conta-por-ativar-desktop.png) | [imagem](prototipo/05-entrar-conta-por-ativar-mobile.png) |
| 06 | Recursos formativos | UC20, UC21 | [imagem](prototipo/06-recursos-desktop.png) | [imagem](prototipo/06-recursos-mobile.png) |
| 07 | Detalhe do recurso | UC24, UC26 | [imagem](prototipo/07-detalhe-recurso-desktop.png) | [imagem](prototipo/07-detalhe-recurso-mobile.png) |
| 08 | Questionário de diagnóstico | UC25 | [imagem](prototipo/08-questionario-diagnostico-desktop.png) | [imagem](prototipo/08-questionario-diagnostico-mobile.png) |
| 09 | Resultado do questionário final | UC27, UC28, UC30 | [imagem](prototipo/09-resultado-questionario-desktop.png) | [imagem](prototipo/09-resultado-questionario-mobile.png) |
| 10 | Perfil | UC10, UC11, UC12, UC22, UC29, UC30 | [imagem](prototipo/10-perfil-desktop.png) | [imagem](prototipo/10-perfil-mobile.png) |
| 11 | Backoffice: painel | UC42, UC43 | [imagem](prototipo/11-backoffice-painel-desktop.png) | [imagem](prototipo/11-backoffice-painel-mobile.png) |
| 12 | Backoffice: editar recurso | UC32, UC39, UC40, UC41 | [imagem](prototipo/12-backoffice-editar-recurso-desktop.png) | [imagem](prototipo/12-backoffice-editar-recurso-mobile.png) |

![Registo em desktop, com o campo do email do encarregado de educação](prototipo/01-registo-desktop.png)

![Detalhe de um recurso em desktop, com os níveis e o percurso de aprendizagem](prototipo/07-detalhe-recurso-desktop.png)

![Painel do backoffice em desktop, com os indicadores e os recursos](prototipo/11-backoffice-painel-desktop.png)

### Navegação no protótipo

Em modo de apresentação, os elementos com ligação levam ao ecrã seguinte:

| De | Elemento | Para |
|---|---|---|
| 01 Registo | «Criar conta» | 02 Registo concluído |
| 01 Registo | «Entrar» | 03 Entrar |
| 02 Registo concluído | «Ir para a página inicial» | 03 Entrar |
| 03 Entrar | «Entrar» | 06 Recursos formativos |
| 04 Entrar com credenciais erradas | «Entrar» | 05 Entrar com a conta por ativar |
| 03 a 05 | «Criar conta» | 01 Registo |
| 06 Recursos formativos | 1.º cartão | 07 Detalhe do recurso |
| 06 Recursos formativos | 3.º cartão (por iniciar) | 08 Questionário de diagnóstico |
| 07 Detalhe do recurso | «Responder ao questionário final» | 09 Resultado |
| 08 Questionário de diagnóstico | «Seguinte» | 07 Detalhe do recurso |
| 09 Resultado | «Ver o meu perfil» | 10 Perfil |
| 11 Painel | «Novo recurso» e «Editar» | 12 Editar recurso |
| 12 Editar recurso | «Recursos formativos» | 11 Painel |

### Decisões de usabilidade

| Decisão | Porquê | Onde |
|---|---|---|
| Desenhar primeiro para 390 px, com um campo por linha e botões de 44 px de altura. | As personas jovens usam sobretudo o telemóvel (RNF01). | Todos os ecrãs |
| O email do encarregado de educação aparece num bloco próprio, com a explicação antes do campo. | O jovem percebe porque é que lhe pedem outro email; a regra P7 (emails diferentes) está na ajuda do campo. | 01 |
| Depois do registo, mostrar os passos que faltam, com os endereços e os prazos. | A conta de um Minor só fica ativa com dois passos; sem isto, o jovem não sabe porque não consegue entrar. | 02, 05 |
| Mensagem genérica para credenciais erradas e mensagem própria para conta por ativar. | Não revelar se o email existe (US_B006), mas explicar o que falta quando a palavra-passe está certa. | 04, 05 |
| Percurso de aprendizagem visível no detalhe do recurso, com o passo atual destacado. | O jovem do 3.º ciclo perde-se entre diagnóstico, níveis e questionário final. | 07 |
| No questionário, progresso («Pergunta 3 de 10») e aviso de que só a tentativa completa fica gravada. | A tentativa é gravada por inteiro ou não é gravada (RNF08). | 08 |
| Resultado com a comparação entre o diagnóstico e o questionário final. | É o que mostra ao jovem o que aprendeu (RF22). | 09 |
| Data de nascimento só de leitura no perfil. | Determina se o User é Minor; alterá-la mudaria o consentimento. | 10 |
| Estado de publicação (Rascunho, Publicado, Arquivado) em todas as listas do backoffice. | A Manager precisa de saber, num relance, o que os jovens já veem. | 11, 12 |
| Cada indicador com uma frase que explica o cálculo. | Os indicadores de aprendizagem não são óbvios para quem não é da área. | 11 |
| Navegação do backoffice numa barra lateral em desktop e numa lista de seleção em mobile. | Mantém as seis secções acessíveis sem um segundo menu escondido. | 11, 12 |
| Textos na 2.ª pessoa, curtos e sem jargão; os termos seguem o glossário em português. | Público dos 12 aos 18 anos (RNF03). | Todos os ecrãs |
| Contraste AA, foco visível e ícones sempre com texto. | Guia de estilo e RNF04. | Todos os ecrãs |
