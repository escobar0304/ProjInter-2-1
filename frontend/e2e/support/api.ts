import { expect, type APIRequestContext } from "@playwright/test"

/** Palavra-passe das contas de demonstração (database/seed/dados_exemplo.py, US_B016). */
export const PASSWORD = "Literacia2026"

export const ACCOUNTS = {
  /** Aluna adulta: faz o percurso. */
  ana: "ana.silva@exemplo.invalid",
  /** Aluna menor, com o consentimento aceite. Nenhum teste a inscreve em recursos. */
  ines: "ines.rocha@exemplo.invalid",
  manager: "marta.ferreira@exemplo.invalid",
} as const

/** Pedido à API com a sessão do contexto e o token CSRF (ADR-0003). Falha se a API recusar. */
export async function callApi<T = unknown>(
  request: APIRequestContext,
  method: "GET" | "POST" | "PATCH" | "DELETE",
  path: string,
  data?: unknown,
): Promise<T> {
  let csrf = await csrfToken(request)
  if (!csrf) {
    await request.get("/api/v1/health")
    csrf = await csrfToken(request)
  }
  const response = await request.fetch(`/api/v1${path}`, {
    method,
    data,
    headers: { "X-CSRFToken": csrf ?? "" },
  })
  expect(response.ok(), `${method} ${path}: ${response.status()} ${await response.text()}`).toBe(
    true,
  )
  return (response.status() === 204 ? undefined : await response.json()) as T
}

async function csrfToken(request: APIRequestContext) {
  const { cookies } = await request.storageState()
  return cookies.find((cookie) => cookie.name === "csrf_token")?.value
}

/** Inicia sessão sem passar pelo formulário, para os testes que não são sobre o login. */
export async function logIn(request: APIRequestContext, email: string) {
  await callApi(request, "POST", "/auth/login", { email, password: PASSWORD })
}
