"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import {
  decideConsent,
  lookupConsent,
  lookupRevocation,
  revokeConsent,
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
