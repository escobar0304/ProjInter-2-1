"use client"

import { useQuery } from "@tanstack/react-query"

import { loadLibrary } from "@/lib/library"

export function useLibrary() {
  return useQuery({
    queryKey: ["library"],
    queryFn: loadLibrary,
    staleTime: Infinity,
    retry: false,
  })
}
