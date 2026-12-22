"use client"

import { useI18n } from "@/hooks/use-i18n"

export function SkipLink() {
  const { t } = useI18n()
  return (
    <a
      href="#conteudo"
      className="sr-only focus:not-sr-only focus:absolute focus:top-4 focus:left-4 focus:z-50 focus:rounded-md focus:bg-background focus:px-4 focus:py-2 focus:shadow"
    >
      {t("Saltar para o conteúdo")}
    </a>
  )
}
