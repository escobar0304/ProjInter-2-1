"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { SESSION_QUERY_KEY } from "@/hooks/use-session"
import {
  confirmPasswordReset,
  decideConsent,
  lookupConsent,
  lookupRevocation,
  requestPasswordReset,
  revokeConsent,
  eraseConsentData,
  type ConsentDetails,
} from "@/lib/account"

/** Pedido de consentimento do link ?token= (UC05). Não se repete: o token é de quem o recebeu. */
export function useConsent(token: string | null) {
  return useQuery({
    queryKey: ["consent", token],
    queryFn: () => lookupConsent(token ?? ""),
    enabled: token !== null,
    retry: false,
    staleTime: Infinity,
  })
}

export function useDecideConsent(token: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (decision: "accept" | "refuse") => decideConsent(token, decision),
    onSuccess: (details) => queryClient.setQueryData<ConsentDetails>(["consent", token], details),
    // Se o pedido mudou entretanto (já respondido, expirado), volta a lê-lo.
    onError: () => queryClient.invalidateQueries({ queryKey: ["consent", token] }),
  })
}

/** Autorização que o Guardian pode retirar (UC06, RF45). */
export function useRevocation(token: string | null) {
  return useQuery({
    queryKey: ["consent-revocation", token],
    queryFn: () => lookupRevocation(token ?? ""),
    enabled: token !== null,
    retry: false,
    staleTime: Infinity,
  })
}

export function useRevokeConsent(token: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => revokeConsent(token),
    onSuccess: (details) =>
      queryClient.setQueryData<ConsentDetails>(["consent-revocation", token], details),
    onError: () => queryClient.invalidateQueries({ queryKey: ["consent-revocation", token] }),
  })
}

/** RF49: a eliminação imediata. Depois dela, a página mostra o resultado sem voltar a pedir o link. */
export function useEraseConsentData(token: string) {
  return useMutation({ mutationFn: () => eraseConsentData(token) })
}

export function useRequestPasswordReset() {
  return useMutation({ mutationFn: requestPasswordReset })
}

/** A palavra-passe nova termina as sessões abertas (RNF33), incluindo a deste browser. */
export function useConfirmPasswordReset(token: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (password: string) => confirmPasswordReset(token, password),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: SESSION_QUERY_KEY }),
  })
}
