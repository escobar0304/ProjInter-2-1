"use client"

import { ArrowLeft, ArrowRight, CircleAlert, Info, LoaderCircle, Send } from "lucide-react"
import Link from "next/link"
import { useEffect, useRef, useState, type FormEvent } from "react"

import { ConfirmDialog } from "@/components/admin/confirm-dialog"
import { QuestionCard, QuestionProgress } from "@/components/questionnaires/question-card"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { isSessionExpired } from "@/hooks/use-answer-questionnaire"
import { useI18n } from "@/hooks/use-i18n"
import {
  chosenOption,
  type Answers,
  type QuestionnaireToAnswer,
  type Submission,
} from "@/lib/answer-questionnaire"
import { ApiError } from "@/lib/api"
import type { TFunction } from "@/lib/i18n"
import { pick } from "@/lib/i18n/pick"

const STEP_ID = "questionario-passo"
const ERROR_ID = "questionario-erro"
/** Não é o número de perguntas, porque o Manager pode acrescentar uma entretanto. */
const REVIEW = Infinity

/**
 * As perguntas, uma de cada vez, e no fim a revisão das respostas, com a confirmação antes de
 * submeter (UC27, passos 3 a 7). As respostas ficam só nesta página até serem submetidas.
 */
export function AnswerForm({
  questionnaire,
  attemptNumber,
  maxAttempts,
  pending,
  error,
  focusOnOpen = false,
  onSubmit,
}: {
  questionnaire: QuestionnaireToAnswer
  attemptNumber: number
  maxAttempts: number
  pending: boolean
  error: unknown
  /** Ao responder outra vez, o foco começa na primeira pergunta. */
  focusOnOpen?: boolean
  onSubmit: (submission: Submission) => void
}) {
  const { t, tr, language } = useI18n()
  const { questions } = questionnaire
  const [answers, setAnswers] = useState<Answers>({})
  // O índice da pergunta, ou REVIEW na revisão.
  const [step, setStep] = useState(0)
  const [showMissing, setShowMissing] = useState(false)
  const [reviewed, setReviewed] = useState(false)
  const focused = useRef(focusOnOpen ? -1 : 0)

  const position = Math.min(step, questions.length)
  const question = questions[position]
  const missing = questions.filter((item) => !chosenOption(item, answers))
  // Depois da revisão, «Seguinte» só passa pelas perguntas sem resposta e volta à revisão.
  const nextMissing = showMissing ? missing.find((item) => item !== question) : undefined
  const nextStep = !reviewed
    ? position + 1
    : nextMissing
      ? questions.indexOf(nextMissing)
      : questions.length

  useEffect(() => {
    // Ao abrir a página, o foco fica onde está; depois, segue a pergunta (RNF04).
    if (focused.current === position) return
    focused.current = position
    document.getElementById(STEP_ID)?.focus()
  }, [position])

  useEffect(() => {
    if (error) document.getElementById(ERROR_ID)?.focus()
  }, [error])

  function next(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const review = nextStep === questions.length
    if (review) setReviewed(true)
    setStep(review ? REVIEW : nextStep)
  }

  function goToMissing() {
    setShowMissing(true)
    setStep(questions.indexOf(missing[0]))
  }

  function submit() {
    if (pending) return
    onSubmit({
      attempt_number: attemptNumber,
      answers: questions.flatMap((item) => {
        const option = chosenOption(item, answers)
        return option ? [{ question_id: item.id, answer_option_id: option.id }] : []
      }),
    })
  }

  if (question) {
    return (
      <form onSubmit={next} className="grid gap-5">
        <QuestionProgress position={position + 1} total={questions.length} language={language} />
        <QuestionCard
          key={question.id}
          question={question}
          language={language}
          legendId={STEP_ID}
          chosen={answers[question.id]}
          onChoose={(optionId) => setAnswers({ ...answers, [question.id]: optionId })}
          error={
            showMissing && !chosenOption(question, answers) ? t("Escolhe uma resposta.") : undefined
          }
        />
        <Alert variant="info" role="note">
          <Info aria-hidden="true" />
          <AlertTitle>{t("As respostas só ficam gravadas no fim")}</AlertTitle>
          <AlertDescription>
            <p>{t("Se saíres antes de submeter, esta tentativa não conta.")}</p>
          </AlertDescription>
        </Alert>
        <div className="flex flex-wrap justify-between gap-3">
          <Button
            type="button"
            variant="outline"
            size="lg"
            className="h-11"
            disabled={position === 0}
            onClick={() => setStep(position - 1)}
          >
            <ArrowLeft aria-hidden="true" />
            {t("Anterior")}
          </Button>
          <Button type="submit" size="lg" className="h-11">
            {nextStep === questions.length ? t("Rever respostas") : t("Seguinte")}
            <ArrowRight aria-hidden="true" />
          </Button>
        </div>
      </form>
    )
  }

  return (
    <div className="grid gap-5">
      <div>
        <h2
          id={STEP_ID}
          tabIndex={-1}
          className="scroll-mt-20 text-2xl font-semibold tracking-tight"
        >
          {t("Revê as tuas respostas")}
        </h2>
        <p className="mt-2 text-muted-foreground">
          {missing.length === 0
            ? t("Respondeste a todas as perguntas. Podes mudar uma resposta antes de submeter.")
            : missing.length === 1
              ? t("Falta responder a 1 pergunta.")
              : t("Falta responder a {count} perguntas.", { count: missing.length })}
        </p>
      </div>
      <Card>
        <CardContent>
          <ol className="grid divide-y">
            {questions.map((item, index) => {
              const statement = pick(item.translations, language)
              const option = chosenOption(item, answers)
              const text = option ? pick(option.translations, language) : null
              return (
                <li
                  key={item.id}
                  className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2 py-4 first:pt-0 last:pb-0"
                >
                  <div className="min-w-0 flex-1 basis-56 break-words">
                    <p className="text-sm text-muted-foreground">
                      {t("Pergunta {n}", { n: index + 1 })}
                    </p>
                    <p className="font-medium whitespace-pre-line" lang={statement.lang}>
                      {statement.text?.statement}
                    </p>
                    {text ? (
                      <p className="mt-1" lang={text.lang}>
                        {text.text?.text}
                      </p>
                    ) : (
                      <p className="mt-1 flex items-center gap-2 text-destructive">
                        <CircleAlert className="size-4 shrink-0" aria-hidden="true" />
                        {t("Sem resposta")}
                      </p>
                    )}
                  </div>
                  <Button
                    variant="outline"
                    className="h-11"
                    disabled={pending}
                    aria-label={
                      option
                        ? t("Mudar a resposta da pergunta {n}", { n: index + 1 })
                        : t("Responder à pergunta {n}", { n: index + 1 })
                    }
                    onClick={() => setStep(index)}
                  >
                    {option ? t("Mudar") : t("Responder")}
                  </Button>
                </li>
              )
            })}
          </ol>
        </CardContent>
      </Card>
      <p role="status" className="sr-only">
        {pending ? t("A enviar…") : ""}
      </p>
      {error && !pending ? <SubmitError error={error} t={t} tr={tr} /> : null}
      <div className="flex flex-wrap justify-end gap-3">
        {missing.length > 0 ? (
          <Button size="lg" className="h-11" onClick={goToMissing}>
            {t("Responder ao que falta")}
            <ArrowRight aria-hidden="true" />
          </Button>
        ) : (
          <ConfirmDialog
            trigger={
              <Button size="lg" className="h-11" disabled={pending}>
                {pending ? (
                  <LoaderCircle className="animate-spin" aria-hidden="true" />
                ) : (
                  <Send aria-hidden="true" />
                )}
                {pending ? t("A enviar…") : t("Submeter respostas")}
              </Button>
            }
            title={t("Submeter as respostas?")}
            description={t(
              "A tentativa {n} de {total} fica gravada e já não podes mudar as respostas.",
              { n: attemptNumber, total: maxAttempts },
            )}
            confirmLabel={t("Submeter")}
            destructive={false}
            onConfirm={submit}
          />
        )}
      </div>
    </div>
  )
}

