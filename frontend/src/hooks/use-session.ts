"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { getSession, login, logout, type SessionUser } from "@/lib/auth"

export const SESSION_QUERY_KEY = ["session"] as const

export type SessionStatus = "loading" | "authenticated" | "guest"

/**
 * Estado da sessão no frontend. A sessão é um cookie HttpOnly do Flask (ADR-0003):
 * o frontend pergunta à API quem é o User (GET /api/v1/auth/me) e guarda a resposta
 * na cache do TanStack Query, partilhada por todos os componentes.
 *
 * @example
 * const { user, status } = useSession()
 * if (status === "authenticated") return <p>Olá, {user.name}</p>
 */
export function useSession() {
  const query = useQuery({
    queryKey: SESSION_QUERY_KEY,
    queryFn: getSession,
    staleTime: 5 * 60_000,
    retry: false,
    // Com um User em cache, o regresso da rede não volta a perguntar: se a sessão tivesse
    // expirado, o RequireSession fechava a página e perdia-se o que estava a ser escrito
    // (US_C004). O pedido seguinte à API diz que a sessão terminou.
    refetchOnReconnect: (query) => !query.state.data,
  })

  const user: SessionUser | null = query.data ?? null
  const status: SessionStatus = query.isPending ? "loading" : user ? "authenticated" : "guest"

  return {
    user,
    status,
    isManager: user?.role === "manager" || user?.role === "administrator",
    isAdministrator: user?.role === "administrator",
    /** Volta a perguntar à API (ex.: depois de alterar o perfil). */
    refresh: query.refetch,
  }
}

/** Início de sessão (UC07). Em caso de sucesso, a sessão fica logo disponível no useSession. */
export function useLogin() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: login,
    onSuccess: (user) => {
      queryClient.setQueryData(SESSION_QUERY_KEY, user)
    },
  })
}

/** Fim de sessão (UC09). Apaga a sessão e todos os dados pessoais guardados em cache. */
export function useLogout() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: logout,
    onSettled: () => {
      queryClient.removeQueries({ predicate: (q) => q.queryKey[0] !== SESSION_QUERY_KEY[0] })
      queryClient.setQueryData(SESSION_QUERY_KEY, null)
    },
  })
}
