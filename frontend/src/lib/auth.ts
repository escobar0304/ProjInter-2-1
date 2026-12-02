import { z } from "zod"

import { apiFetch } from "@/lib/api"
import * as mockAuth from "@/mocks/auth"

/**
 * Registo e sessão (serviço de domínio Registration, ADR-0003).
 *
 * Enquanto os endpoints da API não existirem (US_B010 e US_B011), os pedidos vão
 * para o serviço simulado em src/mocks/auth/, mas só em desenvolvimento: um build
 * de produção usa sempre a API, a não ser que NEXT_PUBLIC_AUTH_MOCK=true.
 * Em desenvolvimento, NEXT_PUBLIC_AUTH_MOCK=false passa a usar a API Flask.
 */
export const USE_AUTH_MOCK =
  process.env.NEXT_PUBLIC_AUTH_MOCK === "true" ||
  (process.env.NODE_ENV === "development" && process.env.NEXT_PUBLIC_AUTH_MOCK !== "false")

/** Idade a partir da qual não é preciso consentimento parental (pressuposto D02). */
export const ADULT_AGE = 18

export const SCHOOL_YEARS = [7, 8, 9, 10, 11, 12] as const

export const GENDERS = [
  { value: "female", label: "Feminino" },
  { value: "male", label: "Masculino" },
  { value: "other", label: "Outro" },
  { value: "prefer_not_to_say", label: "Prefiro não indicar" },
] as const

export const LANGUAGES = [
  { value: "pt", label: "Português" },
  { value: "en", label: "English" },
] as const

const genderValues = GENDERS.map((g) => g.value) as [string, ...string[]]

// ---------------------------------------------------------------------------
// Datas
// ---------------------------------------------------------------------------

/** Converte "AAAA-MM-DD" (campo de data) numa data local, ou devolve null. */
export function parseDate(value: string): Date | null {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value)
  if (!match) return null
  const [, y, m, d] = match.map(Number)
  const date = new Date(y, m - 1, d)
  // Recusa datas como 2010-02-31, que o Date passaria para março.
  if (date.getFullYear() !== y || date.getMonth() !== m - 1 || date.getDate() !== d) return null
  return date
}

/** Idade em anos completos numa data (por omissão, hoje). */
export function ageOn(birthDate: Date, today = new Date()): number {
  let age = today.getFullYear() - birthDate.getFullYear()
  const beforeBirthday =
    today.getMonth() < birthDate.getMonth() ||
    (today.getMonth() === birthDate.getMonth() && today.getDate() < birthDate.getDate())
  if (beforeBirthday) age -= 1
  return age
}

/** Um User é Minor se tiver menos de 18 anos à data do registo (D02). */
export function isMinor(birthDate: Date, today = new Date()): boolean {
  return ageOn(birthDate, today) < ADULT_AGE
}

// ---------------------------------------------------------------------------
// Registo (UC01 e UC03)
// ---------------------------------------------------------------------------

const emailMessage = "Escreve um email válido, por exemplo nome@exemplo.pt."

/**
 * Formulário de registo. Segue o modelo relacional (tabela users) e o fluxograma
 * do registo (docs/bpmn/registo-utilizador.md), incluindo o pressuposto P7.
 * A validação final é sempre do backend (US_B010).
 */
