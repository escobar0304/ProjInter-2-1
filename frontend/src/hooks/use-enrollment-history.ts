"use client"

import { useQuery, useQueryClient } from "@tanstack/react-query"

import { useI18n } from "@/hooks/use-i18n"
import { SESSION_QUERY_KEY, useSession } from "@/hooks/use-session"
import { ApiError } from "@/lib/api"
import { getMyEnrollments } from "@/lib/training"

/**
 * As minhas inscrições, com o estado e as classificações (US_C009). Partilha a cache com a
 * lista da US_C003, que se atualiza depois de uma inscrição ou de um questionário. Se a
 * sessão já tiver terminado, avisa o resto da aplicação.
 */
export function useEnrollmentHistory() {
  const { user, status } = useSession()
  const { language } = useI18n()
  const queryClient = useQueryClient()
  return useQuery({
    queryKey: ["my-enrollments", user?.id, language],
    enabled: status === "authenticated",
    queryFn: async ({ signal }) => {
      try {
        return await getMyEnrollments(language, signal)
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) {
          queryClient.setQueryData(SESSION_QUERY_KEY, null)
        }
        throw error
      }
    },
    retry: false,
  })
}
