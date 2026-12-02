import { z } from "zod"

/**
 * Cliente da API Flask (ADR-0005).
 *
 * - Os pedidos vão para /api/v1 na mesma origem: o Nginx (ou o `next dev`)
 *   encaminha-os para o Flask, por isso não há CORS.
 * - O cookie da sessão (ADR-0003) segue em todos os pedidos.
 * - Os pedidos que alteram dados levam o token CSRF no cabeçalho X-CSRFToken,
 *   lido do cookie csrf_token que a API envia.
 * - As respostas são validadas com zod antes de chegarem aos componentes.
 */
export const API_BASE = "/api/v1"

/** Formato comum dos erros da API (ADR-0005): código, mensagem e campo em causa. */
export const apiErrorSchema = z.object({
  code: z.string(),
  message: z.string(),
  field: z.string().nullish(),
})

export type ApiErrorBody = z.infer<typeof apiErrorSchema>

export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly field?: string | null

  constructor(status: number, body: ApiErrorBody) {
    super(body.message)
    this.name = "ApiError"
    this.status = status
    this.code = body.code
    this.field = body.field
  }
}

type ApiRequestInit = Omit<RequestInit, "body"> & { body?: unknown }

const SAFE_METHODS = new Set(["GET", "HEAD", "OPTIONS"])

function readCookie(name: string): string | undefined {
  if (typeof document === "undefined") return undefined
  const match = document.cookie.split("; ").find((part) => part.startsWith(`${name}=`))
  return match ? decodeURIComponent(match.slice(name.length + 1)) : undefined
}

/**
 * Faz um pedido à API e valida a resposta com o schema indicado.
 *
 * @example
 * const user = await apiFetch("/users/me", userSchema)
 */
export async function apiFetch<T extends z.ZodType>(
  path: string,
  schema: T,
  { body, headers, ...init }: ApiRequestInit = {},
): Promise<z.infer<T>> {
  const method = (init.method ?? "GET").toUpperCase()
  const csrfToken = SAFE_METHODS.has(method) ? undefined : readCookie("csrf_token")

  const response = await fetch(`${API_BASE}${path}`, {
    credentials: "same-origin",
    headers: {
      Accept: "application/json",
      ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
      ...(csrfToken ? { "X-CSRFToken": csrfToken } : {}),
      ...headers,
    },
    body: body !== undefined ? JSON.stringify(body) : undefined,
    ...init,
  })

  const data: unknown = response.status === 204 ? null : await response.json().catch(() => null)

  if (!response.ok) {
    const parsed = apiErrorSchema.safeParse(data)
    throw new ApiError(
      response.status,
      parsed.success
        ? parsed.data
        : { code: "unexpected_error", message: "Ocorreu um erro inesperado. Tente novamente." },
    )
  }

  return schema.parse(data)
}
