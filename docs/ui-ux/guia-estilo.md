# Guia de estilo web

O protótipo e o frontend da plataforma Literacia em Saúde usam a mesma paleta, a mesma escala de texto e os mesmos sinais de interação. Numa página de registo, por exemplo, «Criar conta» é a ação principal, a ajuda fica junto ao campo e um erro explica como corrigir o valor.

![Página inicial em tema claro, com navegação horizontal, ação principal verde-petróleo e três cartões da biblioteca](inicio-tema-claro.png)

## Paleta e contraste

A tabela apresenta a cor da frente e a do fundo, por esta ordem, ambas opacas. No protótipo, guardar cada cor com o nome da variável correspondente. No frontend, usar as classes semânticas do tema, como `bg-primary text-primary-foreground`. As variáveis para cada modo estão no [tema do frontend](../../frontend/src/app/globals.css).

| Utilização | Tema claro · frente / fundo | Tema escuro · frente / fundo |
|---|---|---|
| Texto | `#182C32` / `#F7FAF9` · 13,84:1 | `#EDF6F4` / `#112328` · 14,74:1 |
| Cartão | `#182C32` / `#FFFFFF` · 14,53:1 | `#EDF6F4` / `#1A3035` · 12,57:1 |
| Texto auxiliar | `#425C63` / `#EAF1F0` · 6,23:1 | `#B4C9CA` / `#253A40` · 6,91:1 |
| Ação principal | `#FFFFFF` / `#005D64` · 7,64:1 | `#103238` / `#85DFD6` · 8,81:1 |
| Ação secundária | `#134E50` / `#D7EFEB` · 7,81:1 | `#C6EEE8` / `#26464A` · 8,16:1 |
| Realce | `#213F6A` / `#E4EEFC` · 9,04:1 | `#DCEAFE` / `#263B57` · 9,34:1 |
| Sucesso | `#19543A` / `#E1F4E8` · 7,72:1 | `#A8E8BF` / `#193C2D` · 8,67:1 |
| Aviso | `#6C4200` / `#FFF1C9` · 7,73:1 | `#FAD689` / `#483818` · 8,11:1 |
| Erro | `#962A42` / `#FCE8EC` · 6,61:1 | `#FFB3C1` / `#472832` · 7,71:1 |
| Contorno do campo | `#607A80` / `#FFFFFF` · 4,57:1 | `#91AAAF` / `#1A3035` · 5,65:1 |
| Foco | `#004B9A` / `#F7FAF9` · 8,09:1 | `#96C6FF` / `#112328` · 9,13:1 |

| Utilização | Variável da frente | Variável do fundo |
|---|---|---|
| Texto da página | `--foreground` | `--background` |
| Cartão | `--card-foreground` | `--card` |
| Texto auxiliar | `--muted-foreground` | `--muted` |
| Ação principal | `--primary-foreground` | `--primary` |
| Ação secundária | `--secondary-foreground` | `--secondary` |
| Realce de navegação | `--accent-foreground` | `--accent` |
| Sucesso | `--success` | `--success-surface` |
| Aviso | `--warning` | `--warning-surface` |
| Erro | `--destructive` | `--destructive-surface` |
| Limite de um campo | `--input` | `--card` |
| Foco de teclado | `--ring` | `--background` |

### Como verificar um par

