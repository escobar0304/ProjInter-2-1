"use client"

import { useI18n } from "@/hooks/use-i18n"
import { statusLabel, type Status } from "@/lib/admin"
import { cn } from "@/lib/utils"

const styles: Record<Status, string> = {
  draft: "bg-warning-surface text-warning",
  published: "bg-success-surface text-success",
  archived: "bg-muted text-muted-foreground",
}

/** Estado de um conteúdo (RF30), com texto e cor: a cor nunca é a única pista (RNF04). */
export function StatusBadge({ status }: { status: Status }) {
  const { tr } = useI18n()
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium",
        styles[status],
      )}
    >
      {tr(statusLabel(status))}
    </span>
  )
}
