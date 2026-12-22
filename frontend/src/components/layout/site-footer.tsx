"use client"

import Link from "next/link"

import { ApiStatus } from "@/components/layout/api-status"
import { SiteLogo } from "@/components/layout/site-logo"
import { Separator } from "@/components/ui/separator"
import { useI18n } from "@/hooks/use-i18n"
import { publicNav } from "@/lib/navigation"

export function SiteFooter() {
  const { t } = useI18n()
  return (
    <footer className="mt-auto border-t bg-muted/40">
      <div className="mx-auto grid max-w-6xl gap-8 px-4 py-10 sm:grid-cols-2">
        <div className="space-y-3">
          <SiteLogo />
          <p className="max-w-sm text-sm text-muted-foreground">
            {t(
              "Formação em saúde para jovens do 3.º ciclo e do ensino secundário, com workshops, webinars e uma biblioteca virtual.",
            )}
          </p>
        </div>
        <nav aria-label={t("Rodapé")} className="sm:justify-self-end">
          <ul className="grid grid-cols-2 gap-x-8 gap-y-2 text-sm">
            {publicNav.map((item) => (
              <li key={item.href}>
                <Link href={item.href} className="text-muted-foreground hover:text-foreground">
                  {t(item.label)}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      </div>
      <Separator />
      <div className="mx-auto flex max-w-6xl flex-col gap-2 px-4 py-4 text-xs text-muted-foreground sm:flex-row sm:items-center sm:justify-between">
        <p>{t("Projeto interdisciplinar · LEI · ISTEC Porto · 2026/2027")}</p>
        <ApiStatus />
      </div>
    </footer>
  )
}
