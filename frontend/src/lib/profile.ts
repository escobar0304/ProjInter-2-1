import { z } from "zod"

import { apiFetch } from "@/lib/api"
import { msg } from "@/lib/i18n"
import { sessionUserSchema } from "@/lib/auth"

export const profileSchema = sessionUserSchema.extend({
  birth_date: z.iso.date(),
  school_year: z.number().int().min(7).max(12).nullable(),
  gender: z.enum(["female", "male", "other", "prefer_not_to_say"]).nullable(),
  photo_url: z.string().nullable(),
})

export const profileFormSchema = z.object({
  name: z
    .string()
    .trim()
    .min(1, msg("Escreve o teu nome."))
    .max(100, msg("O nome pode ter até 100 caracteres.")),
  school_year: z.enum(["", "7", "8", "9", "10", "11", "12"]),
  gender: z.enum(["", "female", "male", "other", "prefer_not_to_say"]),
  preferred_language: z.enum(["pt", "en"]),
})

export type Profile = z.infer<typeof profileSchema>
export type ProfileFormValues = z.infer<typeof profileFormSchema>

export function getProfile(signal?: AbortSignal) {
  return apiFetch("/users/me", profileSchema, { signal })
}

export function updateProfile(values: ProfileFormValues) {
  const parsed = profileFormSchema.parse(values)
  return apiFetch("/users/me", profileSchema, {
    method: "PATCH",
    body: {
      name: parsed.name,
      gender: parsed.gender || null,
      preferred_language: parsed.preferred_language,
      ...(parsed.school_year ? { school_year: Number(parsed.school_year) } : {}),
    },
  })
}

/** Só o idioma preferido (seletor de idioma do cabeçalho, US_C019). */
export function updateLanguage(language: "pt" | "en") {
  return apiFetch("/users/me", profileSchema, {
    method: "PATCH",
    body: { preferred_language: language },
  })
}
