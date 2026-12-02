import { ApiError } from "@/lib/api"
import { isMinor, parseDate, type RegisterRequest } from "@/lib/auth"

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
