"use client"

import {
  ArrowLeft,
  ArrowRight,
  CalendarDays,
  HeartPulse,
  BookOpen,
  ExternalLink,
} from "lucide-react"
import Link from "next/link"
import { useSearchParams } from "next/navigation"

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader } from "@/components/ui/card"
import { useLibrary } from "@/hooks/use-library"
import {
  formatLibraryDate,
  publishedStatusId,
  type Library,
  type LibraryLanguage,
} from "@/lib/library"

export type LibraryViewKind = "areas" | "news" | "agenda" | "detail"

const copy = {
  pt: {
    areas: "Áreas de saúde",
    news: "Notícias",
    agenda: "Agenda",
    detail: "Notícia",
    intro: "Explora os temas, acompanha as novidades e descobre as próximas atividades.",
    demo: "Conteúdos de demonstração.",
    loading: "A carregar a biblioteca…",
    error: "Não foi possível carregar os conteúdos.",
    retry: "Tentar novamente",
    empty: "Ainda não há conteúdos publicados nesta secção.",
    noActivities: "Não há atividades futuras publicadas. Volta em breve.",
    missing: "Notícia não encontrada.",
    back: "Voltar às notícias",
    read: "Ler notícia",
    activity: "Consultar atividade",
    timezone: "Horas de Portugal continental.",
    language: "Idioma dos conteúdos",
    author: "Por",
  },
  en: {
    areas: "Health areas",
    news: "News",
    agenda: "Agenda",
    detail: "News article",
    intro: "Explore topics, follow the news and discover upcoming activities.",
    demo: "Demonstration content.",
    loading: "Loading the library…",
    error: "Unable to load the content.",
    retry: "Try again",
    empty: "There is no published content in this section yet.",
    noActivities: "There are no published upcoming activities. Check back soon.",
    missing: "News article not found.",
    back: "Back to news",
    read: "Read article",
    activity: "View activity",
    timezone: "Times are shown for mainland Portugal.",
    language: "Content language",
    author: "By",
  },
}

