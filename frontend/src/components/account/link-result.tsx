"use client"

import {
  CircleAlert,
  CircleCheck,
  Info,
  LoaderCircle,
  TriangleAlert,
  type LucideIcon,
} from "lucide-react"
import { useEffect, useRef, type ReactNode } from "react"

import { Card, CardContent } from "@/components/ui/card"
import { cn } from "@/lib/utils"

export type Tone = "loading" | "success" | "warning" | "error" | "info"

const icons: Record<Tone, LucideIcon> = {
  loading: LoaderCircle,
  success: CircleCheck,
  warning: TriangleAlert,
  error: CircleAlert,
  info: Info,
}

/**
 * Cartão das páginas abertas por um link de email (US_C019), como o da confirmação do email:
 * ícone, título e texto. Quando o estado muda, o foco passa para o título, para o leitor de
 * ecrã o anunciar.
 */
export function LinkResult({
  tone,
  title,
  children,
  actions,
}: {
  tone: Tone
  title: string
  children?: ReactNode
  actions?: ReactNode
}) {
  const titleRef = useRef<HTMLHeadingElement>(null)
  const Icon = icons[tone]

  useEffect(() => {
    if (tone !== "loading") titleRef.current?.focus()
  }, [tone, title])

  return (
    <Card>
      <CardContent className="grid gap-6">
        <span
          className={cn(
            "flex size-12 items-center justify-center rounded-full",
            tone === "success" && "bg-success-surface text-success",
            tone === "warning" && "bg-warning-surface text-warning",
            tone === "error" && "bg-destructive-surface text-destructive",
            (tone === "loading" || tone === "info") && "bg-accent text-accent-foreground",
          )}
        >
          <Icon className={cn("size-6", tone === "loading" && "animate-spin")} aria-hidden="true" />
        </span>
        <div className="grid gap-2">
          <h1
            ref={titleRef}
            tabIndex={-1}
            className="text-3xl font-semibold tracking-tight outline-none"
          >
            {title}
          </h1>
          <div role="status" className="grid gap-2 text-muted-foreground">
            {children}
          </div>
        </div>
        {actions ? <div className="flex flex-col gap-3 sm:flex-row">{actions}</div> : null}
      </CardContent>
    </Card>
  )
}

/** Data e hora de um pedido, no idioma da interface e na hora de Portugal continental. */
export function formatDateTime(value: string, locale: string) {
  return new Intl.DateTimeFormat(locale, {
    dateStyle: "long",
    timeStyle: "short",
    timeZone: "Europe/Lisbon",
  }).format(new Date(value))
}
