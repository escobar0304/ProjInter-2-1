"use client"

import { HeartPulse } from "lucide-react"
import Link from "next/link"

import { useI18n } from "@/hooks/use-i18n"

export function SiteLogo() {
  const { t } = useI18n()
  return (
    <Link href="/" className="flex items-center gap-2 font-semibold tracking-tight">
      <span className="flex size-8 items-center justify-center rounded-md bg-primary text-primary-foreground">
        <HeartPulse className="size-5" aria-hidden="true" />
      </span>
      <span>{t("Literacia em Saúde")}</span>
    </Link>
  )
}