Calcular a luminância relativa sRGB das duas cores. Dividir a luminância mais alta acrescida de 0,05 pela mais baixa acrescida de 0,05. Comparar o resultado antes de arredondar. Para texto normal, o mínimo AA é 4,5:1. Para texto grande e para os limites ou indicadores necessários à identificação de controlos, é 3:1. Os pares de texto da tabela passam o limiar de texto normal em ambos os modos. [Contraste de texto nas WCAG 2.1](https://www.w3.org/TR/WCAG21/#contrast-minimum) · [Contraste de elementos de interface](https://www.w3.org/WAI/WCAG21/Understanding/non-text-contrast.html)

Uma superfície translúcida muda a cor final. Por exemplo, ao medir um botão com o ponteiro por cima, recolher a cor resultante sobre o fundo efetivo. Medir também o texto auxiliar sobre cartões e o contorno de foco sobre a superfície que o rodeia. A linha decorativa entre secções usa `--border`. O limite funcional de um campo usa `--input`.

## Tipografia e espaçamento

Usar Geist Sans na interface e Geist Mono em exemplos de código. Escrever títulos curtos e usar maiúsculas como numa frase. Os tamanhos abaixo correspondem a uma base de 16 px e escalam com as preferências de leitura.

| Elemento | Tamanho | Peso | Aplicação |
|---|---|---|---|
| Título de abertura | 36 px em telemóvel, 48 px em ecrã largo | 600 | Uma frase que explica a página |
| Título de secção | 24 px | 600 | Separar blocos de conteúdo |
| Introdução | 18 px | 400 | Explicar o que o jovem pode fazer |
| Corpo | 16 px | 400 | Instruções, notícias e descrições |
| Botão e etiqueta | 14 px | 500 | Verbos de ação e nomes dos campos |
| Ajuda e metadados | 14 px | 400 | Datas, local e ajuda de preenchimento |

Usar uma unidade de 4 px. Reservar 8 px entre ícone e legenda, 16 px entre cartões e nas margens laterais de telemóvel, 24 px no interior dos cartões e 32 px entre grupos. Nos parágrafos de leitura, usar entrelinha de cerca de 1,5 e limitar a largura a cerca de 65 caracteres. Os raios do tema são 6 px para elementos pequenos, 8 px para botões e campos, 10 px de base e 14 px para cartões.

## Ícones

Usar `lucide-react` com traço de 2 unidades na grelha de 24. Aplicar 16 px em botões e ligações, 20 px no símbolo da marca e 24 px nos cartões. O ícone herda a cor do texto.

| Contexto | Ícones Lucide | Texto associado |
|---|---|---|
| Navegação | `House`, `HeartPulse`, `BookOpen`, `CalendarDays` | Início, Áreas de saúde, Notícias, Agenda |
| Acesso e menu | `LogIn`, `Menu` | Entrar, Abrir menu |
| Feedback | `CircleCheck`, `TriangleAlert`, `CircleAlert` | Perfil guardado, Aviso, Campo por corrigir |

Quando o texto já identifica a ação, marcar o ícone com `aria-hidden="true"`. Um botão que só mostra o símbolo do menu precisa de um nome acessível, como «Abrir menu». Em gráficos, associar cada série a uma legenda e a um marcador ou padrão distinto.

## Componentes e interação

| Componente | Aplicação no protótipo e no frontend |
|---|---|
| Botão | Usar `Button` principal para «Guardar» ou «Criar conta». Usar a variante secundária para «Voltar» e a destrutiva para confirmar uma eliminação. Manter a legenda legível em repouso e ao passar o ponteiro. |
| Campo | Associar a etiqueta `Label` ao `Input` pelo identificador. Colocar a ajuda de preenchimento junto do campo. Para uma data de nascimento apenas de leitura, mostrar o valor com a respetiva etiqueta. |
| Erro de validação | Conservar o valor introduzido. Junto ao campo, mostrar `CircleAlert` e uma correção concreta, por exemplo «Introduz um endereço de email com @». Aplicar `aria-invalid` e associar o texto com `aria-describedby`. |
| Sucesso e aviso | Usar a superfície e o texto do respetivo par. «Perfil guardado» confirma a ação. «A sessão termina em breve» explica o aviso. Anunciar mensagens que surgem após uma ação através de uma região de estado. |
| Cartão de recurso | Usar `Card`, com ícone, título do recurso, uma descrição curta e metadados relevantes, como a área de saúde ou a duração. Se todo o cartão abrir o detalhe, usar uma só ligação com foco visível. |
| Cabeçalho | Mostrar a marca e a navegação principal. Identificar a página atual com `aria-current="page"` e um sinal visual. Em ecrã estreito, «Abrir menu» abre o painel lateral. |
| Rodapé | Agrupar as ligações públicas e a identificação do projeto. Preservar a ordem de leitura quando as colunas passam a uma só. |

Ao navegar por teclado, a primeira ligação permite saltar para o conteúdo. O foco usa um contorno sólido de 2 px, afastado 2 px do controlo. Verificar os botões, as ligações, os campos e a abertura e fecho do menu com teclado.

## Exemplo em telemóvel

A captura mostra a página inicial a 390 px, com a classe `.dark` aplicada ao documento. O cabeçalho passa a menu, o título ocupa duas linhas e os cartões ficam numa coluna. Para verificar uma alteração de tema, percorrer também a página a 360 px e comparar com a apresentação em ecrã largo.

![Página inicial em tema escuro a 390 px, com menu compacto, botão principal claro e cartões numa coluna](inicio-tema-escuro-mobile.png)
