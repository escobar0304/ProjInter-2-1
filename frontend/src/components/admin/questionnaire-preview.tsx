"use client"

import { ArrowLeft, ArrowRight, Eye } from "lucide-react"
import { useState } from "react"

import { QuestionCard, QuestionProgress } from "@/components/questionnaires/question-card"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { useI18n } from "@/hooks/use-i18n"
import type { Resource } from "@/lib/admin"
import { LANGUAGES, LOCALES, translate, type Language, type TFunction } from "@/lib/i18n"
import { pick } from "@/lib/i18n/pick"
import type { Questionnaire } from "@/lib/questionnaires"

/**
 * O questionário como o aluno o vê: uma pergunta de cada vez, sem a resposta correta, em
 * português ou em inglês. Nada do que se responde aqui é enviado.
 */
export function QuestionnairePreview({
  resource,
  questionnaire,
  backId,
  onClose,
}: {
  resource: Resource
  questionnaire: Questionnaire
  /** Id do botão «Voltar à edição», que recebe o foco ao abrir. */
  backId: string
  onClose: () => void
}) {
  const { t, language: interfaceLanguage } = useI18n()
  const [language, setLanguage] = useState<Language>(interfaceLanguage)
  const [index, setIndex] = useState(0)
  const [answers, setAnswers] = useState<Record<number, number>>({})
  // As frases da página do aluno seguem o idioma escolhido aqui, e não o do backoffice.
  const student: TFunction = (key, vars) => translate(language, key, vars)

  const questions = questionnaire.questions
  const question = questions[Math.min(index, questions.length - 1)]
  const name = pick(resource.translations, language)
  const heading = pick(questionnaire.translations, language)
  const last = index === questions.length - 1

  return (
    <div className="grid gap-6">
      <Alert variant="info" role="note">
        <Eye aria-hidden="true" />
        <AlertTitle>{t("Pré-visualização")}</AlertTitle>
        <AlertDescription>
          <p>{t("É assim que o aluno vê o questionário. As respostas não são gravadas.")}</p>
        </AlertDescription>
      </Alert>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Button variant="outline" size="sm" id={backId} onClick={onClose}>
          <ArrowLeft aria-hidden="true" />
          {t("Voltar à edição")}
        </Button>
        <div role="group" aria-label={t("Idioma da pré-visualização")} className="flex gap-1">
          {LANGUAGES.map((item) => (
            <Button
              key={item.value}
              size="sm"
              variant={item.value === language ? "secondary" : "ghost"}
              aria-pressed={item.value === language}
              onClick={() => setLanguage(item.value)}
            >
              {item.label}
            </Button>
          ))}
        </div>
      </div>

      <div className="mx-auto grid w-full max-w-2xl gap-5" lang={LOCALES[language]}>
        <div>
          <p className="text-sm text-muted-foreground" lang={name.lang}>
            {name.text?.name}
          </p>
          <h3 className="mt-1 text-2xl font-semibold tracking-tight" lang={heading.lang}>
            {heading.text?.title}
          </h3>
          {heading.text?.description ? (
            <p
              className="mt-2 break-words whitespace-pre-line text-muted-foreground"
              lang={heading.lang}
            >
              {heading.text.description}
            </p>
          ) : null}
        </div>
        <QuestionProgress position={index + 1} total={questions.length} language={language} />
        <QuestionCard
          key={question.id}
          question={question}
          language={language}
          chosen={answers[question.id]}
          onChoose={(optionId) => setAnswers({ ...answers, [question.id]: optionId })}
        />
        <div className="flex justify-between gap-3">
          <Button variant="outline" disabled={index === 0} onClick={() => setIndex(index - 1)}>
            <ArrowLeft aria-hidden="true" />
            {student("Anterior")}
          </Button>
          <Button disabled={last} onClick={() => setIndex(index + 1)}>
            {student("Seguinte")}
            <ArrowRight aria-hidden="true" />
          </Button>
        </div>
      </div>
    </div>
  )
}
