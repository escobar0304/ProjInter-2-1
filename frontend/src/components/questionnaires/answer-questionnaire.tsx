"use client"

import { Lock, TriangleAlert } from "lucide-react"
import Link from "next/link"
import { useSearchParams } from "next/navigation"
import { useState } from "react"

import { AnswerForm } from "@/components/questionnaires/answer-form"
import { AttemptResult } from "@/components/questionnaires/attempt-result"
import { Alert, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import {
  useMyAttempts,
  useQuestionnaireToAnswer,
  useSubmitAttempt,
} from "@/hooks/use-answer-questionnaire"
import { useI18n } from "@/hooks/use-i18n"
import {
  resultFromAttempt,
  type MyAttempts,
  type QuestionnaireToAnswer,
} from "@/lib/answer-questionnaire"
import { ApiError } from "@/lib/api"
import type { MessageKey } from "@/lib/i18n"
import { pick } from "@/lib/i18n/pick"
import { questionnairePath, resourcePath } from "@/lib/navigation"

/**
 * Responder ao questionário de diagnóstico ou ao final de um recurso (US_C004). O id do
 * questionário vem em ?id= (export estático, sem rotas dinâmicas).
 */
export function AnswerQuestionnaire() {
  const raw = useSearchParams().get("id")
  const id = raw && /^\d+$/.test(raw) && Number.isSafeInteger(Number(raw)) ? Number(raw) : null
  return (
    <section className="mx-auto w-full max-w-2xl px-4 py-10 sm:py-12">
      {/* A key recomeça a página quando se passa de um questionário para outro. */}
      {id ? <Loader key={id} id={id} /> : <NotFound />}
    </section>
  )
}

function NotFound() {
  const { t } = useI18n()
  return (
    <div role="alert" className="grid justify-items-start gap-4">
      <h1 className="text-3xl font-semibold tracking-tight">{t("Questionário não encontrado")}</h1>
      <p>{t("Este questionário não existe ou já não está disponível.")}</p>
      <Button asChild variant="outline" size="lg" className="h-11">
        <Link href="/">{t("Voltar ao início")}</Link>
      </Button>
    </div>
  )
}

function Loader({ id }: { id: number }) {
  const { t } = useI18n()
  const questionnaire = useQuestionnaireToAnswer(id)
  const mine = useMyAttempts(id)

  // As perguntas só aparecem depois de se saber se o aluno pode responder.
  if (questionnaire.data && mine.data) {
    return <Attempt questionnaire={questionnaire.data} mine={mine.data} />
  }
  const error = questionnaire.error ?? mine.error
  if (error instanceof ApiError && error.status === 404) return <NotFound />
  if (error && !questionnaire.isFetching && !mine.isFetching) {
    return (
      <div role="alert" className="grid justify-items-start gap-4">
        <p>{t("Não foi possível carregar o questionário.")}</p>
        <Button
          variant="outline"
          size="lg"
          className="h-11"
          onClick={() => {
            if (questionnaire.isError) questionnaire.refetch()
            if (mine.isError) mine.refetch()
          }}
        >
          {t("Tentar novamente")}
        </Button>
      </div>
    )
  }
  return <p role="status">{t("A carregar o questionário…")}</p>
}

function Attempt({
  questionnaire,
  mine,
}: {
  questionnaire: QuestionnaireToAnswer
  mine: MyAttempts
}) {
  const { t } = useI18n()
  const submit = useSubmitAttempt(questionnaire)
  /** Quantas vezes se carregou em «Responder outra vez»: cada uma começa sem respostas. */
  const [round, setRound] = useState(0)

  if (submit.data) {
    return (
      <AttemptResult
        questionnaire={questionnaire}
        result={submit.data.result}
        attempts={mine.attempts}
        focus
        notice={
          submit.data.repeated
            ? t("Esta tentativa já tinha sido submetida. Este é o resultado que ficou gravado.")
            : undefined
        }
        onRetry={
          mine.blocked_reason === null
            ? () => {
                submit.reset()
                setRound(round + 1)
              }
            : undefined
        }
      />
    )
  }
  // Durante a submissão, a página não muda: o resultado vem logo a seguir.
  if (mine.blocked_reason && !submit.isPending) {
    const last = mine.attempts.at(-1)
    if (mine.blocked_reason === "no_attempts_left" && last) {
      return (
        <AttemptResult
          questionnaire={questionnaire}
          result={resultFromAttempt(last, mine, questionnaire)}
          attempts={mine.attempts}
          notice={[
            submit.isError ? t("As respostas que enviaste não ficaram gravadas.") : "",
            t("Já usaste todas as tentativas deste questionário."),
          ]
            .join(" ")
            .trim()}
        />
      )
    }
    return (
      <Blocked
        questionnaire={questionnaire}
        reason={mine.blocked_reason}
        refused={submit.isError}
      />
    )
  }
  const attemptNumber = mine.attempts.length + 1
  return (
    <div className="grid gap-6">
      <Heading
        questionnaire={questionnaire}
        attempt={{ n: attemptNumber, total: mine.max_attempts }}
      />
      <AnswerForm
        key={round}
        questionnaire={questionnaire}
        attemptNumber={attemptNumber}
        maxAttempts={mine.max_attempts}
        pending={submit.isPending}
        error={submit.error}
        focusOnOpen={round > 0}
        onSubmit={(submission) => submit.mutate(submission)}
      />
    </div>
  )
}

function Heading({
  questionnaire,
  attempt,
}: {
  questionnaire: QuestionnaireToAnswer
  /** Só quando se vai responder. */
  attempt?: { n: number; total: number }
}) {
  const { t, language } = useI18n()
  const name = pick(questionnaire.resource.translations, language)
  const { text, lang } = pick(questionnaire.translations, language)
  const diagnostic = questionnaire.type === "diagnostic"
  return (
    <div className="grid gap-2 break-words">
      <p className="text-sm text-muted-foreground" lang={name.lang}>
        {name.text?.name}
      </p>
      <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl" lang={lang}>
        {text?.title ?? (diagnostic ? t("Questionário de diagnóstico") : t("Questionário final"))}
      </h1>
      {attempt ? (
        <>
          {text?.description ? (
            <p className="whitespace-pre-line text-muted-foreground" lang={lang}>
              {text.description}
            </p>
          ) : (
            <p className="text-muted-foreground">
              {diagnostic
                ? t(
                    "Serve para medir o que já sabes, antes de veres o conteúdo. Não conta para o badge.",
                  )
                : t("Serve para medir o que aprendeste com o conteúdo.")}
            </p>
          )}
          <p className="text-sm font-medium">{t("Tentativa {n} de {total}", attempt)}</p>
        </>
      ) : null}
    </div>
  )
}

const BLOCKED = {
  not_enrolled: {
    title: "Falta a inscrição",
    text: "Inscreve-te no recurso para responder ao questionário.",
    action: "Ir para o recurso",
  },
  diagnostic_required: {
    title: "Falta o diagnóstico",
    text: "Responde primeiro ao questionário de diagnóstico.",
    action: "Responder ao diagnóstico",
  },
  content_required: {
    title: "Falta ver o conteúdo",
    text: "Vê o conteúdo do recurso antes do questionário final.",
    action: "Ver o conteúdo",
  },
  no_attempts_left: {
    title: "Já não tens mais tentativas.",
    text: "Já usaste todas as tentativas deste questionário.",
    action: "Voltar ao recurso",
  },
} as const satisfies Record<
  NonNullable<MyAttempts["blocked_reason"]>,
  Record<"title" | "text" | "action", MessageKey>
>

/** Porque é que ainda não pode responder, com a ligação para o que falta (RF18, RF20). */
function Blocked({
  questionnaire,
  reason,
  refused,
}: {
  questionnaire: QuestionnaireToAnswer
  reason: NonNullable<MyAttempts["blocked_reason"]>
  /** Deixou de poder responder a meio: a API recusou as respostas que enviou. */
  refused: boolean
}) {
  const { t } = useI18n()
  const { title, text, action } = BLOCKED[reason]
  const href =
    reason === "diagnostic_required" && questionnaire.diagnostic_id
      ? questionnairePath(questionnaire.diagnostic_id)
      : resourcePath(questionnaire.resource.id)
  return (
    <div className="grid gap-6">
      <Heading questionnaire={questionnaire} />
      {refused ? (
        <Alert variant="warning">
          <TriangleAlert aria-hidden="true" />
          <AlertTitle>{t("As respostas que enviaste não ficaram gravadas.")}</AlertTitle>
        </Alert>
      ) : null}
      <Card role="status">
        <CardContent className="grid justify-items-start gap-4">
          <h2 className="flex items-center gap-2 text-lg font-semibold">
            <Lock className="size-5 shrink-0" aria-hidden="true" />
            {t(title)}
          </h2>
          <p className="text-muted-foreground">{t(text)}</p>
          <Button asChild size="lg" className="h-11">
            <Link href={href}>{t(action)}</Link>
          </Button>
        </CardContent>
      </Card>
    </div>
  )
}
