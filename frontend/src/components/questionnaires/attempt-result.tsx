"use client"

import { BookOpen, ChartLine, Info, RotateCcw } from "lucide-react"
import Link from "next/link"
import { useEffect } from "react"

import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { useI18n } from "@/hooks/use-i18n"
import type {
  AttemptResult as Result,
  AttemptSummary,
  QuestionnaireToAnswer,
} from "@/lib/answer-questionnaire"
import { pick } from "@/lib/i18n/pick"
import { progressPath, resourcePath } from "@/lib/navigation"

const TITLE_ID = "questionario-resultado"

/**
 * Resultado de uma tentativa: classificação, certas e total, tentativas que faltam e o passo
 * seguinte. Não diz que perguntas estavam certas, porque isso dava as respostas da tentativa
 * seguinte (US_C005).
 */
export function AttemptResult({
  questionnaire,
  result,
  attempts,
  notice,
  focus = false,
  onRetry,
}: {
  questionnaire: QuestionnaireToAnswer
  result: Result
  attempts: AttemptSummary[]
  notice?: string
  /** Depois de submeter, o foco vai para o título, para o leitor de ecrã o anunciar. */
  focus?: boolean
  /** Só quando ainda se pode responder outra vez. */
  onRetry?: () => void
}) {
  const { t, locale, language } = useI18n()
  const name = pick(questionnaire.resource.translations, language)
  const title = pick(questionnaire.translations, language)
  const diagnostic = questionnaire.type === "diagnostic"

  useEffect(() => {
    if (!focus) return
    window.scrollTo({ top: 0 })
    document.getElementById(TITLE_ID)?.focus({ preventScroll: true })
  }, [focus])

  const score = (value: number) =>
    new Intl.NumberFormat(locale, { style: "percent", maximumFractionDigits: 2 }).format(
      value / 100,
    )
  const date = (value: string) =>
    new Intl.DateTimeFormat(locale, {
      dateStyle: "long",
      timeStyle: "short",
      timeZone: "Europe/Lisbon",
    }).format(new Date(value))

  const resourceLink = (
    <Button asChild size="lg" className="h-11" variant={diagnostic ? "default" : "outline"}>
      <Link href={resourcePath(questionnaire.resource.id)}>
        <BookOpen aria-hidden="true" />
        {diagnostic ? t("Ver o conteúdo") : t("Voltar ao recurso")}
      </Link>
    </Button>
  )
  const progressLink = (
    <Button asChild size="lg" className="h-11" variant={diagnostic ? "outline" : "default"}>
      <Link href={progressPath(questionnaire.resource.id)}>
        <ChartLine aria-hidden="true" />
        {t("Ver a minha evolução")}
      </Link>
    </Button>
  )

  return (
    <div className="grid gap-6">
      {notice ? (
        <Alert variant="info" role="status">
          <Info aria-hidden="true" />
          <AlertDescription>
            <p>{notice}</p>
          </AlertDescription>
        </Alert>
      ) : null}
      <div className="grid justify-items-center gap-3 rounded-xl bg-secondary px-6 py-8 text-center text-secondary-foreground">
        <h1 id={TITLE_ID} tabIndex={-1} className="text-3xl font-semibold tracking-tight">
          {t("Tiveste {score}", { score: score(result.score) })}
        </h1>
        <p>
          {result.total === 1
            ? t("Acertaste {correct} de 1 pergunta.", { correct: result.correct })
            : t("Acertaste {correct} de {total} perguntas.", {
                correct: result.correct,
                total: result.total,
              })}
        </p>
        <p className="text-sm break-words">
          <span lang={name.lang}>{name.text?.name}</span>
          {" · "}
          <span lang={title.lang}>{title.text?.title}</span>
        </p>
      </div>
      <Card>
        <CardHeader>
          <CardTitle>
            <h2>{t("As tuas tentativas")}</h2>
          </CardTitle>
        </CardHeader>
        <CardContent className="grid gap-4">
          <ol className="grid divide-y">
            {attempts.map((attempt) => (
              <li
                key={attempt.attempt_number}
                className="flex flex-wrap justify-between gap-x-4 gap-y-1 py-3 first:pt-0"
              >
                <span>
                  {t("Tentativa {n} de {total}", {
                    n: attempt.attempt_number,
                    // O máximo atual: o Manager pode tê-lo mudado desde que a página abriu.
                    total: attempts.length + result.attempts_left,
                  })}
                  <span className="block text-sm text-muted-foreground">
                    <time dateTime={attempt.submitted_at}>{date(attempt.submitted_at)}</time>
                  </span>
                </span>
                <span className="font-semibold">{score(attempt.score)}</span>
              </li>
            ))}
          </ol>
          <p>
            {result.attempts_left === 0
              ? t("Já não tens mais tentativas.")
              : result.attempts_left === 1
                ? t("Ainda tens 1 tentativa.")
                : t("Ainda tens {count} tentativas.", { count: result.attempts_left })}{" "}
            {t("Para medir a tua evolução conta a primeira.")}
          </p>
          {result.resource_completed ? <p>{t("Concluíste este recurso.")}</p> : null}
        </CardContent>
      </Card>
      <div className="flex flex-col gap-3 sm:flex-row sm:flex-wrap">
        {/* Primeiro, o passo seguinte: o conteúdo depois do diagnóstico, a evolução no fim. */}
        {diagnostic ? (
          <>
            {resourceLink}
            {progressLink}
          </>
        ) : (
          <>
            {progressLink}
            {resourceLink}
          </>
        )}
        {onRetry ? (
          <Button size="lg" className="h-11" variant="outline" onClick={onRetry}>
            <RotateCcw aria-hidden="true" />
            {t("Responder outra vez")}
          </Button>
        ) : null}
      </div>
    </div>
  )
}
