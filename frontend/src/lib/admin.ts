import { z } from "zod"

import { apiFetch } from "@/lib/api"
import { msg, type TFunction } from "@/lib/i18n"

/**
 * Backoffice dos conteúdos (US_C001): áreas de saúde, categorias e recursos formativos,
 * com Levels e materiais de apoio. Endpoints em /api/v1/admin (permissão content.manage).
 *
 * Os textos vão por idioma em `translations`: o português é obrigatório e o inglês é
 * opcional. Num PATCH, `null` numa tradução remove esse idioma.
 */

export const STATUSES = [
  { value: "draft", label: msg("Rascunho") },
  { value: "published", label: msg("Publicado") },
  { value: "archived", label: msg("Arquivado") },
] as const

export const RESOURCE_TYPES = [
  { value: "workshop", label: msg("Workshop") },
  { value: "webinar", label: msg("Webinar") },
] as const

export type Status = (typeof STATUSES)[number]["value"]
export type ResourceType = (typeof RESOURCE_TYPES)[number]["value"]
export type Language = "pt" | "en"

const statusSchema = z.enum(["draft", "published", "archived"])
const typeSchema = z.enum(["workshop", "webinar"])
const id = z.number().int().positive()

function translations<T extends z.ZodType>(text: T) {
  return z.object({ pt: text.optional(), en: text.optional() })
}

const healthAreaTextSchema = z.object({
  title: z.string(),
  subtitle: z.string().nullable(),
  description: z.string().nullable(),
})
const categoryTextSchema = z.object({ name: z.string() })
const resourceTextSchema = z.object({ name: z.string(), description: z.string().nullable() })
const levelTextSchema = z.object({ title: z.string(), description: z.string().nullable() })

export const adminHealthAreaSchema = z.object({
  id,
  status: statusSchema,
  icon_url: z.string().nullable(),
  image_url: z.string().nullable(),
  video_url: z.string().nullable(),
  translations: translations(healthAreaTextSchema),
  resource_count: z.number().int(),
  created_at: z.iso.datetime({ offset: true }),
  updated_at: z.iso.datetime({ offset: true }),
})

export const adminCategorySchema = z.object({
  id,
  status: statusSchema,
  translations: translations(categoryTextSchema),
  publication_count: z.number().int(),
})

export const levelSchema = z.object({
  id,
  position: z.number().int(),
  status: statusSchema,
  video_url: z.string().nullable(),
  translations: translations(levelTextSchema),
})

export const materialSchema = z.object({
  id,
  title: z.string(),
  file_url: z.string(),
  language: z.enum(["pt", "en"]),
  level_id: id.nullable(),
})

export const resourceSummarySchema = z.object({
  id,
  health_area_id: id,
  type: typeSchema,
  status: statusSchema,
  name: z.string(),
  level_count: z.number().int(),
  enrollment_count: z.number().int(),
  updated_at: z.iso.datetime({ offset: true }),
})

export const resourceSchema = z.object({
  id,
  health_area_id: id,
  type: typeSchema,
  status: statusSchema,
  video_url: z.string().nullable(),
  image_url: z.string().nullable(),
  badge_image_url: z.string().nullable(),
  translations: translations(resourceTextSchema),
  levels: z.array(levelSchema),
  materials: z.array(materialSchema),
  enrollment_count: z.number().int(),
  created_at: z.iso.datetime({ offset: true }),
  updated_at: z.iso.datetime({ offset: true }),
})

export const removalSchema = z.object({ id, result: z.enum(["deleted", "archived"]) })

export type AdminHealthArea = z.infer<typeof adminHealthAreaSchema>
export type AdminCategory = z.infer<typeof adminCategorySchema>
export type Level = z.infer<typeof levelSchema>
export type Material = z.infer<typeof materialSchema>
export type ResourceSummary = z.infer<typeof resourceSummarySchema>
export type Resource = z.infer<typeof resourceSchema>
export type Removal = z.infer<typeof removalSchema>

