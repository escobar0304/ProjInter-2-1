"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { SESSION_QUERY_KEY, useSession } from "@/hooks/use-session"
import { ApiError } from "@/lib/api"
import { sessionUserSchema, type SessionUser } from "@/lib/auth"
import { getProfile, updateProfile } from "@/lib/profile"

export function useProfile() {
  const { user, status } = useSession()
  const queryClient = useQueryClient()
  return useQuery({
    queryKey: ["profile", user?.id],
    enabled: status === "authenticated",
    queryFn: async ({ signal }) => {
      try {
        return await getProfile(signal)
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

export function useUpdateProfile() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: updateProfile,
    onSuccess: (profile) => {
      const session = queryClient.getQueryData<SessionUser | null>(SESSION_QUERY_KEY)
      if (session?.id === profile.id) {
        queryClient.setQueryData(["profile", profile.id], profile)
        queryClient.setQueryData(SESSION_QUERY_KEY, sessionUserSchema.parse(profile))
      }
    },
    onError: (error) => {
      if (error instanceof ApiError && error.status === 401) {
        queryClient.setQueryData(SESSION_QUERY_KEY, null)
        queryClient.removeQueries({ queryKey: ["profile"] })
      }
    },
  })
}