export function LibraryView({ kind }: { kind: LibraryViewKind }) {
  const params = useSearchParams()
  const language: LibraryLanguage = params.get("lang") === "en" ? "en" : "pt"
  const text = copy[language]
  const { data, dataUpdatedAt, isPending, isError, refetch } = useLibrary()
  const published = data ? publishedStatusId(data) : undefined
  const article = data?.news_items.find(
    (item) => String(item.id) === params.get("id") && item.content_status_id === published,
  )
  const articleText = data?.news_item_translations.find(
    (item) => item.news_item_id === article?.id && item.language_code === language,
  )

  function languageHref(value: LibraryLanguage) {
    const next = new URLSearchParams(params.toString())
    next.set("lang", value)
    return "?" + next.toString()
  }

  return (
    <section
      lang={language === "pt" ? "pt-PT" : "en"}
      className="mx-auto w-full max-w-6xl px-4 py-10 sm:py-14"
    >
      <nav aria-label={text.language} className="mb-8 flex gap-2">
        {(["pt", "en"] as const).map((value) => (
          <Button
            key={value}
            variant={value === language ? "secondary" : "ghost"}
            size="sm"
            asChild
          >
            <Link
              href={languageHref(value)}
              aria-current={value === language ? "true" : undefined}
              lang={value}
            >
              {value === "pt" ? "Português" : "English"}
            </Link>
          </Button>
        ))}
      </nav>
      <h1 className="max-w-3xl text-3xl font-semibold tracking-tight sm:text-4xl">
        {kind === "detail" && articleText ? articleText.title : text[kind]}
      </h1>
      {kind !== "detail" && (
        <p className="mt-3 max-w-2xl text-lg text-muted-foreground">{text.intro}</p>
      )}
      <p className="mt-3 text-sm text-muted-foreground">{text.demo}</p>
      {kind === "agenda" && <p className="mt-2 text-sm text-muted-foreground">{text.timezone}</p>}
      {isPending && (
        <p role="status" className="mt-8">
          {text.loading}
        </p>
      )}
      {isError && (
        <div role="alert" className="mt-8 space-y-4">
          <p>{text.error}</p>
          <Button onClick={() => refetch()}>{text.retry}</Button>
        </div>
      )}
      {data && kind === "areas" && (
        <ul className="mt-8 grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {data.health_areas
            .filter((area) => area.content_status_id === published)
            .map((area) => {
              const translation = data.health_area_translations.find(
                (item) => item.health_area_id === area.id && item.language_code === language,
              )
              if (!translation) return null
              return (
                <li key={area.id}>
                  <Card className="h-full">
                    <CardHeader>
                      <HeartPulse className="mb-3 size-8 text-primary" aria-hidden="true" />
                      <h2 className="text-xl font-semibold">{translation.title}</h2>
                      <p className="text-sm font-medium">{translation.subtitle}</p>
                    </CardHeader>
                    <CardContent>
                      <p className="leading-relaxed text-muted-foreground">
                        {translation.description}
                      </p>
                    </CardContent>
                  </Card>
                </li>
              )
            })}
        </ul>
      )}
      {data &&
        kind === "areas" &&
        !data.health_areas.some(
          (area) =>
            area.content_status_id === published &&
            data.health_area_translations.some(
              (t) => t.health_area_id === area.id && t.language_code === language,
            ),
        ) && <p className="mt-8">{text.empty}</p>}
      {data && kind === "news" && (
        <ul className="mt-8 grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {data.news_items
            .filter((item) => item.content_status_id === published)
            .sort((a, b) => b.news_date.localeCompare(a.news_date) || b.id - a.id)
            .map((item) => {
              const translation = data.news_item_translations.find(
                (t) => t.news_item_id === item.id && t.language_code === language,
              )
              if (!translation) return null
              return (
                <li key={item.id}>
                  <Card className="h-full">
                    <CardHeader>
                      <BookOpen className="mb-3 size-7 text-primary" aria-hidden="true" />
                      <time dateTime={item.news_date} className="text-sm text-muted-foreground">
                        {formatLibraryDate(item.news_date, language)}
                      </time>
                      <h2 className="text-xl leading-snug font-semibold">{translation.title}</h2>
                    </CardHeader>
                    <CardContent className="flex flex-1 flex-col items-start gap-5">
                      <p className="leading-relaxed text-muted-foreground">
                        {translation.body.split("\n\n")[0]}
                      </p>
                      <Button
                        asChild
                        variant="link"
                        className="mt-auto h-auto p-0 text-left whitespace-normal"
                      >
                        <Link href={`/noticias/detalhe?id=${item.id}&lang=${language}`}>
                          {text.read}
                          <span className="sr-only"> — {translation.title}</span>
                          <ArrowRight aria-hidden="true" />
                        </Link>
                      </Button>
                    </CardContent>
                  </Card>
                </li>
              )
            })}
        </ul>
      )}
      {data &&
        kind === "news" &&
        !data.news_items.some(
          (item) =>
            item.content_status_id === published &&
            data.news_item_translations.some(
              (t) => t.news_item_id === item.id && t.language_code === language,
            ),
        ) && <p className="mt-8">{text.empty}</p>}
      {data && kind === "agenda" && (
        <ActivityList data={data} language={language} now={dataUpdatedAt} />
      )}
      {data && kind === "detail" && (
        <div className="mt-8 max-w-3xl">
          {article && articleText ? (
            <article>
              <p className="mb-6 text-sm text-muted-foreground">
                <time dateTime={article.news_date}>
                  {formatLibraryDate(article.news_date, language)}
                </time>
                {" · "}
                {text.author} {article.author}
              </p>
              <div className="space-y-5 leading-relaxed">
                {articleText.body.split("\n\n").map((paragraph, index) => (
                  <p key={index}>{paragraph}</p>
                ))}
              </div>
            </article>
          ) : (
            <p role="status">{text.missing}</p>
          )}
          <Button asChild variant="outline" className="mt-8">
            <Link href={`/noticias?lang=${language}`}>
              <ArrowLeft aria-hidden="true" />
              {text.back}
            </Link>
          </Button>
        </div>
      )}
    </section>
  )
}

function ActivityList({
  data,
  language,
  now,
}: {
  data: Library
  language: LibraryLanguage
  now: number
}) {
  const text = copy[language]
  // A query só resolve no cliente, onde a hora atual pode ser usada sem fixar a agenda no build.
  const upcoming = data.activities
    .filter(
      (item) =>
        item.content_status_id === publishedStatusId(data) && Date.parse(item.starts_at) >= now,
    )
    .flatMap((item) => {
      const translation = data.activity_translations.find(
        (t) => t.activity_id === item.id && t.language_code === language,
      )
      return translation ? [{ ...item, ...translation }] : []
    })
    .sort((a, b) => a.starts_at.localeCompare(b.starts_at))
  if (!upcoming.length)
    return (
      <p className="mt-8" role="status">
        {text.noActivities}
      </p>
    )
  return (
    <ul className="mt-8 space-y-5">
      {upcoming.map((item) => (
        <li key={item.id}>
          <Card>
            <CardHeader>
              <div className="flex items-start gap-4">
                <CalendarDays className="mt-1 size-7 shrink-0 text-primary" aria-hidden="true" />
                <div className="space-y-2">
                  <time
                    dateTime={item.starts_at}
                    className="text-sm font-medium text-muted-foreground"
                  >
                    {formatLibraryDate(item.starts_at, language, true)}
                  </time>
                  <h2 className="text-xl font-semibold">{item.title}</h2>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="max-w-3xl leading-relaxed text-muted-foreground">{item.description}</p>
              {item.url && (
                <Button asChild variant="outline">
                  <a href={item.url}>
                    {text.activity}
                    <span className="sr-only"> — {item.title}</span>
                    <ExternalLink aria-hidden="true" />
                  </a>
                </Button>
              )}
            </CardContent>
          </Card>
        </li>
      ))}
    </ul>
  )
}