export const registerFormSchema = z
  .object({
    name: z
      .string()
      .trim()
      .min(1, "Escreve o teu nome.")
      .max(100, "O nome pode ter até 100 caracteres."),
    email: z
      .string()
      .trim()
      .min(1, "Escreve o teu email.")
      .max(254, "O email pode ter até 254 caracteres.")
      .pipe(z.email(emailMessage)),
    password: z
      .string()
      .min(8, "A palavra-passe precisa de pelo menos 8 caracteres.")
      .max(128, "A palavra-passe pode ter até 128 caracteres.")
      .regex(/\p{L}/u, "A palavra-passe precisa de pelo menos uma letra.")
      .regex(/\d/, "A palavra-passe precisa de pelo menos um número."),
    birthDate: z
      .string()
      .min(1, "Indica a tua data de nascimento.")
      .refine((v) => parseDate(v) !== null, "Indica uma data válida.")
      .refine((v) => {
        const date = parseDate(v)
        return date === null || date <= new Date()
      }, "A data de nascimento não pode ser no futuro.")
      .refine((v) => {
        const date = parseDate(v)
        return date === null || date.getFullYear() >= 1900
      }, "Confirma o ano de nascimento."),
    schoolYear: z
      .string()
      .min(1, "Escolhe o teu ano de escolaridade.")
      .refine(
        (v) => (SCHOOL_YEARS as readonly number[]).includes(Number(v)),
        "Escolhe um ano entre o 7.º e o 12.º.",
      ),
    gender: z.union([z.enum(genderValues), z.literal("")]),
    language: z.enum(["pt", "en"]),
    guardianEmail: z.string().trim(),
    privacyAccepted: z
      .boolean()
      .refine((v) => v, "Para criar conta, tens de aceitar a política de privacidade."),
  })
  .superRefine((data, ctx) => {
    const birth = parseDate(data.birthDate)
    if (!birth || !isMinor(birth)) return

    // Caminho do Minor: o email do Guardian é obrigatório e diferente do do User (RF03, P7).
    if (data.guardianEmail === "") {
      ctx.addIssue({
        code: "custom",
        path: ["guardianEmail"],
        message: "Como tens menos de 18 anos, indica o email do teu encarregado de educação.",
      })
    } else if (!z.email().safeParse(data.guardianEmail).success) {
      ctx.addIssue({ code: "custom", path: ["guardianEmail"], message: emailMessage })
    } else if (data.guardianEmail.toLowerCase() === data.email.trim().toLowerCase()) {
      ctx.addIssue({
        code: "custom",
        path: ["guardianEmail"],
        message: "O email do encarregado de educação tem de ser diferente do teu.",
      })
    }
  })

export type RegisterFormValues = z.input<typeof registerFormSchema>
export type RegisterFormField = keyof RegisterFormValues

/** Corpo do pedido POST /api/v1/auth/register, com os nomes das colunas da tabela users. */
export const registerRequestSchema = z.object({
  name: z.string(),
  email: z.email(),
  password: z.string(),
  birth_date: z.iso.date(),
  school_year: z.number().int().min(7).max(12),
  gender: z.string().nullable(),
  preferred_language: z.enum(["pt", "en"]),
  guardian_email: z.email().nullable(),
  privacy_accepted: z.literal(true),
})

export type RegisterRequest = z.infer<typeof registerRequestSchema>

/** Resposta 201: a conta fica em Pending Verification (e, para um Minor, à espera do consentimento). */
export const registerResponseSchema = z.object({
  email: z.email(),
  account_status: z.literal("pending_verification"),
  is_minor: z.boolean(),
  guardian_email: z.email().nullable(),
})

export type RegisterResponse = z.infer<typeof registerResponseSchema>

/** Campos da API (snake_case) correspondentes aos campos do formulário, para mostrar os erros. */
export const registerApiFields: Record<string, RegisterFormField> = {
  name: "name",
  email: "email",
  password: "password",
  birth_date: "birthDate",
  school_year: "schoolYear",
  gender: "gender",
  preferred_language: "language",
  guardian_email: "guardianEmail",
  privacy_accepted: "privacyAccepted",
}

export function toRegisterRequest(values: RegisterFormValues): RegisterRequest {
  const birth = parseDate(values.birthDate)
  const minor = birth ? isMinor(birth) : false
  return {
    name: values.name.trim(),
    email: values.email.trim().toLowerCase(),
    password: values.password,
    birth_date: values.birthDate,
    school_year: Number(values.schoolYear),
    gender: values.gender === "" ? null : values.gender,
    preferred_language: values.language,
    guardian_email: minor ? values.guardianEmail.trim().toLowerCase() : null,
    privacy_accepted: true,
  }
}

export async function registerUser(body: RegisterRequest): Promise<RegisterResponse> {
  if (USE_AUTH_MOCK) return registerResponseSchema.parse(await mockAuth.register(body))
  return apiFetch("/auth/register", registerResponseSchema, { method: "POST", body })
}
