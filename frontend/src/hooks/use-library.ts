"use client"

import { useQuery } from "@tanstack/react-query"
import { loadActivities, loadHealthAreas, loadNews, loadNewsItem } from "@/lib/library"

export function useHealthAreas() {
  return useQuery({
    queryKey: ["health-areas", "pt"],
    queryFn: ({ signal }) => loadHealthAreas(signal),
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
