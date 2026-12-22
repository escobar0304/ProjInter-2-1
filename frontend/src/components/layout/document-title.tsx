"use client"

import { useEffect, useRef } from "react"

import { useI18n } from "@/hooks/use-i18n"
import type { MessageKey } from "@/lib/i18n"

/**
 * Título do separador do browser no idioma da interface. O `metadata` das páginas fica em
 * português (export estático); este componente traduz o título depois de a página abrir e
 * repõe o original quando se volta ao português.
 */
export function DocumentTitle({ title }: { title?: MessageKey }) {
  const { t, language } = useI18n()
  const original = useRef<string | null>(null)

  useEffect(() => {
    original.current ??= document.title
    document.title =
      language === "pt"
        ? original.current
        : title
          ? `${t(title)} · ${t("Literacia em Saúde")}`
          : t("Literacia em Saúde para Jovens")
  }, [t, title, language])

  return null
}
