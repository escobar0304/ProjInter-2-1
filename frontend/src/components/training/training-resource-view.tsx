"use client"

import { ArrowLeft, Download, Play } from "lucide-react"
import Link from "next/link"
import { useSearchParams } from "next/navigation"

import { Loading } from "@/components/layout/loading"
import { Button } from "@/components/ui/button"
import { useI18n } from "@/hooks/use-i18n"
import { useSession } from "@/hooks/use-session"
import {
  useEnroll,
  useOpenTrainingContent,
  useOpenTrainingLevel,
  useTrainingResource,
} from "@/hooks/use-training"
import { ApiError } from "@/lib/api"
import type { ResourceDetail, TrainingContent, TrainingLevel } from "@/lib/training"

function ContentFiles({ content }: { content: TrainingContent }) {
  const { t } = useI18n()
  return (
    <div className="space-y-4">
      {content.video_url ? (
        <Button variant="outline" asChild>
          <a href={content.video_url} target="_blank" rel="noreferrer">
            <Play aria-hidden="true" />
            {t("Ver gravação")}
            <span className="sr-only">{t("Abre num novo separador.")}</span>
          </a>
        </Button>
      ) : null}
      {content.materials.length > 0 ? (
        <div className="space-y-2">
          <p className="font-medium">{t("Materiais de apoio")}</p>
          <ul className="space-y-2">
            {content.materials.map((material) => (
              <li key={material.id}>
                <a
                  href={material.download_url}
                  download
                  lang={material.language}
                  className="inline-flex items-baseline gap-2 text-primary underline underline-offset-4"
                >
                  <Download aria-hidden="true" className="size-4 shrink-0 self-center" />
                  <span className="wrap-break-word">{material.title}</span>
                </a>
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </div>
  )
}

function ResourceContent({ id }: { id: number }) {
  const { t, tr } = useI18n()
  const content = useOpenTrainingContent(id)
  return (
    <section aria-labelledby="conteudo-titulo" className="space-y-4 rounded-xl border p-5">
      <h2 id="conteudo-titulo" className="text-xl font-semibold">
        {t("Conteúdo do recurso")}
      </h2>
      {content.data ? (
        content.data.video_url || content.data.materials.length ? (
          <ContentFiles content={content.data} />
        ) : (
          <p className="text-muted-foreground">{t("Ainda não há gravações nem materiais.")}</p>
        )
      ) : (
        <Button variant="outline" disabled={content.isPending} onClick={() => content.mutate()}>
          {t("Abrir conteúdo")}
        </Button>
      )}
      {content.isPending ? <Loading /> : null}
      {content.isError ? (
        <p role="alert">
          {content.error instanceof ApiError
            ? tr(content.error.message)
            : t("Não foi possível abrir o conteúdo.")}
        </p>
      ) : null}
    </section>
  )
}

function LevelPanel({
  id,
  level,
  canAccess,
}: {
  id: number
  level: TrainingLevel
  canAccess: boolean
}) {
  const { t, tr } = useI18n()
  const content = useOpenTrainingLevel(id, level.id)
  const position = t("Nível {position}", { position: level.position })
  const completed = (content.data?.progress ?? level.progress) === 100

  return (
    <li className="space-y-3 rounded-lg border p-4">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <div>
          {level.title ? <p className="text-sm text-muted-foreground">{position}</p> : null}
          <h3 className="font-semibold wrap-break-word">{level.title ?? position}</h3>
        </div>
        {completed ? (
          <span role="status" className="text-sm font-medium">
            {t("Concluído")}
          </span>
        ) : null}
      </div>
      {canAccess && !content.data ? (
        <Button
          variant="outline"
          disabled={content.isPending}
          aria-label={t("Abrir nível {position}", { position: level.position })}
          onClick={() => content.mutate(false)}
        >
          {t("Abrir nível")}
        </Button>
      ) : null}
      {canAccess && content.data ? (
        <div className="space-y-3">
          {content.data.description ? (
            <p className="whitespace-pre-line">{content.data.description}</p>
          ) : null}
          <ContentFiles content={content.data} />
          {!completed ? (
            <Button disabled={content.isPending} onClick={() => content.mutate(true)}>
              {t("Marcar como concluído")}
            </Button>
          ) : null}
        </div>
      ) : null}
      {content.isPending ? <Loading /> : null}
      {content.isError ? (
        <p role="alert">
          {content.error instanceof ApiError
            ? tr(content.error.message)
            : t("Não foi possível abrir o conteúdo.")}
        </p>
      ) : null}
    </li>
  )
}

function Questionnaires({ resource }: { resource: ResourceDetail }) {
  const { t } = useI18n()
  const contentSeen = resource.levels.length
    ? resource.levels.every((level) => level.progress === 100)
    : Boolean(resource.enrollment?.content_accessed_at)
  if (!resource.enrollment || resource.questionnaires.length === 0) return null

  return (
    <section aria-labelledby="questionarios-titulo" className="space-y-4">
      <h2 id="questionarios-titulo" className="text-xl font-semibold">
        {t("Questionários")}
      </h2>
      <ul className="flex flex-wrap items-center gap-3">
        {resource.questionnaires.map((questionnaire) => {
          const label =
            questionnaire.type === "diagnostic"
              ? t("Questionário de diagnóstico")
              : t("Questionário final")
          const available =
            questionnaire.type === "diagnostic" || (resource.blocked_reason === null && contentSeen)
          return (
            <li key={questionnaire.id}>
              {available ? (
                <Button variant="outline" asChild>
                  <Link href={`/questionarios/responder?id=${questionnaire.id}`} prefetch={false}>
                    {label}
                  </Link>
                </Button>
              ) : (
                <p className="text-sm text-muted-foreground">
                  {t("O questionário final fica disponível depois de veres o conteúdo.")}
                </p>
              )}
            </li>
          )
        })}
      </ul>
    </section>
  )
}

function ResourceDetailView({ id, userId }: { id: number; userId: number | null }) {
  const { t, tr, language } = useI18n()
  const query = useTrainingResource(id, userId)
  const enrollment = useEnroll(id)
  if (query.isPending) return <Loading />
  if (query.isError) {
    return (
      <p role="alert">
        {query.error instanceof ApiError && query.error.status === 404
          ? t("O recurso não existe.")
          : t("Não foi possível carregar o recurso.")}
      </p>
    )
  }
  const resource = query.data
  const canAccess = userId !== null && resource.blocked_reason === null

  return (
    <>
      <header className="space-y-3">
        <p className="text-sm font-medium text-muted-foreground">
          {resource.type === "workshop" ? t("Workshop") : t("Webinar")}
        </p>
        <h1 lang={resource.language} className="text-3xl font-semibold wrap-break-word sm:text-4xl">
          {resource.name}
        </h1>
        {resource.description ? (
          <p
            lang={resource.language}
            className="max-w-3xl whitespace-pre-line text-muted-foreground"
          >
            {resource.description}
          </p>
        ) : null}
      </header>
      <div className="space-y-3">
        {userId === null ? (
          <Button asChild>
            <Link href={`/entrar?proximo=${encodeURIComponent(`/recursos/ver?id=${id}`)}`}>
              {t("Entrar para me inscrever")}
            </Link>
          </Button>
        ) : resource.enrollment ? (
          <p role="status" className="font-medium">
            {t("Inscrição confirmada")}
          </p>
        ) : (
          <Button onClick={() => enrollment.mutate()} disabled={enrollment.isPending}>
            {t("Inscrever-me")}
          </Button>
        )}
        {resource.blocked_reason === "diagnostic_required" ? (
          <p>{t("Responde primeiro ao questionário de diagnóstico.")}</p>
        ) : null}
        {enrollment.isPending ? <Loading /> : null}
        {enrollment.isError ? (
          <p role="alert">
            {enrollment.error instanceof ApiError
              ? tr(enrollment.error.message)
              : t("Não foi possível concluir a inscrição.")}
          </p>
        ) : null}
      </div>
      <Questionnaires resource={resource} />
      {canAccess ? <ResourceContent key={language} id={id} /> : null}
      {resource.levels.length > 0 ? (
        <section aria-labelledby="niveis-titulo" className="space-y-4">
          <h2 id="niveis-titulo" className="text-xl font-semibold">
            {t("Níveis")}
          </h2>
          <ol className="space-y-3">
            {resource.levels.map((level) => (
              <LevelPanel
                key={`${language}-${level.id}`}
                id={id}
                level={level}
                canAccess={canAccess}
              />
            ))}
          </ol>
        </section>
      ) : null}
    </>
  )
}

export function TrainingResourceView() {
  const { t } = useI18n()
  const { user, status } = useSession()
  const value = useSearchParams().get("id") ?? ""
  const id = Number(value)
  const validId = /^[1-9]\d*$/.test(value) && Number.isSafeInteger(id)

  return (
    <div className="mx-auto w-full max-w-6xl space-y-7 px-4 py-10 sm:px-6">
      <Button variant="ghost" asChild>
        <Link href="/recursos">
          <ArrowLeft aria-hidden="true" />
          {t("Voltar aos recursos")}
        </Link>
      </Button>
      {!validId ? (
        <p role="alert">{t("O recurso não existe.")}</p>
      ) : status === "loading" ? (
        <Loading />
      ) : (
        <ResourceDetailView
          key={`${user?.id ?? "guest"}-${id}`}
          id={id}
          userId={user?.id ?? null}
        />
      )}
    </div>
  )
}
