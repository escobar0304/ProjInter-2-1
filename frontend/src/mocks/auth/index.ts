import { ApiError } from "@/lib/api"
import { LOGIN_ERROR_CODES } from "@/lib/auth-codes"
import { isMinor, parseDate, type LoginRequest, type RegisterRequest } from "@/lib/auth"

import seedUsers from "./users.json"

/**
 * Serviço simulado de registo e sessão, usado até existirem os endpoints da API
 * (US_B010 e US_B011). Responde com os mesmos formatos e códigos de erro que a
 * API vai ter, para a troca ser só desligar NEXT_PUBLIC_AUTH_MOCK.
 *
 * As contas novas ficam no sessionStorage do browser, só para a demonstração.
 */

export type MockUser = (typeof seedUsers)[number]

const STORAGE_KEY = "mock-auth-users"
const DELAY_MS = 500

const wait = () => new Promise((resolve) => setTimeout(resolve, DELAY_MS))

function readStoredUsers(): MockUser[] {
  try {
    const raw = window.sessionStorage.getItem(STORAGE_KEY)
    return raw ? (JSON.parse(raw) as MockUser[]) : []
  } catch {
    return []
  }
}

function storeUser(user: MockUser) {
  try {
    window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify([...readStoredUsers(), user]))
  } catch {
    // Sem sessionStorage (ex.: modo privado), a conta só existe nesta resposta.
  }
}

export function allUsers(): MockUser[] {
  return [...seedUsers, ...readStoredUsers()]
}

export function findUser(email: string): MockUser | undefined {
  const normalized = email.trim().toLowerCase()
  return allUsers().find((u) => u.email === normalized)
}

/** POST /api/v1/auth/register */
export async function register(body: RegisterRequest) {
  await wait()

  if (findUser(body.email)) {
    throw new ApiError(409, {
      code: "email_in_use",
      message: "Este email já está registado.",
      field: "email",
    })
  }

  const birth = parseDate(body.birth_date)
  const adult = birth !== null && !isMinor(birth)
  if (!adult && !body.guardian_email) {
    throw new ApiError(422, {
      code: "guardian_email_required",
      message: "Indica o email do encarregado de educação.",
      field: "guardian_email",
    })
  }

  storeUser({
    id: allUsers().length + 1,
    name: body.name,
    email: body.email,
    birth_date: body.birth_date,
    school_year: body.school_year,
    preferred_language: body.preferred_language,
    role: "registered_user",
    account_status: "pending_verification",
  })

  return {
    email: body.email,
    account_status: "pending_verification" as const,
    is_minor: !adult,
    guardian_email: adult ? null : body.guardian_email,
  }
}

/**
 * POST /api/v1/auth/verify-email
 *
 * - "token-invalido": link inválido, já usado ou expirado (400 invalid_token);
 * - "token-menor": email confirmado, à espera do consentimento (pending_consent);
 * - qualquer outro: email confirmado e conta ativa (active).
 */
export async function verifyEmail(token: string) {
  await wait()
  if (token === "token-invalido") {
    throw new ApiError(400, {
      code: "invalid_token",
      message: "O link não é válido ou já expirou.",
    })
  }
  return {
    account_status: token === "token-menor" ? ("pending_consent" as const) : ("active" as const),
  }
}

// ---------------------------------------------------------------------------
// Sessão
// ---------------------------------------------------------------------------

/** Palavra-passe de todas as contas de demonstração (dados fictícios). */
export const DEMO_PASSWORD = "Literacia2026"

const SESSION_KEY = "mock-auth-session"
const MAX_ATTEMPTS = 5
const LOCK_MS = 60_000
const failures = new Map<string, { count: number; lockedUntil: number }>()

const inactiveAccounts: Record<string, { code: string; message: string }> = {
  pending_verification: {
    code: LOGIN_ERROR_CODES.emailNotVerified,
    message: "A tua conta ainda não está ativa: falta confirmares o teu email.",
  },
  pending_consent: {
    code: LOGIN_ERROR_CODES.consentPending,
    message: "A tua conta ainda não está ativa: falta a autorização do encarregado de educação.",
  },
  suspended: { code: LOGIN_ERROR_CODES.accountSuspended, message: "A tua conta está suspensa." },
  deactivated: {
    code: LOGIN_ERROR_CODES.accountDeactivated,
    message: "A tua conta foi desativada.",
  },
}

function toSessionUser(user: MockUser) {
  return {
    user: {
      id: user.id,
      name: user.name,
      email: user.email,
      role: user.role,
      preferred_language: user.preferred_language,
    },
  }
}

/** POST /api/v1/auth/login */
export async function login({ email, password }: LoginRequest) {
  await wait()
  const key = email.trim().toLowerCase()
  const attempt = failures.get(key) ?? { count: 0, lockedUntil: 0 }

  // Limite de tentativas por conta (RNF29). A API conta também por IP.
  if (attempt.lockedUntil > Date.now()) {
    throw new ApiError(429, {
      code: LOGIN_ERROR_CODES.tooManyAttempts,
      message: "Demasiadas tentativas. Espera um minuto e tenta novamente.",
    })
  }

  const user = findUser(key)
  if (!user || password !== DEMO_PASSWORD) {
    attempt.count += 1
    if (attempt.count >= MAX_ATTEMPTS) {
      attempt.count = 0
      attempt.lockedUntil = Date.now() + LOCK_MS
    }
    failures.set(key, attempt)
    throw new ApiError(401, {
      code: LOGIN_ERROR_CODES.invalidCredentials,
      message: "Email ou palavra-passe incorretos.",
    })
  }

  failures.delete(key)
  const inactive = inactiveAccounts[user.account_status]
  if (inactive) throw new ApiError(403, inactive)

  try {
    window.sessionStorage.setItem(SESSION_KEY, user.email)
  } catch {
    // Sem sessionStorage, a sessão simulada dura só até recarregar a página.
  }
  return toSessionUser(user)
}

/** POST /api/v1/auth/logout */
export async function logout() {
  await wait()
  try {
    window.sessionStorage.removeItem(SESSION_KEY)
  } catch {
    // Nada a apagar.
  }
}

/** GET /api/v1/auth/me */
export async function me() {
  let email: string | null = null
  try {
    email = window.sessionStorage.getItem(SESSION_KEY)
  } catch {
    email = null
  }
  const user = email ? findUser(email) : undefined
  // Como na API, uma conta que deixou de estar ativa perde a sessão no pedido seguinte.
  if (!user || user.account_status !== "active") {
    throw new ApiError(401, { code: "unauthorized", message: "Inicie sessão para continuar." })
  }
  return toSessionUser(user)
}
