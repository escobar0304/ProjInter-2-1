"use client"

import { useQuery } from "@tanstack/react-query"

import { useI18n } from "@/hooks/use-i18n"
import { loadActivities, loadHealthAreas, loadNews, loadNewsItem } from "@/lib/library"

/** Áreas de saúde no idioma da interface (US_C019): mudar de idioma volta a pedi-las. */
export function useHealthAreas() {
  const { language } = useI18n()
  return useQuery({
    queryKey: ["health-areas", language],
    queryFn: ({ signal }) => loadHealthAreas(signal, language),
    retry: false,
  })
}
export function useNews() {
  return useQuery({ queryKey: ["news", "pt"], queryFn: loadNews, retry: false })
}
export function useActivities() {
  return useQuery({ queryKey: ["activities", "pt"], queryFn: loadActivities, retry: false })
}
export function useNewsItem(id: string | null) {
  return useQuery({ queryKey: ["news", id, "pt"], queryFn: () => loadNewsItem(id), retry: false })
}
