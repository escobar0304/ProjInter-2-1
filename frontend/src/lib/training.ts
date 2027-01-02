import { z } from "zod"

import { apiFetch } from "@/lib/api"
import type { Language } from "@/lib/i18n"

const resourceSchema = z.object({
  id: z.number(),
  health_area_id: z.number(),
  type: z.enum(["workshop", "webinar"]),
  language: z.enum(["pt", "en"]),
  name: z.string(),
  description: z.string().nullable(),
})

const enrollmentSchema = z.object({
  id: z.number(),
  training_resource_id: z.number(),
  status: z.enum(["not_started", "in_progress", "completed"]),
  enrolled_at: z.string(),
  content_accessed_at: z.string().nullable(),
  completed_at: z.string().nullable(),
})

const myEnrollmentSchema = enrollmentSchema.extend({
  resource_name: z.string().nullable(),
  resource_available: z.boolean(),
  // Primeira tentativa de cada questionário (US_C009). O Decimal da API chega como texto.
  diagnostic_score: z.coerce.number().nullable(),
  final_score: z.coerce.number().nullable(),
})

const resourcePageSchema = z.object({
  items: z.array(resourceSchema),
  page: z.number(),
  page_size: z.number(),
  total: z.number(),
})

const levelSchema = z.object({
  id: z.number(),
  position: z.number(),
  title: z.string().nullable(),
  progress: z.number().nullable(),
})

const resourceDetailSchema = resourceSchema.extend({
  levels: z.array(levelSchema),
  questionnaires: z.array(z.object({ id: z.number(), type: z.enum(["diagnostic", "final"]) })),
  enrollment: enrollmentSchema.nullable(),
  blocked_reason: z.enum(["not_enrolled", "diagnostic_required"]).nullable(),
})

const contentSchema = z.object({
  video_url: z
    .string()
    .regex(/^\/api\/v1\/resources\/\d+\/(levels\/\d+\/)?video$/)
    .nullable(),
  materials: z.array(
    z.object({
      id: z.number(),
      title: z.string(),
      language: z.enum(["pt", "en"]),
      download_url: z.string().regex(/^\/api\/v1\/resources\/\d+\/materials\/\d+\/download$/),
    }),
  ),
})

const levelContentSchema = contentSchema.extend({
  description: z.string().nullable(),
  progress: z.number(),
})

export type ResourceFilters = {
  q: string
  health_area_id: string
  type: string
  level: string
}

export type ResourceDetail = z.infer<typeof resourceDetailSchema>
export type TrainingLevel = z.infer<typeof levelSchema>
export type TrainingContent = z.infer<typeof contentSchema>
export type MyEnrollment = z.infer<typeof myEnrollmentSchema>
export type EnrollmentStatus = z.infer<typeof enrollmentSchema>["status"]

export function searchResources(
  filters: ResourceFilters,
  page: number,
  language: Language,
  signal: AbortSignal,
) {
  const search = new URLSearchParams({ lang: language, page: String(page) })
  for (const [key, value] of Object.entries(filters)) {
    if (value) search.set(key, value)
  }
  return apiFetch(`/resources?${search}`, resourcePageSchema, { signal })
}

export function getResource(id: number, language: Language, signal: AbortSignal) {
  return apiFetch(`/resources/${id}?lang=${language}`, resourceDetailSchema, { signal })
}

export function getMyEnrollments(language: Language, signal: AbortSignal) {
  return apiFetch(`/users/me/enrollments?lang=${language}`, z.array(myEnrollmentSchema), { signal })
}

export function enrollInResource(id: number) {
  return apiFetch(`/resources/${id}/enrollments`, enrollmentSchema, { method: "POST" })
}

export function openResourceContent(id: number, language: Language) {
  return apiFetch(`/resources/${id}/content?lang=${language}`, contentSchema, { method: "POST" })
}

export function openLevelContent(
  id: number,
  level: number,
  language: Language,
  completed: boolean,
) {
  return apiFetch(`/resources/${id}/levels/${level}/content?lang=${language}`, levelContentSchema, {
    method: "POST",
    body: { completed },
  })
}