/** Porque é que as respostas não foram aceites. Continuam na página, para tentar outra vez. */
function SubmitError({
  error,
  t,
  tr,
}: {
  error: unknown
  t: TFunction
  tr: (text: string) => string
}) {
  let title = t("Não foi possível submeter as respostas")
  let text: string
  if (isSessionExpired(error)) {
    title = t("A tua sessão terminou")
    text = t("As tuas respostas continuam aqui. Entra noutro separador e volta para as submeter.")
  } else if (!(error instanceof ApiError)) {
    text = t(
      "Não conseguimos confirmar se ficaram gravadas. Verifica a ligação à internet e submete outra vez: não ficam gravadas duas vezes.",
    )
  } else if (error.status === 404) {
    text = t("Este questionário já não está disponível.")
  } else if (error.status === 422) {
    text = t("As perguntas mudaram entretanto. Confirma as respostas e submete outra vez.")
  } else {
    text = tr(error.message)
  }
  return (
    <Alert variant="destructive" id={ERROR_ID} tabIndex={-1}>
      <CircleAlert aria-hidden="true" />
      <AlertTitle>{title}</AlertTitle>
      <AlertDescription>
        <p>{text}</p>
        {isSessionExpired(error) ? (
          <Link href="/entrar" target="_blank" className="font-medium underline underline-offset-4">
            {t("Entrar (abre noutro separador)")}
          </Link>
        ) : null}
      </AlertDescription>
    </Alert>
  )
}
