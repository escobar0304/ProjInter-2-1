"use client"

import Link from "next/link"

import { DocumentTitle } from "@/components/layout/document-title"
import { Button } from "@/components/ui/button"
import { useI18n } from "@/hooks/use-i18n"

export default function NotFound() {
  const { t } = useI18n()
  return (
    <section className="mx-auto flex w-full max-w-6xl flex-col items-start gap-4 px-4 py-24">
      <DocumentTitle title="Página não encontrada" />
      <p className="text-sm font-medium text-muted-foreground">{t("Erro 404")}</p>
      <h1 className="text-3xl font-semibold tracking-tight">{t("Página não encontrada")}</h1>
      <p className="text-muted-foreground">
        {t("O endereço que procura não existe ou foi alterado.")}
      </p>
      <Button asChild>
        <Link href="/">{t("Voltar ao início")}</Link>
      </Button>
    </section>
  )
}
