"use client"

import { ArrowLeft, ArrowRight, Eye } from "lucide-react"
import { useState } from "react"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { useI18n } from "@/hooks/use-i18n"
import type { Resource } from "@/lib/admin"
import { LANGUAGES, LOCALES, translate, type Language, type TFunction } from "@/lib/i18n"
import type { Questionnaire } from "@/lib/questionnaires"
import { cn } from "@/lib/utils"

/** Texto no idioma pedido ou, se não houver tradução, em português (como a API pública). */
function pick<T>(translations: { pt?: T; en?: T }, language: Language) {
  const found = translations[language] ? language : "pt"
  return { text: translations[found], lang: LOCALES[found] }
}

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
  const statement = pick(question.translations, language)
  const percent = Math.round(((index + 1) / questions.length) * 100)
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
        <div className="grid gap-2">
          <div className="flex justify-between text-sm">
            <span className="font-medium" aria-live="polite">
              {student("Pergunta {n} de {total}", { n: index + 1, total: questions.length })}
            </span>
            <span className="text-muted-foreground">{percent}%</span>
          </div>
          <div className="h-2 overflow-hidden rounded-full bg-muted" aria-hidden="true">
            <div className="h-full rounded-full bg-primary" style={{ width: `${percent}%` }} />
          </div>
        </div>
        <Card>
          <CardContent>
            <fieldset className="grid min-w-0 gap-3">
              <legend
                className="mb-4 text-lg font-semibold break-words whitespace-pre-line"
                lang={statement.lang}
              >
                {statement.text?.statement}
              </legend>
              {question.options.map((option) => {
                const text = pick(option.translations, language)
                const chosen = answers[question.id] === option.id
                return (
                  <label
                    key={option.id}
                    className={cn(
                      "flex items-center gap-3 rounded-md border p-3",
                      chosen && "border-primary bg-secondary text-secondary-foreground",
                    )}
                  >
                    <input
                      type="radio"
                      name={`previsao-${question.id}`}
                      className="size-4 shrink-0 accent-primary"
                      checked={chosen}
                      onChange={() => setAnswers({ ...answers, [question.id]: option.id })}
                    />
                    <span className="min-w-0 break-words" lang={text.lang}>
                      {text.text?.text}
                    </span>
                  </label>
                )
              })}
            </fieldset>
          </CardContent>
        </Card>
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
