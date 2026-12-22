import { z } from "zod"

import { apiFetch } from "@/lib/api"
import { msg } from "@/lib/i18n"

/**
 * Gestão das contas pelo Administrator (US_C011; UC46, UC47). Endpoints em
 * /api/v1/admin/users, com a permissão user.manage. Quem decide é sempre a API: o
 * Administrator não altera a própria conta e fica sempre um Administrator ativo (RF47).
 */

export const ROLES = [
  { value: "registered_user", label: msg("Utilizador registado") },
  { value: "manager", label: msg("Gestor de conteúdos") },
  { value: "administrator", label: msg("Administrador") },
] as const

export const ACCOUNT_STATUSES = [
  { value: "pending_verification", label: msg("Email por confirmar") },
  { value: "pending_consent", label: msg("À espera do encarregado") },
  { value: "active", label: msg("Ativa") },
  { value: "suspended", label: msg("Suspensa") },
  { value: "deactivated", label: msg("Desativada") },
] as const

/** Os estados que o Administrator escolhe; os pendentes vêm do registo e do consentimento. */
export const SETTABLE_STATUSES = ["active", "suspended", "deactivated"] as const

export const CONSENT_STATUSES = [
  { value: "pending", label: msg("Pedido ao encarregado por responder") },
  { value: "accepted", label: msg("Autorizado pelo encarregado") },
  { value: "refused", label: msg("Recusado pelo encarregado") },
  { value: "revoked", label: msg("Autorização retirada") },
  { value: "expired", label: msg("Pedido ao encarregado expirado") },
] as const

export type Role = (typeof ROLES)[number]["value"]
export type AccountStatus = (typeof ACCOUNT_STATUSES)[number]["value"]
export type SettableStatus = (typeof SETTABLE_STATUSES)[number]

const datetime = z.iso.datetime({ offset: true })

export const accountSchema = z.object({
  id: z.number().int().positive(),
  name: z.string(),
  email: z.string(),
  role: z.enum(["registered_user", "manager", "administrator"]),
  status: z.enum(["pending_verification", "pending_consent", "active", "suspended", "deactivated"]),
  birth_date: z.iso.date(),
  is_minor: z.boolean(),
  school_year: z.number().int().nullable(),
  email_verified: z.boolean(),
  consent_status: z.enum(["pending", "accepted", "refused", "revoked", "expired"]).nullable(),
  created_at: datetime,
  last_login_at: datetime.nullable(),
  status_changed_at: datetime,
})

export const accountPageSchema = z.object({
  items: z.array(accountSchema),
  total: z.number().int(),
  page: z.number().int(),
  page_size: z.number().int(),
})

export type Account = z.infer<typeof accountSchema>
export type AccountPage = z.infer<typeof accountPageSchema>

export type AccountFilters = {
  search?: string
  role?: Role | ""
  status?: AccountStatus | ""
  page?: number
}

export type AccountChanges = {
  role?: Role
  status?: SettableStatus
  birth_date?: string
  guardian_email?: string
}

const USERS = "/admin/users"

export function listAccounts(filters: AccountFilters, signal?: AbortSignal) {
  const params = new URLSearchParams()
  if (filters.search?.trim()) params.set("search", filters.search.trim())
  if (filters.role) params.set("role", filters.role)
  if (filters.status) params.set("status", filters.status)
  if (filters.page && filters.page > 1) params.set("page", String(filters.page))
  const query = params.size ? `?${params}` : ""
  return apiFetch(`${USERS}${query}`, accountPageSchema, { signal })
}

export const updateAccount = (id: number, changes: AccountChanges) =>
  apiFetch(`${USERS}/${id}`, accountSchema, { method: "PATCH", body: changes })

export const label = <T extends string>(
  options: readonly { value: T; label: string }[],
  value: T,
) => options.find((option) => option.value === value)?.label ?? value

/** Idade numa data, como na API (age_on): os anos fazem-se no dia do aniversário. */
export function ageOn(birthDate: string, today = new Date()) {
  const [year, month, day] = birthDate.split("-").map(Number)
  const birthdayPassed =
    today.getMonth() + 1 > month || (today.getMonth() + 1 === month && today.getDate() >= day)
  return today.getFullYear() - year - (birthdayPassed ? 0 : 1)
}

export const ADULT_AGE = 18 // D02
