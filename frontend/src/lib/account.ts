import { z } from "zod"

import { apiFetch } from "@/lib/api"
import { ensureCsrfCookie } from "@/lib/auth"

/**
 * Conta completa (US_C019): consentimento parental (UC05, UC06). As páginas abrem-se a
 * partir de links enviados por email, com ?token=..., muitas vezes num browser que ainda não
 * falou com a API: por isso, cada pedido garante primeiro o cookie CSRF.
 *
 * Estes endpoints usam sempre a API (não há versão simulada em src/mocks/auth/).
 */

export const CONSENT_STATUSES = ["pending", "accepted", "refused", "revoked", "expired"] as const

/** Pedido de consentimento como o Guardian o vê (POST /auth/consent/lookup e seguintes). */
export const consentDetailsSchema = z.object({
  status: z.enum(CONSENT_STATUSES),
  minor_name: z.string(),
  guardian_email: z.string(),
  requested_at: z.iso.datetime({ offset: true }),
  expires_at: z.iso.datetime({ offset: true }),
  decided_at: z.iso.datetime({ offset: true }).nullable(),
  revoked_at: z.iso.datetime({ offset: true }).nullable(),
  language: z.enum(["pt", "en"]),
  document_version: z.string(),
  document: z.string(),
})

export type ConsentDetails = z.infer<typeof consentDetailsSchema>

/** Códigos de erro dos links do Guardian. */
export const CONSENT_ERROR_CODES = {
  invalidToken: "invalid_token",
  alreadyDecided: "consent_already_decided",
  expired: "consent_expired",
  notActive: "consent_not_active",
  adult: "user_is_adult",
} as const

async function post<T extends z.ZodType>(path: string, schema: T, body: unknown) {
  await ensureCsrfCookie()
  return apiFetch(path, schema, { method: "POST", body })
}

export const lookupConsent = (token: string) =>
  post("/auth/consent/lookup", consentDetailsSchema, { token })

export const decideConsent = (token: string, decision: "accept" | "refuse") =>
  post("/auth/consent/decide", consentDetailsSchema, { token, decision })

export const lookupRevocation = (token: string) =>
  post("/auth/consent/revocation/lookup", consentDetailsSchema, { token })

export const revokeConsent = (token: string) =>
  post("/auth/consent/revoke", consentDetailsSchema, { token })
