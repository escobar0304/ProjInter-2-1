"use client"

import { useQuery } from "@tanstack/react-query"
import { z } from "zod"

import { apiFetch } from "@/lib/api"

const healthSchema = z.object({ status: z.literal("ok") })

/**
 * Estado da API Flask. Serve de exemplo de uma query com TanStack Query e zod;
 * o endpoint é criado na estrutura do backend (US_B021).
 */
export function useApiHealth() {
  return useQuery({
    queryKey: ["health"],
    queryFn: () => apiFetch("/health", healthSchema),
    retry: false,
    refetchInterval: 60_000,
  })
}
