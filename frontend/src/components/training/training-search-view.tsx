"use client"

import { Search } from "lucide-react"
import Link from "next/link"
import { useState, type FormEvent } from "react"

import { Loading } from "@/components/layout/loading"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { useI18n } from "@/hooks/use-i18n"
import { useHealthAreas } from "@/hooks/use-library"
import { useSession } from "@/hooks/use-session"
import { useMyEnrollments, useTrainingSearch } from "@/hooks/use-training"
import type { MessageKey } from "@/lib/i18n"
import type { EnrollmentStatus, ResourceFilters } from "@/lib/training"

const EMPTY_FILTERS: ResourceFilters = { q: "", health_area_id: "", type: "", level: "" }
export const STATUS_LABELS: Record<EnrollmentStatus, MessageKey> = {
  not_started: "Por iniciar",
  in_progress: "Em curso",
  completed: "Concluído",
}
const SELECT_CLASS =
  "h-11 w-full rounded-md border border-input bg-background px-3 text-sm focus-visible:outline-ring"

function MyEnrollments({ userId }: { userId: number }) {
  const { t } = useI18n()
  const enrollments = useMyEnrollments(userId)

  return (
    <section aria-labelledby="inscricoes-titulo" className="space-y-3 rounded-xl border p-5">
      <h2 id="inscricoes-titulo" className="text-xl font-semibold">
        {t("As minhas inscrições")}
      </h2>
      {enrollments.isPending ? <Loading /> : null}
      {enrollments.isError ? (
        <p role="alert">{t("Não foi possível carregar as inscrições.")}</p>
      ) : null}
      {enrollments.data?.length === 0 ? (
        <p className="text-muted-foreground">{t("Ainda não tens inscrições.")}</p>
      ) : null}
      <ul className="divide-y">
        {enrollments.data?.map((item) => {
          const name = item.resource_name ?? t("Recurso indisponível")
          return (
            <li key={item.id} className="flex flex-wrap items-baseline justify-between gap-2 py-2">
              {item.resource_available ? (
                <Link
                  className="font-medium text-primary underline-offset-4 hover:underline"
                  href={`/recursos/ver?id=${item.training_resource_id}`}
                >
                  {name}
                </Link>
              ) : (
                <span>{name}</span>
              )}
              <span className="text-sm text-muted-foreground">{t(STATUS_LABELS[item.status])}</span>
            </li>
          )
        })}
      </ul>
    </section>
  )
}

export function TrainingSearchView() {
  const { t } = useI18n()
  const { user } = useSession()
  const areas = useHealthAreas()
  const [filters, setFilters] = useState(EMPTY_FILTERS)
  const [page, setPage] = useState(1)
  const resources = useTrainingSearch(filters, page)
  const areaNames = new Map(areas.data?.map((area) => [area.id, area.title]))
  const pageCount = resources.data ? Math.ceil(resources.data.total / resources.data.page_size) : 0

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    setFilters({
      q: String(form.get("q")).trim(),
      health_area_id: String(form.get("health_area_id")),
      type: String(form.get("type")),
      level: String(form.get("level")),
    })
    setPage(1)
  }

  return (
    <div className="mx-auto w-full max-w-6xl space-y-8 px-4 py-10 sm:px-6">
      <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">
        {t("Recursos formativos")}
      </h1>
      <form
        role="search"
        aria-label={t("Filtrar recursos")}
        onSubmit={submit}
        className="grid items-end gap-4 rounded-xl border bg-card p-5 sm:grid-cols-2 lg:grid-cols-[2fr_1.5fr_1fr_0.75fr_auto]"
      >
        <label className="space-y-1.5 text-sm font-medium">
          <span>{t("Pesquisar")}</span>
          <Input name="q" type="search" maxLength={150} className="h-11" />
        </label>
        <label className="space-y-1.5 text-sm font-medium">
          <span>{t("Área de saúde")}</span>
          <select name="health_area_id" className={SELECT_CLASS}>
            <option value="">{t("Todas")}</option>
            {areas.data?.map((area) => (
              <option key={area.id} value={area.id}>
                {area.title}
              </option>
            ))}
          </select>
        </label>
        <label className="space-y-1.5 text-sm font-medium">
          <span>{t("Tipo")}</span>
          <select name="type" className={SELECT_CLASS}>
            <option value="">{t("Todos")}</option>
            <option value="workshop">{t("Workshop")}</option>
            <option value="webinar">{t("Webinar")}</option>
          </select>
        </label>
        <label className="space-y-1.5 text-sm font-medium">
          <span>{t("Nível")}</span>
          <Input name="level" type="number" min={1} max={32767} step={1} className="h-11" />
        </label>
        <Button type="submit" className="h-11">
          <Search aria-hidden="true" />
          {t("Pesquisar")}
        </Button>
      </form>
      {areas.isError ? (
        <p role="status" className="text-sm text-muted-foreground">
          {t("Não foi possível carregar as áreas de saúde.")}
        </p>
      ) : null}
      <section aria-label={t("Resultados da pesquisa")} className="space-y-4">
        {resources.isPending ? <Loading /> : null}
        {resources.isError ? (
          <p role="alert">{t("Não foi possível carregar os recursos.")}</p>
        ) : null}
        {resources.data?.items.length === 0 ? (
          <p role="status">{t("Não foram encontrados recursos.")}</p>
        ) : null}
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {resources.data?.items.map((resource) => (
            <li key={resource.id} className="flex flex-col gap-3 rounded-xl border bg-card p-5">
              <div className="flex flex-wrap gap-x-3 gap-y-1 text-sm text-muted-foreground">
                <span>{resource.type === "workshop" ? t("Workshop") : t("Webinar")}</span>
                <span>{areaNames.get(resource.health_area_id)}</span>
              </div>
              <h2 lang={resource.language} className="text-lg font-semibold wrap-break-word">
                <Link
                  href={`/recursos/ver?id=${resource.id}`}
                  className="text-primary underline-offset-4 hover:underline"
                >
                  {resource.name}
                </Link>
              </h2>
              {resource.description ? (
                <p lang={resource.language} className="line-clamp-3 text-sm text-muted-foreground">
                  {resource.description}
                </p>
              ) : null}
            </li>
          ))}
        </ul>
        {pageCount > 1 || page > 1 ? (
          <nav
            aria-label={t("Páginas de resultados")}
            className="flex flex-wrap items-center gap-3"
          >
            <Button variant="outline" disabled={page === 1} onClick={() => setPage(page - 1)}>
              {t("Anterior")}
            </Button>
            <span role="status" className="text-sm">
              {pageCount > 0 ? t("Página {page} de {total}", { page, total: pageCount }) : null}
            </span>
            <Button
              variant="outline"
              disabled={page >= pageCount}
              onClick={() => setPage(page + 1)}
            >
              {t("Seguinte")}
            </Button>
          </nav>
        ) : null}
      </section>
      {user ? <MyEnrollments key={user.id} userId={user.id} /> : null}
    </div>
  )
}
