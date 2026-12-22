"use client"

import { ArrowRight, BookOpen } from "lucide-react"
import Link from "next/link"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader } from "@/components/ui/card"
import { useNews } from "@/hooks/use-library"
import { formatLibraryDate } from "@/lib/library"
import { useI18n } from "@/hooks/use-i18n"
import { LibrarySection, LibraryFeedback } from "./library-section"

export function NewsView() {
  const { t, locale } = useI18n()
  const { data, isPending, isError, refetch } = useNews()
  return (
    <LibrarySection title={t("Notícias")} description={t("Acompanha as novidades da biblioteca.")}>
      <LibraryFeedback isPending={isPending} isError={isError} onRetry={() => refetch()} />
      {data?.length === 0 && <p role="status">{t("Ainda não há notícias publicadas.")}</p>}
      {data && (
        <ul className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {data.map((item) => (
            <li key={item.id}>
              <Card className="h-full">
                <CardHeader>
                  <BookOpen className="mb-3 size-7 text-primary" aria-hidden="true" />
                  <time dateTime={item.news_date} className="text-sm text-muted-foreground">
                    {formatLibraryDate(item.news_date, false, locale)}
                  </time>
                  <h2 className="text-xl leading-snug font-semibold">{item.title}</h2>
                </CardHeader>
                <CardContent className="flex flex-1 flex-col items-start gap-5">
                  <p className="leading-relaxed text-muted-foreground">
                    {item.body.split("\n\n")[0]}
                  </p>
                  <Button
                    asChild
                    variant="link"
                    className="mt-auto h-auto p-0 text-left whitespace-normal"
                  >
                    <Link href={`/noticias/detalhe?id=${item.id}`}>
                      {t("Ler notícia")}
                      <span className="sr-only"> — {item.title}</span>
                      <ArrowRight aria-hidden="true" />
                    </Link>
                  </Button>
                </CardContent>
              </Card>
            </li>
          ))}
        </ul>
      )}
    </LibrarySection>
  )
}
