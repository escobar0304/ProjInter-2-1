"use client"

import { ArrowRight } from "lucide-react"
import Link from "next/link"

import { DocumentTitle } from "@/components/layout/document-title"
import { Button } from "@/components/ui/button"
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { useI18n } from "@/hooks/use-i18n"
import type { MessageKey } from "@/lib/i18n"
import { publicNav } from "@/lib/navigation"

const sections = publicNav.filter((item) => item.href !== "/")

const descriptions: Record<string, MessageKey> = {
  "/areas-de-saude": "Os temas da formação, da alimentação à saúde mental.",
  "/noticias": "Novidades e publicações da biblioteca virtual.",
  "/agenda": "Os próximos workshops e webinars.",
  "/recursos": "Workshops e webinars, com os níveis e os materiais de apoio.",
}

/** Página inicial (US_B007), no idioma da interface. */
export function HomeView() {
  const { t } = useI18n()
  return (
    <>
      <DocumentTitle />
      <section className="border-b bg-muted/40">
        <div className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-16 sm:py-24">
          <h1 className="max-w-2xl text-4xl font-semibold tracking-tight sm:text-5xl">
            {t("Aprende a cuidar da tua saúde")}
          </h1>
          <p className="max-w-xl text-lg text-muted-foreground">
            {t(
              "Workshops e webinars com professores e profissionais de saúde. Responde ao diagnóstico, vê o conteúdo e descobre quanto aprendeste.",
            )}
          </p>
          <div className="flex flex-wrap gap-3">
            <Button size="lg" asChild>
              <Link href="/registo">
                {t("Criar conta")}
                <ArrowRight aria-hidden="true" />
              </Link>
            </Button>
            <Button size="lg" variant="outline" asChild>
              <Link href="/areas-de-saude">{t("Ver áreas de saúde")}</Link>
            </Button>
          </div>
        </div>
      </section>

      <section className="mx-auto grid w-full max-w-6xl gap-4 px-4 py-12 sm:grid-cols-3">
        {sections.map((item) => (
          <Link key={item.href} href={item.href} className="group rounded-xl outline-none">
            <Card className="h-full transition-colors group-hover:bg-accent group-focus-visible:ring-[3px] group-focus-visible:ring-ring/50">
              <CardHeader>
                <item.icon className="size-6 text-muted-foreground" aria-hidden="true" />
                <CardTitle className="mt-2">{t(item.label)}</CardTitle>
                <CardDescription>{t(descriptions[item.href])}</CardDescription>
              </CardHeader>
            </Card>
          </Link>
        ))}
      </section>
    </>
  )
}
