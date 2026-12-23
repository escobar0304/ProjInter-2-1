"use client"

import { Plus, Trash2 } from "lucide-react"
import { useEffect, useState, type FormEvent } from "react"

import { Feedback, LanguageGroup, TextAreaField, TextField } from "@/components/admin/fields"
import { FormField } from "@/components/auth/form-field"
import { Button } from "@/components/ui/button"
import { useI18n } from "@/hooks/use-i18n"
import { useSaveQuestion } from "@/hooks/use-questionnaires"
import { ApiError } from "@/lib/api"
import { msg } from "@/lib/i18n"
import {
  MAX_OPTIONS,
  hasAttemptsError,
  questionFieldFromApi,
  questionFormSchema,
  questionToForm,
  type Question,
  type Questionnaire,
} from "@/lib/questionnaires"

/**
 * Criar ou editar uma pergunta com as suas opções e a resposta correta, num só pedido.
 * Num rascunho, a pergunta pode ficar incompleta: a API só a exige completa para publicar.
 * Num questionário com tentativas (textsOnly), só se corrigem os textos: as opções, a ordem
 * e a resposta correta ficam como estão.
 */
export function QuestionForm({
  questionnaire,
  question,
  onDone,
  onLocked,
  onMissing,
  onCancel,
  textsOnly = false,
}: {
  questionnaire: Questionnaire
  question?: Question
  textsOnly?: boolean
  onDone: (saved: Questionnaire) => void
  /** A API recusou porque, entretanto, um aluno respondeu ao questionário. */
  onLocked: (message: string) => void
  /** A pergunta, ou o questionário, foi apagado entretanto por outra pessoa. */
  onMissing: (message: string) => void
  onCancel: () => void
}) {
  const { t } = useI18n()
  const save = useSaveQuestion(questionnaire.training_resource_id, questionnaire.id)
  const [values, setValues] = useState(() => questionToForm(question))
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [message, setMessage] = useState("")
  const [created, setCreated] = useState(0)
  const prefix = `pergunta-${questionnaire.id}-${question?.id ?? "nova"}`
  const title = textsOnly
    ? t("Corrigir os textos da pergunta {n}", { n: question?.position ?? 1 })
    : question
      ? t("Editar pergunta {n}", { n: question.position })
      : t("Pergunta nova")

  useEffect(() => {
    document.getElementById(`${prefix}-statement_pt`)?.focus()
  }, [prefix])

  function change(next: Partial<typeof values>) {
    setValues((current) => ({ ...current, ...next }))
    setErrors({})
    setMessage("")
  }

  function setOption(key: string, text: { text_pt?: string; text_en?: string }) {
    change({
      options: values.options.map((item) => (item.key === key ? { ...item, ...text } : item)),
    })
  }

  function addOption() {
    const key = `acrescentada-${created}`
    setCreated(created + 1)
    change({ options: [...values.options, { key, text_pt: "", text_en: "" }] })
    focusLater(`${prefix}-options.${values.options.length}.text_pt`)
  }

  function removeOption(key: string) {
    change({
      options: values.options.filter((item) => item.key !== key),
      correct: values.correct === key ? null : values.correct,
    })
    focusLater(`${prefix}-acrescentar`)
  }

  function showErrors(fields: Record<string, string>, text: string) {
    setErrors(fields)
    setMessage(text)
    const first = Object.keys(fields)[0]
    if (first) focusLater(`${prefix}-${first}`)
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const parsed = questionFormSchema.safeParse(values)
    if (!parsed.success) {
      const fields: Record<string, string> = {}
      for (const issue of parsed.error.issues) fields[issue.path.join(".")] ??= issue.message
      showErrors(fields, msg("Corrige os campos assinalados."))
      return
    }
    save.mutate(
      { values: parsed.data, id: question?.id },
      {
        onSuccess: onDone,
        onError: (error) => {
          if (!(error instanceof ApiError)) {
            showErrors({}, msg("Não foi possível guardar. Tenta novamente."))
          } else if (hasAttemptsError(error)) {
            onLocked(error.message)
          } else if (error.status === 404) {
            onMissing(error.message)
          } else {
            const field = questionFieldFromApi(error.field)
            showErrors(field ? { [field]: error.message } : {}, error.message)
          }
        },
      },
    )
  }

  const text = (name: "statement_pt" | "statement_en") => ({
    id: `${prefix}-${name}`,
    value: values[name],
    onChange: (value: string) => change({ [name]: value }),
    error: errors[name],
  })

  return (
    <form
      onSubmit={submit}
      noValidate
      className="grid gap-4 rounded-lg border bg-muted/40 p-4"
      aria-label={title}
    >
      <fieldset disabled={save.isPending} className="grid min-w-0 gap-4">
        <legend className="mb-3 font-semibold">{title}</legend>
        <div className="grid gap-4 lg:grid-cols-2">
          <LanguageGroup language="pt">
            <TextAreaField label="Pergunta" {...text("statement_pt")} />
          </LanguageGroup>
          <LanguageGroup language="en">
            <TextAreaField label="Question" {...text("statement_en")} />
          </LanguageGroup>
        </div>

        <FormField
          id={`${prefix}-options`}
          error={errors.options}
          help={
            textsOnly
              ? t("Só podes corrigir os textos. As opções e a resposta correta ficam como estão.")
              : t("Escreve pelo menos duas opções e assinala a correta.")
          }
        >
          {({ id, "aria-describedby": describedBy }) => (
            <fieldset
              id={id}
              tabIndex={-1}
              aria-describedby={describedBy}
              className="grid min-w-0 gap-3"
            >
              <legend className="mb-2 text-sm font-semibold">{t("Opções de resposta")}</legend>
              {values.options.map((option, index) => {
                const correct = option.key === values.correct
                return (
                  <div
                    key={option.key}
                    role="group"
                    aria-label={t("Opção {n}", { n: index + 1 })}
                    className={`grid gap-3 rounded-md border bg-card p-3 ${correct ? "border-success" : ""}`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <label className="flex items-center gap-2 text-sm font-medium">
                        <input
                          type="radio"
                          name={`${prefix}-correta`}
                          className="size-4 accent-primary"
                          checked={correct}
                          disabled={textsOnly}
                          onChange={() => change({ correct: option.key })}
                        />
                        {correct
                          ? t("Opção {n}: resposta correta", { n: index + 1 })
                          : textsOnly
                            ? t("Opção {n}", { n: index + 1 })
                            : t("Opção {n}: assinalar como correta", { n: index + 1 })}
                      </label>
                      {textsOnly ? null : (
                        <Button
                          type="button"
                          variant="ghost"
                          size="sm"
                          className="text-destructive"
                          onClick={() => removeOption(option.key)}
                        >
                          <Trash2 aria-hidden="true" />
                          {t("Remover")}
                          <span className="sr-only"> {t("Opção {n}", { n: index + 1 })}</span>
                        </Button>
                      )}
                    </div>
                    <div className="grid gap-3 lg:grid-cols-2">
                      <TextField
                        id={`${prefix}-options.${index}.text_pt`}
                        label="Texto em português"
                        value={option.text_pt}
                        onChange={(value) => setOption(option.key, { text_pt: value })}
                        error={errors[`options.${index}.text_pt`]}
                      />
                      <TextField
                        id={`${prefix}-options.${index}.text_en`}
                        label="Texto em inglês (opcional)"
                        value={option.text_en}
                        onChange={(value) => setOption(option.key, { text_en: value })}
                        error={errors[`options.${index}.text_en`]}
                      />
                    </div>
                  </div>
                )
              })}
            </fieldset>
          )}
        </FormField>
        <div hidden={textsOnly}>
          <Button
            id={`${prefix}-acrescentar`}
            type="button"
            size="sm"
            variant="outline"
            onClick={addOption}
            disabled={values.options.length >= MAX_OPTIONS}
          >
            <Plus aria-hidden="true" />
            {t("Acrescentar opção")}
          </Button>
        </div>
      </fieldset>
      <Feedback message={message} error />
      <div className="flex flex-wrap gap-2">
        <Button type="submit" size="sm" disabled={save.isPending}>
          {save.isPending ? t("A guardar…") : t("Guardar pergunta")}
        </Button>
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={save.isPending}
          onClick={onCancel}
        >
          {t("Cancelar")}
        </Button>
      </div>
    </form>
  )
}

/**
 * Põe o foco num elemento que só existe (ou só fica ativo) depois do próximo render. Depois de
 * um pedido, o render pode demorar um pouco mais, por isso tenta algumas vezes.
 */
export function focusLater(id: string, attempts = 20) {
  window.setTimeout(() => {
    const element = document.getElementById(id)
    element?.focus()
    const focused = element !== null && document.activeElement === element
    if (!focused && attempts > 1) focusLater(id, attempts - 1)
  }, 0)
}
