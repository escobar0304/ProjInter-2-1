import { z } from "zod"

import mockLibrary from "@/mocks/biblioteca/biblioteca.json"

const id = z.number().int().positive()
const recordSchema = z.object({
  id,
  content_status_id: id,
  created_at: z.iso.datetime(),
  updated_at: z.iso.datetime(),
})
const translationSchema = z.object({ language_code: z.enum(["pt", "en"]), title: z.string() })
const optionalUrl = z.url().nullable()

export const librarySchema = z.object({
  content_statuses: z.array(z.object({ id, code: z.enum(["draft", "published", "archived"]) })),
  health_areas: z.array(
    recordSchema.extend({
      icon_url: z.string().nullable(),
      image_url: z.string().nullable(),
      video_url: optionalUrl,
    }),
  ),
  health_area_translations: z.array(
    translationSchema.extend({
      health_area_id: id,
      subtitle: z.string().nullable(),
      description: z.string().nullable(),
    }),
  ),
  news_items: z.array(
    recordSchema.extend({
      health_area_id: id.nullable(),
      author: z.string(),
      news_date: z.iso.date(),
      image_url: z.string().nullable(),
    }),
  ),
  news_item_translations: z.array(translationSchema.extend({ news_item_id: id, body: z.string() })),
  activities: z.array(
    recordSchema.extend({
      health_area_id: id.nullable(),
      starts_at: z.iso.datetime(),
      url: optionalUrl,
    }),
  ),
  activity_translations: z.array(
    translationSchema.extend({
      activity_id: id,
      description: z.string().nullable(),
    }),
  ),
})

export type Library = z.infer<typeof librarySchema>
export type LibraryLanguage = "pt" | "en"

/** Fonte temporária até ser acordado o contrato dos endpoints públicos. */
export async function loadLibrary(): Promise<Library> {
  return librarySchema.parse(mockLibrary)
}

export function publishedStatusId(library: Library) {
  return library.content_statuses.find((status) => status.code === "published")?.id
}

export function formatLibraryDate(value: string, language: LibraryLanguage, withTime = false) {
  return new Intl.DateTimeFormat(language === "pt" ? "pt-PT" : "en-GB", {
    dateStyle: "long",
    ...(withTime ? { timeStyle: "short" as const } : {}),
    timeZone: "Europe/Lisbon",
  }).format(new Date(withTime ? value : value + "T12:00:00Z"))
}
