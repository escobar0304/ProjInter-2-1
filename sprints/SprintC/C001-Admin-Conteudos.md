# C001 — Área de administração: recursos, áreas de saúde e categorias

| | |
|---|---|
| User Story | US_C001 ([issue #92](https://github.com/escobar0304/ProjInter-2-1/issues/92)) |
| Branch | `feature/C001-Admin-Conteudos` |
| Responsável | Diogo Escobar |

## Objetivo

Permitir ao Manager criar, consultar, alterar e remover os recursos formativos (workshops e webinars), as áreas de saúde e as categorias (UC31 a UC34, UC40; RF26, RF27, RF30). É o catálogo que os alunos usam nas US_C003 e US_C004.

A US é entregue em duas partes:

1. a API (este documento);
2. as páginas `/admin` do frontend, num Pull Request seguinte.

## O que foi feito

### API do backoffice

Novo módulo `backend/app/content/`. Os endpoints do backoffice estão em `/api/v1/admin` e exigem a permissão `content.manage`, que têm o Manager e o Administrator. Sem sessão, a resposta é 401; com outro perfil, é 403.

| Pedido | Resposta |
|---|---|
| `GET /health-areas?status=` | Lista de áreas de saúde, com o número de recursos de cada uma |
| `POST /health-areas` | `201` com a área criada |
| `GET`, `PATCH /health-areas/<id>` | `200` com a área |
| `DELETE /health-areas/<id>` | `200` com `{"id", "result": "deleted"}` ou `"archived"` |
| `GET /categories?status=`, `POST /categories` | Lista de categorias (com o número de publicações) ou categoria criada |
| `GET`, `PATCH`, `DELETE /categories/<id>` | Categoria ou resultado da remoção |
| `GET /resources?status=&health_area_id=&type=&q=` | Lista resumida (nome em português, número de níveis e de inscrições), do mais recente para o mais antigo |
| `POST /resources` | `201` com o recurso completo |
| `GET`, `PATCH`, `DELETE /resources/<id>` | Recurso com textos, níveis e materiais, ou resultado da remoção |
| `POST /resources/<id>/levels` | `201` com o recurso; sem `position`, o nível fica no fim |
| `PATCH`, `DELETE /levels/<id>` | Recurso atualizado |
| `POST /resources/<id>/materials` | `201` com o recurso |
| `DELETE /materials/<id>` | Recurso atualizado |

Os textos vêm por idioma, em `translations`. O português é obrigatório e o inglês é opcional. Exemplo de criação de um recurso:

```json
{
  "health_area_id": 3,
  "type": "workshop",
  "status": "draft",
  "video_url": "https://...",
  "translations": {
    "pt": { "name": "Dormir bem", "description": "Hábitos de sono" },
    "en": { "name": "Sleeping well" }
  }
}
```

### Leitura pública

Os endpoints públicos estão em `/api/v1` e não precisam de sessão:

- `GET /health-areas` e `GET /health-areas/<id>`, com `?lang=pt|en`;
- `GET /categories`, com `?lang=pt|en`.

Só devolvem conteúdo publicado, no idioma pedido, ou em português se não houver tradução. Vão substituir os mocks das páginas públicas no frontend.

### Testes

31 testes em `backend/tests/test_content_admin.py`. Cobrem:

- autorização (401, 403, Manager e Administrator) e CSRF;
- validação por campo;
- os três estados;
- a regra de publicação;
- a remoção ou arquivo;
- os níveis e os materiais;
- a leitura pública nos dois idiomas;
- o registo de auditoria.

A suite do backend passa de 162 para 193 testes. Os testes correm no CI já existente, sem passos novos.

## Decisões

- **Remover um conteúdo em uso arquiva-o, não o apaga.** Isto aplica-se a:
  - um recurso com inscrições;
  - uma área de saúde com recursos, publicações, notícias ou atividades;
  - uma categoria com publicações.

  O histórico dos alunos e as métricas não se perdem. A resposta diz o que aconteceu (`deleted` ou `archived`). Os restantes conteúdos são apagados, e a base de dados remove os textos, os níveis e os materiais (`ON DELETE CASCADE`).
- **Um recurso só é publicado numa área de saúde publicada.** Caso contrário, a resposta é `409 health_area_not_published`, para o aluno nunca ver um recurso dentro de uma área escondida.
- **Os níveis de um recurso com inscrições não se apagam** (`409 resource_in_use`): arquivam-se com `PATCH status=archived`.
- **`PATCH` só com os campos enviados.** Numa tradução, `null` remove esse idioma. O português não se pode remover.
- **Endereços** (`*_url`, `file_url`): só `https://`, `http://` ou um caminho da plataforma (`/uploads/...`). Recusa `javascript:` e `//dominio`.
- **Auditoria:** cada criação, alteração, arquivo e remoção fica em `audit_events`, com o autor (RNF34).
- **A pesquisa pública dos recursos (`GET /api/v1/resources`) fica na US_C003,** com a inscrição, para não haver dois endpoints iguais. Aqui ficam só as áreas de saúde e as categorias públicas.

## Como verificar

1. Arrancar com `docker compose up` e entrar como `marta.ferreira@exemplo.invalid` (Manager).
2. Criar uma área de saúde com `POST /api/v1/admin/health-areas` e o token CSRF. Depois criar um recurso, e confirmar que publicar o recurso com a área em rascunho dá 409.
3. Publicar a área e confirmar que aparece em `GET /api/v1/health-areas`, sem sessão.
4. Correr os testes:

   ```bash
   cd backend && pytest tests/test_content_admin.py
   ```

## Pendente

- Páginas `/admin` do frontend: listas, formulários, confirmação de remoção e acesso só para Manager e Administrator. É a segunda parte desta US.
- Ligar as páginas públicas das áreas de saúde aos endpoints novos, em vez dos mocks.
- Carregar ficheiros (imagens e materiais) em vez de indicar o endereço, seguindo o ADR-0004 e o RNF38.
