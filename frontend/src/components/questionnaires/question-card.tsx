"use client"

import { CircleAlert } from "lucide-react"

import { Card, CardContent } from "@/components/ui/card"
import { translate, type Language } from "@/lib/i18n"
import { pick } from "@/lib/i18n/pick"
import { cn } from "@/lib/utils"

type Question = {
  id: number
  translations: { pt?: { statement: string }; en?: { statement: string } }
  options: {
    id: number
    translations: { pt?: { text: string }; en?: { text: string } }
  }[]
}

/** Em que pergunta vai o aluno: «Pergunta 3 de 10», com a barra e a percentagem. */
export function QuestionProgress({
  position,
  total,
  language,
}: {
  position: number
  total: number
  language: Language
}) {
  const percent = Math.round((position / total) * 100)
  return (
    <div className="grid gap-2">
      <div className="flex justify-between text-sm">
        <span className="font-medium" aria-live="polite">
          {translate(language, "Pergunta {n} de {total}", { n: position, total })}
        </span>
        <span className="text-muted-foreground">{percent}%</span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-muted" aria-hidden="true">
        <div className="h-full rounded-full bg-primary" style={{ width: `${percent}%` }} />
      </div>
    </div>
  )
}

/**
 * Uma pergunta com as suas opções, tal como o aluno a vê (US_C004), também usada na
 * pré-visualização do backoffice (US_C002). As opções são botões de rádio nativos: Tab entra
 * no grupo e as setas mudam a escolha (RNF04).
 */
export function QuestionCard({
  question,
  language,
  chosen,
  onChoose,
  error,
  legendId,
}: {
  question: Question
  language: Language
  chosen?: number
  onChoose: (optionId: number) => void
  error?: string
  /** Id do enunciado, que recebe o foco quando a pergunta muda. */
  legendId?: string
}) {
  const statement = pick(question.translations, language)
  const errorId = `pergunta-${question.id}-erro`
  const untranslated =
    statement.fallback ||
    question.options.some((option) => pick(option.translations, language).fallback)

  return (
    <Card>
      <CardContent>
        <fieldset className="grid min-w-0 gap-3" aria-describedby={error ? errorId : undefined}>
          <legend
            id={legendId}
            tabIndex={-1}
            className="mb-4 scroll-mt-20 text-lg font-semibold break-words whitespace-pre-line"
            lang={statement.lang}
          >
            {statement.text?.statement}
          </legend>
          {untranslated ? (
            <p className="text-sm text-muted-foreground">
              {translate(language, "Esta pergunta ainda não está toda traduzida.")}
            </p>
          ) : null}
          {question.options.map((option) => {
            const text = pick(option.translations, language)
            const selected = chosen === option.id
            return (
              <label
                key={option.id}
                className={cn(
                  "flex min-h-11 cursor-pointer items-center gap-3 rounded-md border border-input p-3 has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-ring",
                  selected && "border-primary bg-secondary text-secondary-foreground",
                )}
              >
                <input
                  type="radio"
                  name={`pergunta-${question.id}`}
                  value={option.id}
                  className="size-4 shrink-0 accent-primary"
                  checked={selected}
                  onChange={() => onChoose(option.id)}
                />
                <span className="min-w-0 break-words" lang={text.lang}>
                  {text.text?.text}
                </span>
              </label>
            )
          })}
          {error ? (
            <p id={errorId} className="flex items-center gap-2 text-sm text-destructive">
              <CircleAlert className="size-4 shrink-0" aria-hidden="true" />
              {error}
            </p>
          ) : null}
        </fieldset>
      </CardContent>
    </Card>
  )
}