// ---------------------------------------------------------------------------
// Validação dos formulários (a validação final é sempre da API)
// ---------------------------------------------------------------------------

const required = (max: number, message: string) =>
  z.string().trim().min(1, message).max(max, `Pode ter até ${max} caracteres.`)
const optional = (max?: number) =>
  max ? z.string().trim().max(max, `Pode ter até ${max} caracteres.`) : z.string().trim()
const url = z
  .string()
  .trim()
  .max(500, msg("O endereço pode ter até 500 caracteres."))
  .refine(
    (value) => value === "" || (/^(https?:\/\/|\/)/.test(value) && !value.startsWith("//")),
    msg("Escreve um endereço que comece por https:// ou por /."),
  )

export const healthAreaFormSchema = z.object({
  status: statusSchema,
  title_pt: required(150, msg("Escreve o título em português.")),
  subtitle_pt: optional(255),
  description_pt: optional(),
  title_en: optional(150),
  subtitle_en: optional(255),
  description_en: optional(),
  icon_url: url,
  image_url: url,
  video_url: url,
})

export const categoryFormSchema = z.object({
  status: statusSchema,
  name_pt: required(80, msg("Escreve o nome em português.")),
  name_en: optional(80),
})

export const resourceFormSchema = z.object({
  health_area_id: z.string().regex(/^\d+$/, msg("Escolhe a área de saúde.")),
  type: typeSchema,
  status: statusSchema,
  name_pt: required(150, msg("Escreve o nome em português.")),
  description_pt: optional(),
  name_en: optional(150),
  description_en: optional(),
  video_url: url,
  image_url: url,
  badge_image_url: url,
})

export const levelFormSchema = z.object({
  status: statusSchema,
  title_pt: required(150, msg("Escreve o título do nível.")),
  description_pt: optional(),
  title_en: optional(150),
  description_en: optional(),
  video_url: url,
})

export const materialFormSchema = z.object({
  title: required(150, msg("Escreve o título do material.")),
  file_url: url.refine((value) => value !== "", msg("Indica o endereço do ficheiro.")),
  language: z.enum(["pt", "en"]),
  level_id: z.string(),
})

export type HealthAreaFormValues = z.infer<typeof healthAreaFormSchema>
export type CategoryFormValues = z.infer<typeof categoryFormSchema>
export type ResourceFormValues = z.infer<typeof resourceFormSchema>
export type LevelFormValues = z.infer<typeof levelFormSchema>
export type MaterialFormValues = z.infer<typeof materialFormSchema>

/** "" → null, para os campos opcionais. */
const orNull = (value: string) => (value === "" ? null : value)

/** Texto em inglês: com o campo principal vazio, o idioma é removido (null). */
function english<T extends Record<string, string | null>>(main: string, text: T) {
  return main === "" ? null : text
}

// ---------------------------------------------------------------------------
// Conversão entre os dados da API e os valores dos formulários
// ---------------------------------------------------------------------------

export function healthAreaToForm(area?: AdminHealthArea): HealthAreaFormValues {
  const pt = area?.translations.pt
  const en = area?.translations.en
  return {
    status: area?.status ?? "draft",
    title_pt: pt?.title ?? "",
    subtitle_pt: pt?.subtitle ?? "",
    description_pt: pt?.description ?? "",
    title_en: en?.title ?? "",
    subtitle_en: en?.subtitle ?? "",
    description_en: en?.description ?? "",
    icon_url: area?.icon_url ?? "",
    image_url: area?.image_url ?? "",
    video_url: area?.video_url ?? "",
  }
}

function healthAreaBody(values: HealthAreaFormValues) {
  return {
    status: values.status,
    icon_url: orNull(values.icon_url),
    image_url: orNull(values.image_url),
    video_url: orNull(values.video_url),
    translations: {
      pt: {
        title: values.title_pt,
        subtitle: orNull(values.subtitle_pt),
        description: orNull(values.description_pt),
      },
      en: english(values.title_en, {
        title: values.title_en,
        subtitle: orNull(values.subtitle_en),
        description: orNull(values.description_en),
      }),
    },
  }
}

