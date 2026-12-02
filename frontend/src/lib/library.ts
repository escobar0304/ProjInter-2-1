import { z } from "zod"

import { ApiError } from "@/lib/api"
import healthAreas from "@/mocks/biblioteca/health-areas.json"
import news from "@/mocks/biblioteca/news.json"
import activities from "@/mocks/biblioteca/activities.json"

const id = z.number().int().positive()

export const healthAreaSchema = z.object({
  id,
  title: z.string(),
  subtitle: z.string().nullable(),
  description: z.string().nullable(),
})
export const newsItemSchema = z.object({
  id,
  title: z.string(),
  body: z.string(),
  news_date: z.iso.date(),
  author: z.string(),
})
export const activitySchema = z.object({
  id,
  title: z.string(),
  description: z.string().nullable(),
  starts_at: z.iso.datetime({ offset: true }),
  url: z.url().nullable(),
})
export const healthAreasSchema = z.array(healthAreaSchema)
export const newsSchema = z.array(newsItemSchema)
export const activitiesSchema = z.array(activitySchema)

// Respostas mock dos endpoints públicos, já publicadas, traduzidas e ordenadas pela API.
export async function loadHealthAreas() {
  return healthAreasSchema.parse(healthAreas)
}
export async function loadNews() {
  return newsSchema.parse(news)
}
export async function loadActivities() {
  return activitiesSchema.parse(activities)
}

export async function loadNewsItem(value: string | null) {
  const item = news.find((item) => String(item.id) === value)
  if (!item) {
    throw new ApiError(404, { code: "not_found", message: "Notícia não encontrada." })
  }
  return newsItemSchema.parse(item)
}

export function formatLibraryDate(value: string, withTime = false) {
  return new Intl.DateTimeFormat("pt-PT", {
    dateStyle: "long",
    ...(withTime ? { timeStyle: "short" as const } : {}),
    timeZone: "Europe/Lisbon",
  }).format(new Date(withTime ? value : value + "T12:00:00Z"))
}
