"use client"

import { Languages } from "lucide-react"
import { useState } from "react"

import { useI18n } from "@/hooks/use-i18n"
import { LANGUAGES } from "@/lib/i18n"
import { cn } from "@/lib/utils"

/**
 * Seletor de idioma (US_C019). Com sessão, a escolha fica no perfil (preferred_language) e
 * passa a valer nos conteúdos e nos emails; sem sessão, fica guardada neste browser.
 */
export function LanguageSwitcher({ className }: { className?: string }) {
  const { language, setLanguage, t } = useI18n()
  const [failed, setFailed] = useState(false)

  return (
    <div className={cn("flex items-center gap-1", className)}>
      <Languages className="size-4 text-muted-foreground" aria-hidden="true" />
      <div role="group" aria-label={t("Idioma")} className="flex rounded-md border p-0.5">
        {LANGUAGES.map((option) => (
          <button
            key={option.value}
            type="button"
            lang={option.value}
            aria-pressed={language === option.value}
            title={option.label}
            onClick={() => {
              setFailed(false)
              setLanguage(option.value).catch(() => setFailed(true))
            }}
            className={cn(
              "rounded px-2 py-1 text-xs font-semibold text-muted-foreground transition-colors hover:text-foreground focus-visible:ring-[3px] focus-visible:ring-ring/50 focus-visible:outline-none",
              language === option.value &&
                "bg-primary text-primary-foreground hover:text-primary-foreground",
            )}
          >
            <span aria-hidden="true">{option.short}</span>
            <span className="sr-only">{option.label}</span>
          </button>
        ))}
      </div>
      {failed ? (
        <span role="alert" className="sr-only">
          {t("Não foi possível guardar o idioma no perfil.")}
        </span>
      ) : null}
    </div>
  )
}
