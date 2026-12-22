import { z } from "zod"

import { ApiError, apiFetch } from "@/lib/api"
import { msg } from "@/lib/i18n"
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
  { value: "female", label: msg("Feminino") },
  { value: "male", label: msg("Masculino") },
  { value: "other", label: msg("Outro") },
  { value: "prefer_not_to_say", label: msg("Prefiro não indicar") },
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

const emailMessage = msg("Escreve um email válido, por exemplo nome@exemplo.pt.")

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
      .min(1, msg("Escreve o teu nome."))
      .max(100, msg("O nome pode ter até 100 caracteres.")),
    email: z
      .string()
      .trim()
      .min(1, msg("Escreve o teu email."))
      .max(254, msg("O email pode ter até 254 caracteres."))
      .pipe(z.email(emailMessage)),
    password: z
      .string()
      .min(8, msg("A palavra-passe precisa de pelo menos 8 caracteres."))
      .max(128, msg("A palavra-passe pode ter até 128 caracteres."))
      .regex(/\p{L}/u, msg("A palavra-passe precisa de pelo menos uma letra."))
      .regex(/\d/, msg("A palavra-passe precisa de pelo menos um número.")),
    birthDate: z
      .string()
      .min(1, msg("Indica a tua data de nascimento."))
      .refine((v) => parseDate(v) !== null, msg("Indica uma data válida."))
      .refine((v) => {
        const date = parseDate(v)
        return date === null || date <= new Date()
      }, msg("A data de nascimento não pode ser no futuro."))
      .refine((v) => {
        const date = parseDate(v)
        return date === null || date.getFullYear() >= 1900
      }, msg("Confirma o ano de nascimento.")),
    schoolYear: z
      .string()
      .min(1, msg("Escolhe o teu ano de escolaridade."))
      .refine(
        (v) => (SCHOOL_YEARS as readonly number[]).includes(Number(v)),
        msg("Escolhe um ano entre o 7.º e o 12.º."),
      ),
    gender: z.union([z.enum(genderValues), z.literal("")]),
    language: z.enum(["pt", "en"]),
    guardianEmail: z.string().trim(),
    privacyAccepted: z
      .boolean()
      .refine((v) => v, msg("Para criar conta, tens de aceitar a política de privacidade.")),
  })
  .superRefine((data, ctx) => {
    const birth = parseDate(data.birthDate)
    if (!birth || !isMinor(birth)) return

    // Caminho do Minor: o email do Guardian é obrigatório e diferente do do User (RF03, P7).
    if (data.guardianEmail === "") {
      ctx.addIssue({
        code: "custom",
        path: ["guardianEmail"],
        message: msg("Como tens menos de 18 anos, indica o email do teu encarregado de educação."),
      })
    } else if (!z.email().safeParse(data.guardianEmail).success) {
      ctx.addIssue({ code: "custom", path: ["guardianEmail"], message: emailMessage })
    } else if (data.guardianEmail.toLowerCase() === data.email.trim().toLowerCase()) {
      ctx.addIssue({
        code: "custom",
        path: ["guardianEmail"],
        message: msg("O email do encarregado de educação tem de ser diferente do teu."),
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

// ---------------------------------------------------------------------------
// Verificação do email (UC04): o link do email abre /verificar-email?token=...
// ---------------------------------------------------------------------------

/** Resposta de POST /api/v1/auth/verify-email: um Minor fica à espera do consentimento. */
export const verifyEmailResponseSchema = z.object({
  account_status: z.enum(["active", "pending_consent"]),
})

export type VerifyEmailResponse = z.infer<typeof verifyEmailResponseSchema>

/**
 * O link costuma abrir-se num browser que ainda não falou com a API, sem o cookie CSRF.
 * Nesse caso, um pedido GET à API cria-o antes do POST.
 */
export async function ensureCsrfCookie() {
  if (!document.cookie.split("; ").some((part) => part.startsWith("csrf_token="))) {
    await apiFetch("/health", z.unknown())
  }
}

export async function verifyEmail(token: string): Promise<VerifyEmailResponse> {
  if (USE_AUTH_MOCK) return verifyEmailResponseSchema.parse(await mockAuth.verifyEmail(token))
  await ensureCsrfCookie()
  return apiFetch("/auth/verify-email", verifyEmailResponseSchema, {
    method: "POST",
    body: { token },
  })
}

// ---------------------------------------------------------------------------
// Sessão (UC07 e UC09). A sessão é um cookie HttpOnly gerido pelo Flask (ADR-0003):
// o frontend nunca lê o cookie, só pergunta à API quem é o User da sessão.
// ---------------------------------------------------------------------------

export const ROLES = ["registered_user", "manager", "administrator"] as const

/** User da sessão, devolvido pelo login e por GET /api/v1/auth/me. */
export const sessionUserSchema = z.object({
  id: z.number().int().positive(),
  name: z.string(),
  email: z.email(),
  role: z.enum(ROLES),
  preferred_language: z.enum(["pt", "en"]),
})

export type SessionUser = z.infer<typeof sessionUserSchema>

export const sessionResponseSchema = z.object({ user: sessionUserSchema })

export const loginFormSchema = z.object({
  email: z.string().trim().min(1, msg("Escreve o teu email.")).pipe(z.email(emailMessage)),
  password: z.string().min(1, msg("Escreve a tua palavra-passe.")),
})

export type LoginFormValues = z.input<typeof loginFormSchema>
export type LoginRequest = z.output<typeof loginFormSchema>

export { LOGIN_ERROR_CODES } from "@/lib/auth-codes"

/** POST /api/v1/auth/login: cria a sessão e devolve o User. */
export async function login(body: LoginRequest): Promise<SessionUser> {
  const data = USE_AUTH_MOCK
    ? sessionResponseSchema.parse(await mockAuth.login(body))
    : await apiFetch("/auth/login", sessionResponseSchema, { method: "POST", body })
  return data.user
}

/** POST /api/v1/auth/logout: termina a sessão (o Flask apaga o cookie). */
export async function logout(): Promise<void> {
  if (USE_AUTH_MOCK) return mockAuth.logout()
  await apiFetch("/auth/logout", z.null(), { method: "POST" })
}

/** GET /api/v1/auth/me: User da sessão, ou null se não houver sessão (401). */
export async function getSession(): Promise<SessionUser | null> {
  try {
    const data = USE_AUTH_MOCK
      ? sessionResponseSchema.parse(await mockAuth.me())
      : await apiFetch("/auth/me", sessionResponseSchema)
    return data.user
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return null
    throw error
  }
}

/** Iniciais para o avatar do cabeçalho (ex.: «Beatriz Lopes» → «BL»). */
export function initials(name: string): string {
  const parts = name.trim().split(/\s+/)
  const first = parts[0]?.[0] ?? ""
  const last = parts.length > 1 ? parts[parts.length - 1][0] : ""
  return (first + last).toUpperCase()
}

/**
 * Endereço para onde voltar depois do login. Só aceita caminhos internos,
 * para o parâmetro não servir para redirecionar para outro site.
 */
export function safeNextPath(value: string | null): string | null {
  if (!value || !value.startsWith("/") || value.startsWith("//") || value.startsWith("/\\")) {
    return null
  }
  return value
}
