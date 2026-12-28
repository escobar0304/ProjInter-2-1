"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { useI18n } from "@/hooks/use-i18n"
import {
  enrollInResource,
  getMyEnrollments,
  getResource,
  openLevelContent,
  openResourceContent,
  searchResources,
  type ResourceFilters,
} from "@/lib/training"

export function useTrainingSearch(filters: ResourceFilters, page: number) {
  const { language } = useI18n()
  return useQuery({
    queryKey: ["training-search", language, filters, page],
    queryFn: ({ signal }) => searchResources(filters, page, language, signal),
    retry: false,
  })
}

export function useTrainingResource(id: number, userId: number | null) {
  const { language } = useI18n()
  return useQuery({
    queryKey: ["training-resource", id, userId, language],
    queryFn: ({ signal }) => getResource(id, language, signal),
    retry: false,
  })
}

export function useMyEnrollments(userId: number) {
  const { language } = useI18n()
  return useQuery({
    queryKey: ["my-enrollments", userId, language],
    queryFn: ({ signal }) => getMyEnrollments(language, signal),
    retry: false,
  })
}

function useRefreshEnrollment(id: number) {
  const queryClient = useQueryClient()
  return () =>
    Promise.all([
      queryClient.invalidateQueries({ queryKey: ["training-resource", id] }),
      queryClient.invalidateQueries({ queryKey: ["my-enrollments"] }),
    ])
}

export function useEnroll(id: number) {
  const refresh = useRefreshEnrollment(id)
  return useMutation({ mutationFn: () => enrollInResource(id), onSuccess: refresh })
}

export function useOpenTrainingContent(id: number) {
  const { language } = useI18n()
  const refresh = useRefreshEnrollment(id)
  return useMutation({ mutationFn: () => openResourceContent(id, language), onSuccess: refresh })
}

export function useOpenTrainingLevel(id: number, level: number) {
  const { language } = useI18n()
  const refresh = useRefreshEnrollment(id)
  return useMutation({
    mutationFn: (completed: boolean) => openLevelContent(id, level, language, completed),
    onSuccess: refresh,
  })
}
