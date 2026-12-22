"use client"

import { useApiHealth } from "@/hooks/use-api-health"
import { useI18n } from "@/hooks/use-i18n"
import { cn } from "@/lib/utils"

/** Indicador do estado da API, útil em desenvolvimento. */
export function ApiStatus() {
  const { isPending, isSuccess } = useApiHealth()
  const { t } = useI18n()
  const label = isPending ? t("a verificar") : isSuccess ? t("online") : t("indisponível")

  return (
    <p className="flex items-center gap-2 text-xs text-muted-foreground" aria-live="polite">
      <span
        aria-hidden="true"
        className={cn(
          "size-2 rounded-full",
          isPending ? "bg-muted-foreground/40" : isSuccess ? "bg-emerald-500" : "bg-amber-500",
        )}
      />
      API: {label}
    </p>
  )
}
