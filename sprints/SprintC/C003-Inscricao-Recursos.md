# C003 — Inscrição num recurso formativo e acesso ao conteúdo

| | |
|---|---|
| User Story | US_C003 ([#94](https://github.com/escobar0304/ProjInter-2-1/issues/94)) |
| Branch | `feature/C003-Inscricao-Recursos` |
| Responsável | Pedro Vale |

## O que foi feito

- Em `/recursos`, o aluno pesquisa workshops e webinars publicados e consulta as suas inscrições e respetivos estados.
- Em `/recursos/ver?id=<id>`, o aluno inscreve-se, segue o percurso diagnóstico → conteúdo → final e pode abrir cada nível em separado.
- Os ficheiros e as gravações do volume são pedidos à API com a sessão do aluno. A API valida a inscrição, o diagnóstico e o estado de publicação em cada pedido, incluindo pedidos diretos ao ficheiro.
- A interface está disponível em português e inglês. Os textos da API usam a tradução pedida ou o português quando falta a tradução.

Todos os pedidos abaixo têm o prefixo `/api/v1`.

| Pedido | Resposta |
|---|---|
| `GET /resources?lang=&q=&health_area_id=&type=&level=&page=&page_size=` | Catálogo de recursos e áreas publicados. A pesquisa por texto usa o nome e a descrição em PT e EN. |
| `GET /resources/<id>?lang=` | Recurso, metadados dos níveis publicados, identificadores e tipos dos questionários publicados e a inscrição da sessão, se existir. |
| `POST /resources/<id>/enrollments` | `201` na primeira inscrição, `200` com a inscrição existente quando se repete o pedido. |
| `GET /users/me/enrollments?lang=` | Inscrições do utilizador autenticado, com estado e disponibilidade do recurso. |
| `POST /resources/<id>/content?lang=` | Gravação e materiais gerais. Regista a primeira abertura se o recurso não tiver níveis publicados. |
| `POST /resources/<id>/levels/<level_id>/content?lang=` | Descrição, gravação, materiais e progresso do nível. Enviar `{"completed": false}` ao abrir ou `{"completed": true}` ao concluir. |
| `GET /resources/<id>/materials/<material_id>/download` | Ficheiro de apoio para descarregar. |
| `GET /resources/<id>/video` e `GET /resources/<id>/levels/<level_id>/video` | Gravação do recurso ou do nível, com suporte de pedidos parciais. |

## Decisões

- `level` é a posição de um nível publicado (1, 2, 3…). A página começa em 1 e tem 12 resultados por omissão.
- Os pedidos reservados exigem sessão (`401`). Com sessão, a falta de inscrição ou de tentativa do diagnóstico publicado devolve `403 not_enrolled` ou `403 diagnostic_required`. Quando não há diagnóstico publicado, a inscrição basta.
- Abrir um nível regista progresso a 0. O botão «Marcar como concluído» grava 100. Reabrir não reduz o progresso. Sem níveis publicados, só a primeira abertura preenche `content_accessed_at`. A C005 lê esses registos para desbloquear o questionário final.
- A inscrição repetida usa a restrição de unicidade da base de dados e devolve a inscrição existente, incluindo quando chegam dois pedidos em simultâneo.
- Os ficheiros reservados usam caminhos relativos ao volume `uploads`, ou caminhos com o prefixo `/uploads/` já aceite pelo backoffice. A API devolve ligações de transferência autenticadas, e o Nginx serve o volume através de uma localização interna. Em desenvolvimento com Flask, configurar `UPLOADS_ROOT` para a pasta privada local. As gravações locais podem usar MP4, WebM ou Ogg Video (`.ogv`).

## Como verificar

1. Correr `pytest tests/test_enrollments.py` no backend com uma base de dados de teste descartável em `TEST_DATABASE_URL`.
2. Em `/recursos`, filtrar por texto, área, tipo e posição. Abrir um recurso, iniciar sessão e inscrever-se. Confirmar que aparece em «As minhas inscrições».
3. Com um diagnóstico publicado, confirmar o bloqueio do conteúdo e de um endereço direto de ficheiro. Responder ao diagnóstico e confirmar que o conteúdo abre.
4. Concluir todos os níveis publicados, ou abrir o conteúdo de um recurso sem níveis. Confirmar que a C005 já permite responder ao final.
5. Para testar uma transferência no Docker, colocar um ficheiro no volume `uploads` e associá-lo a um recurso publicado pelo backoffice. Confirmar que o endereço interno do Nginx é inacessível diretamente e que o endereço da API entrega o ficheiro só após a inscrição e o diagnóstico.

## Pendente

- A página `/questionarios/responder?id=<id>` pertence à US_C004. A US_C003 fornece as ligações e o estado de desbloqueio.
- Colocar no volume os ficheiros ou gravações que ainda estejam configurados no backoffice com endereços externos.