export function categoryToForm(category?: AdminCategory): CategoryFormValues {
  return {
    status: category?.status ?? "draft",
    name_pt: category?.translations.pt?.name ?? "",
    name_en: category?.translations.en?.name ?? "",
  }
}

function categoryBody(values: CategoryFormValues) {
  return {
    status: values.status,
    translations: {
      pt: { name: values.name_pt },
      en: english(values.name_en, { name: values.name_en }),
    },
  }
}

export function resourceToForm(resource?: Resource): ResourceFormValues {
  const pt = resource?.translations.pt
  const en = resource?.translations.en
  return {
    health_area_id: resource ? String(resource.health_area_id) : "",
    type: resource?.type ?? "workshop",
    status: resource?.status ?? "draft",
    name_pt: pt?.name ?? "",
    description_pt: pt?.description ?? "",
    name_en: en?.name ?? "",
    description_en: en?.description ?? "",
    video_url: resource?.video_url ?? "",
    image_url: resource?.image_url ?? "",
    badge_image_url: resource?.badge_image_url ?? "",
  }
}

function resourceBody(values: ResourceFormValues) {
  return {
    health_area_id: Number(values.health_area_id),
    type: values.type,
    status: values.status,
    video_url: orNull(values.video_url),
    image_url: orNull(values.image_url),
    badge_image_url: orNull(values.badge_image_url),
    translations: {
      pt: { name: values.name_pt, description: orNull(values.description_pt) },
      en: english(values.name_en, {
        name: values.name_en,
        description: orNull(values.description_en),
      }),
    },
  }
}

export function levelToForm(level?: Level): LevelFormValues {
  return {
    status: level?.status ?? "draft",
    title_pt: level?.translations.pt?.title ?? "",
    description_pt: level?.translations.pt?.description ?? "",
    title_en: level?.translations.en?.title ?? "",
    description_en: level?.translations.en?.description ?? "",
    video_url: level?.video_url ?? "",
  }
}

function levelBody(values: LevelFormValues) {
  return {
    status: values.status,
    video_url: orNull(values.video_url),
    translations: {
      pt: { title: values.title_pt, description: orNull(values.description_pt) },
      en: english(values.title_en, {
        title: values.title_en,
        description: orNull(values.description_en),
      }),
    },
  }
}

/** Na criação, um idioma removido (null) simplesmente não se envia. */
function forCreate<T extends { translations: { en: unknown } }>(body: T) {
  const { en, ...rest } = body.translations
  return { ...body, translations: en === null ? rest : body.translations }
}

// ---------------------------------------------------------------------------
// Pedidos
// ---------------------------------------------------------------------------

const ADMIN = "/admin"

export const listHealthAreas = (signal?: AbortSignal) =>
  apiFetch(`${ADMIN}/health-areas`, z.array(adminHealthAreaSchema), { signal })

export const saveHealthArea = (values: HealthAreaFormValues, areaId?: number) =>
  areaId
    ? apiFetch(`${ADMIN}/health-areas/${areaId}`, adminHealthAreaSchema, {
        method: "PATCH",
        body: healthAreaBody(values),
      })
    : apiFetch(`${ADMIN}/health-areas`, adminHealthAreaSchema, {
        method: "POST",
        body: forCreate(healthAreaBody(values)),
      })

export const removeHealthArea = (areaId: number) =>
  apiFetch(`${ADMIN}/health-areas/${areaId}`, removalSchema, { method: "DELETE" })

export const listCategories = (signal?: AbortSignal) =>
  apiFetch(`${ADMIN}/categories`, z.array(adminCategorySchema), { signal })

export const saveCategory = (values: CategoryFormValues, categoryId?: number) =>
  categoryId
    ? apiFetch(`${ADMIN}/categories/${categoryId}`, adminCategorySchema, {
        method: "PATCH",
        body: categoryBody(values),
      })
    : apiFetch(`${ADMIN}/categories`, adminCategorySchema, {
        method: "POST",
        body: forCreate(categoryBody(values)),
      })

