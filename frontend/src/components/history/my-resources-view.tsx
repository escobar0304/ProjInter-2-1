"use client"

import { BookOpen, ChartLine } from "lucide-react"
import Link from "next/link"
import { useState } from "react"

import { Loading } from "@/components/layout/loading"
import { ResultsExportButton } from "@/components/profile/results-export"
import { STATUS_LABELS } from "@/components/training/training-search-view"
import { Button } from "@/components/ui/button"
import { useEnrollmentHistory } from "@/hooks/use-enrollment-history"
import { useI18n } from "@/hooks/use-i18n"
import { progressPath, resourcePath } from "@/lib/navigation"
import type { EnrollmentStatus, MyEnrollment } from "@/lib/training"

type Filter = EnrollmentStatus | "all"

const FILTERS: Filter[] = ["all", "not_started", "in_progress", "completed"]

function EnrollmentCard({ enrollment }: { enrollment: MyEnrollment }) {
  const { t, locale } = useI18n()
  const name = enrollment.resource_name ?? t("Recurso indisponível")
  const date = (value: string) =>
    new Intl.DateTimeFormat(locale, { dateStyle: "long", timeZone: "Europe/Lisbon" }).format(
      new Date(value),
    )
  // O zero é uma classificação; só null é que quer dizer «sem tentativas».
  const score = (value: number | null) =>
    value === null
      ? t("Sem classificação")
      : new Intl.NumberFormat(locale, { style: "percent", maximumFractionDigits: 2 }).format(
          value / 100,
        )

  return (
    <li className="grid gap-4 rounded-xl border bg-card p-5">
      <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2">
        <div className="min-w-0 space-y-1">
          <h2 className="text-lg font-semibold wrap-break-word">{name}</h2>
          <p className="text-sm text-muted-foreground">
            {t("Inscrição em {date}", { date: date(enrollment.enrolled_at) })}
            {enrollment.completed_at ? (
              <>
                {" · "}
                {t("Conclusão em {date}", { date: date(enrollment.completed_at) })}
              </>
            ) : null}
          </p>
        </div>
        <span className="rounded-full bg-secondary px-3 py-1 text-sm font-medium text-secondary-foreground">
          {t(STATUS_LABELS[enrollment.status])}
        </span>
      </div>
      <dl className="grid grid-cols-2 gap-4 sm:max-w-md">
        <div>
          <dt className="text-sm text-muted-foreground">{t("Diagnóstico")}</dt>
          <dd className="font-semibold">{score(enrollment.diagnostic_score)}</dd>
        </div>
        <div>
          <dt className="text-sm text-muted-foreground">{t("Final")}</dt>
          <dd className="font-semibold">{score(enrollment.final_score)}</dd>
        </div>
      </dl>
      <div className="flex flex-wrap gap-3">
        {enrollment.resource_available ? (
          <Button asChild variant="outline" className="h-11">
            <Link href={resourcePath(enrollment.training_resource_id)}>
              <BookOpen aria-hidden="true" />
              {t("Ver o recurso")}
              <span className="sr-only">: {name}</span>
            </Link>
          </Button>
        ) : (
          <p className="self-center text-sm text-muted-foreground">{t("Recurso indisponível")}</p>
        )}
        <Button asChild variant="outline" className="h-11">
          <Link href={progressPath(enrollment.training_resource_id)}>
            <ChartLine aria-hidden="true" />
            {t("Ver a minha evolução")}
            <span className="sr-only">: {name}</span>
          </Link>
        </Button>
      </div>
    </li>
  )
}

function History({ enrollments }: { enrollments: MyEnrollment[] }) {
  const { t } = useI18n()
  const [filter, setFilter] = useState<Filter>("all")
  const matching = (value: Filter) =>
    value === "all" ? enrollments : enrollments.filter((item) => item.status === value)
  const visible = matching(filter)

  if (enrollments.length === 0) {
    return (
      <div className="grid justify-items-start gap-4">
        <p>{t("Ainda não tens inscrições.")}</p>
        <Button asChild className="h-11">
          <Link href="/recursos">{t("Ver os recursos formativos")}</Link>
        </Button>
      </div>
    )
  }

  return (
    <div className="grid gap-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div role="group" aria-label={t("Filtrar por estado")} className="flex flex-wrap gap-2">
          {FILTERS.map((value) => (
            <Button
              key={value}
              variant={filter === value ? "default" : "outline"}
              aria-pressed={filter === value}
              className="h-11"
              onClick={() => setFilter(value)}
            >
              {value === "all" ? t("Todos") : t(STATUS_LABELS[value])} ({matching(value).length})
            </Button>
          ))}
        </div>
        <ResultsExportButton />
      </div>
      {visible.length === 0 ? (
        <p role="status">{t("Não tens recursos neste estado.")}</p>
      ) : (
        <ul className="grid gap-4">
          {visible.map((item) => (
            <EnrollmentCard key={item.id} enrollment={item} />
          ))}
        </ul>
      )}
    </div>
  )
}

/** «Os meus recursos» (US_C009, UC22 e UC23, RF15 e RF22): inscrições, estado e classificações. */
export function MyResourcesView() {
  const { t } = useI18n()
  const { data, isPending, isError, refetch } = useEnrollmentHistory()

  return (
    <section className="mx-auto w-full max-w-4xl space-y-8 px-4 py-10 sm:px-6">
      <div className="space-y-2">
        <h1 className="text-3xl font-semibold tracking-tight">{t("Os meus recursos")}</h1>
        <p className="text-muted-foreground">
          {t(
            "Os recursos em que te inscreveste, com a classificação da primeira tentativa de cada questionário.",
          )}
        </p>
      </div>
      {isPending ? <Loading /> : null}
      {isError ? (
        <div role="alert" className="grid justify-items-start gap-4">
          <p>{t("Não foi possível carregar os teus recursos.")}</p>
          <Button onClick={() => refetch()} className="h-11">
            {t("Tentar novamente")}
          </Button>
        </div>
      ) : null}
      {data ? <History enrollments={data} /> : null}
    </section>
  )
}
