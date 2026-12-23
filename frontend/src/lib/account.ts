import { z } from "zod"

import { apiFetch } from "@/lib/api"
import { ensureCsrfCookie } from "@/lib/auth"
import { msg } from "@/lib/i18n"

/**
 * Conta completa (US_C019): consentimento parental (UC05, UC06) e recuperação da
 * palavra-passe (UC08). As páginas abrem-se a partir de links enviados por email, com
 * ?token=..., muitas vezes num browser que ainda não falou com a API: por isso, cada pedido
 * garante primeiro o cookie CSRF.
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
  /** RF49: quando os dados do Minor são eliminados, se não houver um pedido novo. */
  erase_at: z.iso.datetime({ offset: true }).nullable(),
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
  notRevoked: "consent_not_revoked",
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

/** RF49: depois de revogar, o Guardian elimina já os dados do Minor. O link deixa de existir. */
export const eraseConsentData = (token: string) => post("/auth/consent/erase", z.null(), { token })

// ---------------------------------------------------------------------------
// Recuperação da palavra-passe (UC08)
// ---------------------------------------------------------------------------

export const passwordResetRequestSchema = z.object({
  email: z
    .string()
    .trim()
    .min(1, msg("Escreve o teu email."))
    .pipe(z.email(msg("Escreve um email válido, por exemplo nome@exemplo.pt."))),
})

export const newPasswordSchema = z
  .object({
    password: z
      .string()
      .min(8, msg("A palavra-passe precisa de pelo menos 8 caracteres."))
      .max(128, msg("A palavra-passe pode ter até 128 caracteres."))
      .regex(/\p{L}/u, msg("A palavra-passe precisa de pelo menos uma letra."))
      .regex(/\d/, msg("A palavra-passe precisa de pelo menos um número.")),
    confirmation: z.string().min(1, msg("Repete a palavra-passe nova.")),
  })
  .refine((data) => data.password === data.confirmation, {
    path: ["confirmation"],
    message: msg("As duas palavras-passe têm de ser iguais."),
  })

export type NewPasswordValues = z.input<typeof newPasswordSchema>

/** Resposta 202: a mesma mensagem, exista ou não a conta (RNF32). */
export const messageResponseSchema = z.object({ message: z.string() })

export const requestPasswordReset = (email: string) =>
  post("/auth/password-reset", messageResponseSchema, { email: email.trim().toLowerCase() })

export const confirmPasswordReset = (token: string, password: string) =>
  post("/auth/password-reset/confirm", z.null(), { token, password })
