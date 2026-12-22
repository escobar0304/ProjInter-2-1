"use client"

import { useI18n } from "@/hooks/use-i18n"
import { cn } from "@/lib/utils"

/** «A carregar…», para os fallbacks do Suspense das páginas. */
export function Loading({ className }: { className?: string }) {
  const { t } = useI18n()
  return (
    <p role="status" className={cn(className)}>
      {t("A carregar…")}
    </p>
  )
}
