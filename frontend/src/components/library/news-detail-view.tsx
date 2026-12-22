"use client"

import { ArrowLeft } from "lucide-react"
import Link from "next/link"
import { useSearchParams } from "next/navigation"
import { Button } from "@/components/ui/button"
import { useNewsItem } from "@/hooks/use-library"
import { ApiError } from "@/lib/api"
import { formatLibraryDate } from "@/lib/library"
import { useI18n } from "@/hooks/use-i18n"
import { LibrarySection, LibraryFeedback } from "./library-section"

export function NewsDetailView() {
  const { t, locale } = useI18n()
  const params = useSearchParams()
  const { data, error, isPending, isError, refetch } = useNewsItem(params.get("id"))
  const notFound = error instanceof ApiError && error.status === 404
  return (
    <LibrarySection title={data?.title ?? t("Notícia")}>
      <LibraryFeedback
        isPending={isPending}
        isError={isError && !notFound}
        onRetry={() => refetch()}
      />
      {notFound && <p role="status">{t("Notícia não encontrada.")}</p>}
      {data && (
        <article className="max-w-3xl">
          <p className="mb-6 text-sm text-muted-foreground">
            <time dateTime={data.news_date}>
              {formatLibraryDate(data.news_date, false, locale)}
            </time>
            {" · "}Por {data.author}
          </p>
          <div className="space-y-5 leading-relaxed">
            {data.body.split("\n\n").map((paragraph, index) => (
              <p key={index}>{paragraph}</p>
            ))}
          </div>
        </article>
      )}
      <Button asChild variant="outline" className="mt-8">
        <Link href="/noticias">
          <ArrowLeft aria-hidden="true" />
          {t("Voltar às notícias")}
        </Link>
      </Button>
    </LibrarySection>
  )
}