export const removeCategory = (categoryId: number) =>
  apiFetch(`${ADMIN}/categories/${categoryId}`, removalSchema, { method: "DELETE" })

export type ResourceFilters = {
  status?: Status | ""
  type?: ResourceType | ""
  health_area_id?: string
  q?: string
}

export function listResources(filters: ResourceFilters, signal?: AbortSignal) {
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(filters)) {
    if (value) params.set(key, value)
  }
  const query = params.size ? `?${params}` : ""
  return apiFetch(`${ADMIN}/resources${query}`, z.array(resourceSummarySchema), { signal })
}

export const getResource = (resourceId: number, signal?: AbortSignal) =>
  apiFetch(`${ADMIN}/resources/${resourceId}`, resourceSchema, { signal })

export const saveResource = (values: ResourceFormValues, resourceId?: number) =>
  resourceId
    ? apiFetch(`${ADMIN}/resources/${resourceId}`, resourceSchema, {
        method: "PATCH",
        body: resourceBody(values),
      })
    : apiFetch(`${ADMIN}/resources`, resourceSchema, {
        method: "POST",
        body: forCreate(resourceBody(values)),
      })

export const removeResource = (resourceId: number) =>
  apiFetch(`${ADMIN}/resources/${resourceId}`, removalSchema, { method: "DELETE" })

export const saveLevel = (resourceId: number, values: LevelFormValues, levelId?: number) =>
  levelId
    ? apiFetch(`${ADMIN}/levels/${levelId}`, resourceSchema, {
        method: "PATCH",
        body: levelBody(values),
      })
    : apiFetch(`${ADMIN}/resources/${resourceId}/levels`, resourceSchema, {
        method: "POST",
        body: forCreate(levelBody(values)),
      })

export const moveLevel = (levelId: number, position: number) =>
  apiFetch(`${ADMIN}/levels/${levelId}`, resourceSchema, {
    method: "PATCH",
    body: { position },
  })

export const removeLevel = (levelId: number) =>
  apiFetch(`${ADMIN}/levels/${levelId}`, resourceSchema, { method: "DELETE" })

export const addMaterial = (resourceId: number, values: MaterialFormValues) =>
  apiFetch(`${ADMIN}/resources/${resourceId}/materials`, resourceSchema, {
    method: "POST",
    body: {
      title: values.title,
      file_url: values.file_url,
      language: values.language,
      level_id: values.level_id ? Number(values.level_id) : null,
    },
  })

export const removeMaterial = (materialId: number) =>
  apiFetch(`${ADMIN}/materials/${materialId}`, resourceSchema, { method: "DELETE" })

// ---------------------------------------------------------------------------
// Apresentação
// ---------------------------------------------------------------------------

export function statusLabel(status: Status) {
  return STATUSES.find((item) => item.value === status)?.label ?? status
}

export function typeLabel(type: ResourceType) {
  return RESOURCE_TYPES.find((item) => item.value === type)?.label ?? type
}

export function removalMessage(removal: Removal, name: string, t: TFunction) {
  return removal.result === "deleted"
    ? t("«{name}» foi removido.", { name })
    : t("«{name}» está em uso e foi arquivado, para não perder o histórico.", { name })
}

/** Erros de validação do zod → mensagem por campo (primeira de cada um). */
export function fieldErrors(error: z.ZodError) {
  const fields: Record<string, string> = {}
  for (const issue of error.issues) {
    const key = String(issue.path[0])
    fields[key] ??= issue.message
  }
  return fields
}

/**
 * Campo da API (ex.: "translations.pt.title") → nome do campo no formulário ("title_pt").
 */
export function formFieldFromApi(field: string | null | undefined) {
  if (!field) return undefined
  const match = /^translations\.(pt|en)\.(\w+)$/.exec(field)
  return match ? `${match[2]}_${match[1]}` : field
}
